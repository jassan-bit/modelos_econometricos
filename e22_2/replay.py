"""E22.2 fixed retrospective diagnosis. No fitting or tuning. See PLAN.md."""
from pathlib import Path
import sys,hashlib,json,gzip
import numpy as np
import pandas as pd
from scipy.special import expit,logit
from scipy.stats import genpareto
P=Path(__file__).resolve().parent;ROOT=P.parent;sys.path.insert(0,str(ROOT))
from e19.model import scale,predict
from e22_1.fit_development import q_cell,loss
from e22_design.math_reference import trace as reference
from e18.independent import WINDOWS,_calendar
C=np.array([.95,.99]); LEVELS=[95,99]; BAR=pd.Timedelta('4h')
MODS=['A00','A10','B0','B1','B2','E19','E20','E21']
RIVALS=['A00','B2','E19']
def verify():
    for line in (P/'INPUT_SHA256SUMS').read_text().splitlines():
        sha,f=line.split('  ',1)
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==sha,f

def state(d,t,params):
    m=params['scale'];tail={**params['tail'],'body':np.asarray(params['body'])}
    s=scale(d,t,m);y=-d.loc[t,'r'].to_numpy();z=y/s
    dyn=params['dynamics'];assert dyn['candidate']=='A10' and dyn['frequency_h']==6 and dyn['frequency_eta']==.3 and dyn['severity_eta']==0
    p0=tail['p0'];a=0.;p=np.empty(len(t));hits=z>tail['u']
    for i,hit in enumerate(hits):
        p[i]=p0 if a==0 else expit(logit(p0)+a)
        a=np.clip(2**(-1/6)*a+.30*(hit-p[i]),-1.5,1.5)
    q0,b0=q_cell(s,p0,tail['beta'],tail)
    q1,b1=q_cell(s,p,tail['beta'],tail)
    return s,y,p,q0,q1,b0,b1,tail

def block_means(v,strata,block,rng,reps=5000):
    sums=np.zeros((reps,v.shape[1]))
    for part in pd.unique(strata):
        x=v[strata==part];n=len(x);b=min(n,block)
        cs=np.vstack([np.zeros(x.shape[1]),np.cumsum(x,axis=0)])
        full=cs[b:]-cs[:-b];m,r=divmod(n,b)
        sums+=full[rng.integers(len(full),size=(reps,m))].sum(1)
        if r:sums+=(cs[r:]-cs[:-r])[rng.integers(n-r+1,size=reps)]
    return sums/len(v)

