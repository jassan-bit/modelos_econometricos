"""Run with python -m e16.run from the project root. No changes to E0–E15."""
from engine import ROOT, C, LABELS, loss, save_json, load_json
from e16.lock import HOME,IDS,mix,verify_lock
from e16.replay import export,build
from e16.independent import check, _sample
from e16.plot import render
from evaluate import archive
import infer
from scipy.stats import norm
from pathlib import Path
import argparse, shutil, json
import pandas as pd
import numpy as np

SAVED=HOME/'results'
NAMES=LABELS+['E16 óptimo en validación']
EQ='E16-EQ'
PARTS=['historical','extension']
PERIODS=['2025 y enero–agosto de 2026','Septiembre–noviembre de 2026']
def write(path,records):
    pd.DataFrame(records).to_csv(path,index=False)

def sample(part,out):
    if part=='historical':
        _,t,y,r,q,_=archive('test')
        return t,y,r,q
    frame=pd.read_parquet(out/'extension_base.parquet')
    t=pd.DatetimeIndex(frame.origin.iloc[::32])
    y=frame.loss_bp.to_numpy()[::32]
    r=frame.var_raw_bp.to_numpy().reshape(-1,16,2)
    return t,y,r,np.sort(r,axis=2)

def contrasts(g,s,draws,c,j):
    d=s[:,j]-s[:,16]
    dm,p2,p,status=infer._dm(g,d)
    assert status in ('ok','exact_tie')
    row=dict(level=c,rival=f'E{j}',n=len(g),rival_bp=s[:,j].mean(),candidate_bp=s[:,16].mean(),
         gain_bp=d.mean(),gain_pct=100*d.mean()/s[:,j].mean(),dm=dm,p_one=p,
         p_reverse=norm.cdf(dm) if status=='ok' else 1.,p_two=p2,status=status)
    for block,sim in draws.items():
        suffix='' if block==42 else f'_{block}'
        gain=sim[:,j]-sim[:,16]
        for unit,series in [('bp',gain),('pct',100*gain/sim[:,j])]:
            lo,hi=np.quantile(series,[.025,.975])
            row[f'ci_low_{unit}{suffix}']=lo
            row[f'ci_high_{unit}{suffix}']=hi
    return row

def evaluate(part,out,t,y,base_raw,base,raw,name):
    prefix=part if name=='E16' else part+'_equal'
    g=infer._grid(t)
    export(out/f'{prefix}_E16.parquet',part,t,y,raw[:,None,:],[name])
    q=np.concatenate([base,np.sort(raw,axis=1)[:,None,:]],axis=1)
    rawall=np.concatenate([base_raw,raw[:,None,:]],axis=1)
    score=loss(y,q)
    assert q.shape==(len(t),17,2) and np.isfinite(score).all()
    ranking=[]; pairs=[]; coverage=[]; periods=[]
    for k,c in enumerate(C):
        s=score[:,:,k]
        mu=s.mean(axis=0)
        sims={h:infer._bootstrap(g,s,h) for h in infer.BLOCKS}
        mcs=infer._mcs(s,sims[42])
        assert set(mcs)==set(range(17)) and all(row['status']=='ok' for row in mcs.values())
        for rank,j in enumerate(np.argsort(mu,kind='stable'),1):
            code=f'E{j}' if j<16 else name
            diag=infer._coverage(g,y,q[:,j,k],c)
            key=dict(level=c,model=code,n=len(y))
            coverage.append(dict(**key,**diag))
            ranking.append(dict(**key,rank=rank,name=NAMES[j] if j<16 or name=='E16' else 'Tres pesos iguales',
                 pinball_bp=mu[j],QSS=1-mu[j]/mu[0],gain_E0_pct=100*(1-mu[j]/mu[0]),
                 exceptions=diag['exceptions'],expected=diag['expected'],rate=diag['rate'],
                 mean_var_bp=diag['mean_var_bp'],coverage_error_pp=100*(diag['rate']-(1-c)),
                 crossings=int((rawall[:,j,0]>rawall[:,j,1]).sum()),**mcs[j]))
        for j in range(16):
            pairs.append(contrasts(g,s,sims,c,j))
        if part=='historical':
            for year in (2025,2026):
                keep=t.year==year
                sub=s[keep].mean(axis=0)
                for rank,j in enumerate(np.argsort(sub,kind='stable'),1):
                    periods.append(dict(year=year,level=c,model=f'E{j}' if j<16 else name,n=keep.sum(),rank=rank,
                                 pinball_bp=sub[j],gain_E0_pct=100*(1-sub[j]/sub[0]),
                                 exceptions=(y[keep]>q[keep,j,k]).sum()))
    pairs=pd.DataFrame(pairs)
    for src,dst in [('p_one','p_holm'),('p_reverse','p_holm_reverse')]:
        pairs[dst]=infer._holm(pairs[src])
    pairs['decision']=np.select([(pairs.gain_bp>0)&(pairs.p_holm<=.05),
                                   (pairs.gain_bp<0)&(pairs.p_holm_reverse<=.05)],
                                   ['favorable','adverse'],default='inconclusive')
    pairs['candidate']=name
    write(out/f'{prefix}_ranking.csv',ranking)
    write(out/f'{prefix}_coverage.csv',coverage)
    if periods:write(out/f'{prefix}_years.csv',periods)
    return pairs

