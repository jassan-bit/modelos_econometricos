"""E17 from stored forecasts by default. --from-prices replays the entire post-fit trajectory."""
from engine import ROOT,C,LABELS,load_json,save_json,loss
from e17.lock import HOME,REGIMES,IDS,verify,mix
from e17.replay import PARTS,SIZES,build
from e17.independent import check,MODELS
from e17.plot import render
import argparse
import shutil
from pathlib import Path
import infer
import numpy as np
import pandas as pd
from scipy.stats import norm

SAVED=HOME/'results'
NAMES=LABELS+['Combinación E16','Combinación equiponderada','Combinación por régimen']
def compare(g,s,draws,c,j):
    diff=s[:,j]-s[:,-1]
    dm,p2,p,status=infer._dm(g,diff)
    gain=diff.mean()
    row=dict(level=c,rival=MODELS[j],n=len(g),rival_bp=s[:,j].mean(),E17_bp=s[:,-1].mean(),
            gain_bp=gain,gain_pct=100*gain/s[:,j].mean(),dm=dm,p_one=p,
            p_reverse=norm.cdf(dm) if status=='ok' else p,p_two=p2,status=status)
    for block,boot in draws.items():
        suffix='' if block==42 else '_'+str(block)
        change=boot[:,j]-boot[:,-1]
        for unit,values in [('bp',change),('pct',100*change/boot[:,j])]:
            lo,hi=np.quantile(values,[.025,.975])
            row[f'ci_low_{unit}{suffix}']=lo
            row[f'ci_high_{unit}{suffix}']=hi
    return row

def evaluate(part,n,out,params):
    f=pd.read_parquet(out/f'{part}_panel.parquet')
    assert len(f)==38*n and (f.split==part).all()
    assert np.array_equal(f.model,np.tile(np.repeat(MODELS,2),n))
    assert np.array_equal(f.level,np.tile(C,n*19))
    t=pd.DatetimeIndex(f.origin[::38]);g=infer._grid(t)
    state=np.digitize(f.prior_vol6.values[::38],params['cuts'])
    y=f.loss_bp.values[::38]
    q=f.var_bp.values.reshape(n,19,2)
    raw=f.var_raw_bp.values.reshape(n,19,2)
    score=loss(y,q)
    np.testing.assert_allclose(f.pinball_bp.values,score.ravel(),atol=1e-12,rtol=0)
    assert np.isfinite(score).all()
    numeric=[];diag=[];pairs=[];groups=[];control=[]
    keep=[('regime',name,state==i) for i,name in enumerate(REGIMES)]
    if part=='historical':keep+=[('year',str(year),t.year==year) for year in (2025,2026)]
    controls={'E17':raw[:,-1],'E16-EQ':q[:,-2],'E16':q[:,-3],
              'no_shrinkage':mix(q,state,params['unshrunk']),
              'one_regime':np.einsum('njk,kj->nk',q[:,IDS,:],np.array(params['static']))}
    for k,c in enumerate(C):
        s=score[:,:,k]
        mu=s.mean(0)
        draws={h:infer._bootstrap(g,s,h) for h in infer.BLOCKS}
        sets=infer._mcs(s,draws[42])
        assert set(sets)==set(range(19)) and all(r['status']=='ok' for r in sets.values())
        for rank,j in enumerate(np.argsort(mu,kind='stable'),1):
            v=q[:,j,k]
            tests=infer._coverage(g,y,v,c)
            ident=dict(level=c,model=MODELS[j],n=n)
            diag.append(dict(**ident,**tests))
            numeric.append(dict(**ident,rank=rank,name=NAMES[j],pinball_bp=mu[j],
                        gain_E0_pct=100*(1-mu[j]/mu[0]),QSS=1-mu[j]/mu[0],gain_EQ_pct=100*(1-mu[j]/mu[-2]),
                        mean_var_bp=v.mean(),exceptions=tests['exceptions'],expected=tests['expected'],
                        rate=tests['rate'],coverage_error_pp=100*(tests['rate']-(1-c)),
                        crossings=int((raw[:,j,0]>raw[:,j,1]).sum()),**sets[j]))
        for j in range(18):
            pairs.append(compare(g,s,draws,c,j))
        for kind,label,mask in keep:
            if not mask.any():continue
            means=s[mask].mean(axis=0)
            for rank,j in enumerate(np.argsort(means,kind='stable'),1):
                groups.append(dict(group=kind,segment=label,level=c,rank=rank,model=MODELS[j],
                  n=mask.sum(),pinball_bp=means[j],gain_EQ_pct=100*(1-means[j]/means[-2]),
                  exceptions=(y[mask]>q[mask,j,k]).sum(),rate=(y[mask]>q[mask,j,k]).mean()))
        for name,a in controls.items():
            v=np.sort(a,axis=1)
            m=loss(y,v)[:,k].mean()
            control.append(dict(sample=part,model=name,level=c,n=n,pinball_bp=m,
                         gain_EQ_pct=100*(1-m/mu[-2]),penalty_vs_E17_bp=m-mu[-1],
                         crossings=int((a[:,0]>a[:,1]).sum())))
    tests=pd.DataFrame(pairs)
    tests['p_holm']=infer._holm(tests.p_one)
    tests['p_holm_reverse']=infer._holm(tests.p_reverse)
    tests['decision']=np.select([(tests.gain_bp>0)&(tests.p_holm<=.05),
                    (tests.gain_bp<0)&(tests.p_holm_reverse<=.05)],['favorable','adverse'],default='inconclusive')
    focal=tests[tests.rival=='E16-EQ'].copy()
    focal.insert(0,'sample',part)
    focal['p_holm_EQ_2']=infer._holm(focal.p_one)
    focal['p_holm_EQ_reverse_2']=infer._holm(focal.p_reverse)
    focal['decision_EQ_2']=np.select([(focal.gain_bp>0)&(focal.p_holm_EQ_2<=.05),
                    (focal.gain_bp<0)&(focal.p_holm_EQ_reverse_2<=.05)],['favorable','adverse'],default='inconclusive')
    print(focal[['sample','level','gain_pct','p_holm_EQ_2','p_holm','ci_low_pct','ci_high_pct']].to_string(index=False))
    for label,table in [('ranking',numeric),('coverage',diag),('pairs',tests),('subgroups',groups)]:
        pd.DataFrame(table).to_csv(out/f'{part}_{label}.csv',index=False)
    return focal,control