def main():
    verify()
    params=json.loads(gzip.decompress((ROOT/'e22_1/final_development_parameters.json.gz').read_bytes()))
    d=pd.concat([pd.read_parquet(ROOT/'e19/development.parquet')]+[pd.read_parquet(f) for f in sorted((ROOT/'e19/inputs').glob('bars_*.parquet'))])
    assert len(d)==8340 and d.index.is_unique and d.index.is_monotonic_increasing
    t=d.index[d.index>=pd.Timestamp('2024-12-25',tz='UTC')];assert len(t)==4380 and t.equals(pd.date_range(t[0],t[-1],freq=BAR))
    targets=_calendar('historical').append([_calendar('extension'),_calendar('december')])
    idx=t.get_indexer(targets);assert len(idx)==4254 and min(idx)>=0 and len(set(idx))==4254
    split=np.repeat(['historical','extension','december'],[3564,546,144]);strata=np.where(split=='historical',targets.year.astype(str),split)
    E19=json.loads((ROOT/'e19/freeze.json').read_text())['models']
    _,q19=predict(d,targets,E19);_,q19f=predict(d,targets,[params[k]['scale'] for k in ['primary','sensitivity']])
    np.testing.assert_allclose(q19,q19f,atol=1e-8,rtol=1e-10)
    y=-d.loc[targets,'r'].to_numpy()
    refs={}
    for model in ['E19','E20','E21']:
        f=pd.read_parquet(ROOT/model.lower()/'results/forecasts.parquet')
        assert pd.DatetimeIndex(f.origin).equals(targets.repeat(2)) and np.array_equal(f.level,np.tile(C,len(y))) and np.array_equal(f.loss_bp,y.repeat(2)) and np.array_equal(f.split,split.repeat(2))
        q=f.var_bp.to_numpy().reshape(-1,2);np.testing.assert_allclose(loss(y[:,None],q).ravel(),f.pinball_bp,rtol=1e-12,atol=1e-12);refs[model]=q
    np.testing.assert_allclose(q19,refs['E19'],rtol=1e-10,atol=1e-8)
    ratio=pd.read_csv(ROOT/'e22_1/benchmark_factors.csv').query("fold=='final'").multiplier.to_numpy()
    raw=refs['E19']*ratio;b2=np.sort(raw,axis=1)
    cut=json.loads((ROOT/'e17/freeze.json').read_text())['cuts'];sig=np.sqrt(d.rv.rolling(6).mean()).shift().loc[targets].to_numpy()
    regime=np.array(['low','middle','high'])[np.digitize(sig,cut)]
    assert np.array_equal(regime,pd.read_parquet(ROOT/'e19/results/forecasts.parquet').regime.to_numpy()[::2])
    dev=pd.read_parquet(ROOT/'e22_1/forecasts_primary.parquet')
    K=np.array([((dev.loss_bp-dev[f'B0_q{k}'])*(c-(dev.loss_bp<dev[f'B0_q{k}']))).mean() for k,c in zip(LEVELS,C)])
    metrics=[];cal=[];cis=[];audit=[];ranking=[];forecasts=[]
    oldrank=pd.read_csv(ROOT/'e21/results/ranking.csv')
    for name in ['primary','sensitivity']:
        pset=params[name];s,Y,p,q0,q1,body0,body1,tail=state(d,t,pset)
        ref,states,_=reference(Y,s,tail['u'],tail['p0'],tail['beta'],tail['xi'],tail['body'],6,6,.3,0)
        np.testing.assert_allclose(q0,ref[:,0],rtol=1e-11,atol=1e-8)
        np.testing.assert_allclose(q1,ref[:,1],rtol=1e-11,atol=1e-8)
        np.testing.assert_array_equal(ref[:,0],ref[:,2]);np.testing.assert_array_equal(ref[:,1],ref[:,3])
        np.testing.assert_allclose(p,states[:,0],rtol=1e-12,atol=1e-12)
        for segment in WINDOWS:
            zidx=np.where(split==segment)[0]
            for j in [zidx[0],zidx[len(zidx)//2],zidx[-1]]:
                end=idx[j];dd=d.loc[:t[end]].copy();dd.iloc[-1]=1.e6
                a=state(dd,t[:end+1],pset)
                err=max(float(np.max(abs(a[3]-q0[:end+1]))),float(np.max(abs(a[4]-q1[:end+1]))))
                assert err<1.e-8
                audit.append(dict(scale=name,segment=segment,origin=targets[j],prefix_delta_bp=err,reference_delta_bp=float(np.max(abs(q1-ref[:,1])))))
        Q={'A00':q0[idx],'A10':q1[idx],'B0':s[idx,None]*np.asarray(pset['scale']['empirical']),'B1':s[idx,None]*np.asarray(pset['scale']['tq']),'B2':b2,**refs}
        assert all(np.isfinite(v).all() and (v[:,0]<=v[:,1]).all() and (v>0).all() for v in Q.values())
        f=pd.DataFrame(dict(scale=name,origin=targets,split=split,stratum=strata,regime=regime,loss_bp=y,scale_bp=s[idx],p_dynamic=p[idx],p0=tail['p0'],u=tail['u']))
        for mod in ['A00','A10','B0','B1']:
            for k,l in enumerate(LEVELS):f[f'{mod}_q{l}']=Q[mod][:,k]
        # common references recoverable exactly using archives; B2 recorded as well
        for k,l in enumerate(LEVELS):f[f'B2_q{l}']=b2[:,k];f[f'A10_body{l}']=body1[idx,k]
        f['threshold_hit']=y/s[idx]>tail['u']
        forecasts.append(f)
        S={m:loss(y[:,None],Q[m]) for m in MODS};S10=S['A10']
        groups=[('all','pooled',np.ones(len(y),bool))]+[('split',e,split==e) for e in WINDOWS]+[('year',str(e),targets.year==e) for e in [2025,2026]]+[('regime',e,regime==e) for e in ['low','middle','high']]
        for kind,seg,mask in groups:
            n=int(mask.sum())
            for mod in MODS:
                for k,c in enumerate(C):
                    sc=S[mod][mask,k].mean();a10=S10[mask,k].mean();h=int((y[mask]>Q[mod][mask,k]).sum())
                    metrics.append(dict(scale=name,group=kind,segment=seg,model=mod,level=c,n=n,pinball_bp=sc,A10_gain_pct=100*(sc-a10)/sc,exceptions=h,expected=n*(1-c),abs_calibration_error_pp=100*abs(h/n-(1-c)),mean_var_bp=Q[mod][mask,k].mean(),body_count=int((body0 if mod=='A00' else body1)[idx,k][mask].sum()) if mod in ['A00','A10'] else None,B2_raw_crossings=int((raw[mask,0]>raw[mask,1]).sum()) if mod=='B2' else 0))
            I=f.threshold_hit.to_numpy()[mask]
            for mod,pp in [('static',np.full(n,tail['p0'])),('dynamic',p[idx][mask])]:
                cal.append(dict(scale=name,group=kind,segment=seg,state=mod,n=n,hits=int(I.sum()),expected=float(pp.sum()),brier=np.mean((I-pp)**2),logscore=-np.mean(np.log(np.where(I,pp,1-pp))),p_min=pp.min(),p_max=pp.max(),pit_mean=float(genpareto.cdf((y/s[idx])[mask][I]-tail['u'],tail['xi'],scale=tail['beta']).mean()) if I.any() else None))
        if name=='primary':
            for grp in ['historical','extension','december','pooled']:
                mask=np.ones(len(y),bool) if grp=='pooled' else split==grp
                for k,c in enumerate(C):
                    if grp=='pooled':
                        a=oldrank[oldrank.level==c].copy();a['weighted']=a.n*a.pinball_bp
                        a=a.groupby('model').agg(n=('n','sum'),weighted=('weighted','sum')).reset_index();a['pinball_bp']=a.weighted/a.n
                    else:a=oldrank[(oldrank.level==c)&(oldrank['sample']==grp)].copy()
                    assert len(a)==23 and (a.n==mask.sum()).all()
                    for mod in ['E19','E20','E21']:
                        np.testing.assert_allclose(a.loc[a.model==mod,'pinball_bp'],S[mod][mask,k].mean(),rtol=1e-11,atol=1e-10)
                    vals=dict(zip(a.model,a.pinball_bp));vals['E22-A10']=S10[mask,k].mean()
                    for mod,v in sorted(vals.items(),key=lambda z:z[1]):
                        ranking.append(dict(sample=grp,level=c,model=mod,n=int(mask.sum()),pinball_bp=v,rank=1+sum(w<v for w in vals.values()),source='replayed' if mod in ['E22-A10','E19','E20','E21'] else 'archived E21 aggregate'))
        V=np.column_stack([100*(S[r][:,k]-S10[:,k])/K[k] for r in RIVALS for k in range(2)])
        for b in [18,42,84]:
            boot=block_means(V,strata,b,np.random.default_rng(4200+b));sd=boot.std(0,ddof=1);assert np.all(sd>0)
            center=boot-boot.mean(0);crit=np.quantile(np.max(np.abs(center/sd),axis=1),.95)
            for j,(mod,k) in enumerate([(r,k) for r in RIVALS for k in range(2)]):
                mean=V[:,j].mean()
                cis.append(dict(scale=name,block=b,rival=mod,level=C[k],n=len(V),K_bp=K[k],mean_pct_K=mean,simul_lo=mean-crit*sd[j],simul_hi=mean+crit*sd[j],sd_boot=sd[j],critical=crit,reps=5000))
        print(name,'reference/prefix audit passed',flush=True)
    for fn,rows in [('metrics',metrics),('pot_calibration',cal),('intervals',cis),('prefix_audit',audit),('ranking',ranking)]:pd.DataFrame(rows).to_csv(P/(fn+'.csv'),index=False)
    for frame in forecasts:
        name=frame.scale.iloc[0];path=P/f'forecasts_{name}.parquet'
        frame.to_parquet(path,compression='zstd',compression_level=19,index=False)
        pd.testing.assert_frame_equal(pd.read_parquet(path),frame,check_exact=True)
    (P/'audit.json').write_text(json.dumps(dict(plan_commit='d75dce1d7dac311a2cc2c5028a203ea64ebf63ca',n=4254,continuous_replayed=4380,n_scales=2,non_scored=126,fit_calls=0,unchanged_candidate=True,all_input_hashes=True,reproduced_E19=True,aligned_E19_E20_E21=True,exact_archive_roundtrip=True,checks=len(audit),max_prefix_bp=max(a['prefix_delta_bp'] for a in audit),max_reference_bp=max(a['reference_delta_bp'] for a in audit),status='RETROSPECTIVE_ONLY',prospective_data=False),indent=2)+'\n')
    print(pd.DataFrame(metrics).query("scale=='primary' and group in ['all','split'] and model in ['A00','A10','B2','E19','E20','E21']").to_string(index=False))
if __name__=='__main__':main()