def score(out,b):
    details=[]
    for part,period in zip(PARTS,PERIODS):
        t,y,base_raw,q=sample(part,out)
        opt=mix(q,b['weights'])
        equal=q[:,IDS,:].mean(axis=1)
        pairs=evaluate(part,out,t,y,base_raw,q,opt,'E16')
        eqpairs=evaluate(part,out,t,y,base_raw,q,equal,EQ)
        # Additional, more conservative family accounting for inspecting both variants.
        both=infer._holm(pd.concat([pairs.p_one,eqpairs.p_one],ignore_index=True))
        for view,prefix,adjusted,model in [(pairs,part,both[:32],'E16'),(eqpairs,part+'_equal',both[32:],EQ)]:
            view['p_holm_64_sensitivity']=adjusted
            write(out/f'{prefix}_pairs.csv',view)
            render(view,out/f'{prefix}_gains',period=period,candidate=model)
        scores=loss(y,np.sort(opt,axis=1))
        controls={'E16':opt,EQ:equal}
        controls.update({v:mix(q,w) for v,w in b['controls'].items() if v.startswith('omit_')})
        for label,v in controls.items():
            pred=np.sort(v,axis=1)
            s=loss(y,pred)
            for k,c in enumerate(C):
                d=s[:,k]-scores[:,k]
                details.append(dict(part=part,model=label,level=c,n=len(t),pinball_bp=s[:,k].mean(),
                        penalty_vs_E16_bp=d.mean(),penalty_pct=100*d.mean()/scores[:,k].mean(),
                        exceptions=(y>pred[:,k]).sum(),crossings=(v[:,0]>v[:,1]).sum()))
    write(out/'ablation.csv',details)

def verify(out):
    audit=check(out)
    for part in PARTS:
        t,y,_,q=sample(part,out)
        eq=pd.read_parquet(out/f'{part}_equal_E16.parquet')
        assert pd.DatetimeIndex(eq.origin).equals(t.repeat(2)) and (eq.model==EQ).all()
        expected=(q[:,14,:]+q[:,13,:]+q[:,9,:])/3
        np.testing.assert_allclose(eq.var_bp,expected.ravel(),atol=1e-10,rtol=0)
        np.testing.assert_allclose(eq.pinball_bp,loss(y,expected).ravel(),atol=1e-10,rtol=0)
        base=archive('test')[0] if part=='historical' else pd.read_parquet(out/'extension_base.parquet')
        eqpairs=pd.read_csv(out/f'{part}_equal_pairs.csv',float_precision='round_trip')
        eqrank=pd.read_csv(out/f'{part}_equal_ranking.csv',float_precision='round_trip')
        # Relabel the auxiliary candidate in memory for a second audit of the same equations.
        audit[part+'_equal']=_sample(part,base,eq.assign(model='E16'),
                eqrank.replace({'model':{EQ:'E16'}}),eqpairs,np.full((2,3),1/3))
        for prefix,name in [(part,'E16'),(part+'_equal',EQ)]:
            ranking=pd.read_csv(out/f'{prefix}_ranking.csv',float_precision='round_trip')
            tests=pd.read_csv(out/f'{prefix}_pairs.csv',float_precision='round_trip')
            assert len(tests)==32 and len(ranking)==34
            for level in C:
                sr=ranking[ranking.level==level].set_index('model')
                cmp=tests[tests.level==level].set_index('rival')
                assert int(sr.loc[name,'rank'])==1+int((cmp.gain_bp<0).sum())
                np.testing.assert_allclose(sr.loc[cmp.index,'pinball_bp']-sr.loc[name,'pinball_bp'],
                                         cmp.gain_bp,atol=1e-10,rtol=0)
            audit.setdefault('decisions',{})[prefix]=dict(numeric_wins=int((tests.gain_bp>0).sum()),
                  adjusted_wins=int((tests.decision=='favorable').sum()),all_32=bool((tests.decision=='favorable').all()))
            print(prefix,audit['decisions'][prefix])
    save_json(out/'verification.json',audit)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'.local'/'e16_reproduction')
    parser.add_argument('--from-archives',action='store_true',help='Score the released Parquet files without downloading')
    cfg=parser.parse_args()
    out=cfg.out.resolve()
    if out==SAVED.resolve():raise ValueError('Use a separate output directory')
    out.mkdir(exist_ok=True,parents=True)
    b=verify_lock()
    if cfg.from_archives:
        shutil.copyfile(SAVED/'extension_base.parquet',out/'extension_base.parquet')
    else:
        build(out)
    score(out,b)
    verify(out)
    if SAVED.is_dir():
        for p in sorted(SAVED.glob('*.csv')):
            if p.name=='extension_sources.csv':continue
            pd.testing.assert_frame_equal(pd.read_csv(p),pd.read_csv(out/p.name),rtol=1e-8,atol=1e-9)
        print('Published CSV results reproduced')
if __name__=='__main__':main()