def audit_decisions(out,b):
    log=pd.read_parquet(out/'decisions.parquet')
    n=0
    for part,sz in zip(PARTS,SIZES):
        data=pd.read_parquet(out/f'{part}_panel.parquet')
        eq=log[log.split==part].reset_index(drop=True)
        truth=data[data.model=='E17'].reset_index(drop=True)
        pd.testing.assert_frame_equal(eq[truth.columns],truth,check_exact=True)
        assert len(eq)==2*sz
        w=eq[['w_E14','w_E13','w_E9']].values.reshape(sz,2,3)
        expected=np.asarray(b['weights'])[np.digitize(eq.prior_vol6.values[::2],b['cuts'])]
        assert np.array_equal(w,expected)
        n+=len(eq)
    return n

def compute(out,b):
    focal=[];controls=[]
    for part,n in zip(PARTS,SIZES):
        f,c=evaluate(part,n,out,b)
        focal.append(f);controls.extend(c)
    diag=pd.concat(focal,ignore_index=True)
    diag.to_csv(out/'vs_E16_EQ.csv',index=False)
    pd.DataFrame(controls).to_csv(out/'ablation.csv',index=False)
    report=check(out)
    for part in PARTS:
        a=report[part]
        focus=diag[diag['sample']==part].sort_values('p_one')
        first,second=focus.p_one
        np.testing.assert_allclose(focus.p_holm_EQ_2,[min(1,2*first),min(1,max(2*first,second))],atol=1.e-12)
        a['all_rivals_superior_both']=a['holm_wins']==36
        a['E17_beats_EQ_both']=bool((focus.decision_EQ_2=='favorable').all())
    report['decision_rows']=audit_decisions(out,b)
    save_json(out/'verification.json',report)
    render(out)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'.local/e17_reproduction')
    p.add_argument('--from-prices',action='store_true')
    a=p.parse_args()
    out=a.out.resolve()
    assert out!=SAVED.resolve()
    out.mkdir(parents=True,exist_ok=True)
    b=verify()
    if a.from_prices:
        build(out,b)
    else:
        for part in PARTS:
            folder=part+'_panel.parquet'
            shutil.copytree(SAVED/folder,out/folder,dirs_exist_ok=True)
        shutil.copyfile(SAVED/'decisions.parquet',out/'decisions.parquet')
    compute(out,b)
    for file in sorted(SAVED.glob('*.csv')):
        if file.name.endswith('_sources.csv'):continue
        pd.testing.assert_frame_equal(pd.read_csv(file),pd.read_csv(out/file.name),rtol=1e-8,atol=1e-9)
    print('E17 audit passed')
if __name__=='__main__':main()
