"""Historical planning ONLY: E22-S selection used these observations.
Resampling intact weeks within 42/84/168-bar blocks without crossing segments.
Weekly HAC matches proposed prospective test. No model fitting or new prices.
"""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parent;sys.path.insert(0,str(P))
from statistics import LABELS,C,pinball,mean_se,reject
R=5000
def prepare():
    f=pd.read_parquet(ROOT/'e22_2/forecasts_sensitivity.parquet');assert len(f)==4254 and f.scale.eq('sensitivity').all()
    t=pd.DatetimeIndex(f.origin);y=f.loss_bp.to_numpy();S=pinball(y,f[['A10_q95','A10_q99']].to_numpy())
    rivals=[]
    for m in ['E19','E20','E21']:
        g=pd.read_parquet(ROOT/m.lower()/'results/forecasts.parquet')
        assert pd.DatetimeIndex(g.origin).equals(t.repeat(2)) and np.array_equal(g.level,np.tile(C,len(y))) and np.array_equal(g.loss_bp,y.repeat(2))
        z=pinball(y,g.var_bp.to_numpy().reshape(-1,2));np.testing.assert_allclose(z.ravel(),g.pinball_bp,atol=1e-12,rtol=1e-12);rivals.append(z)
    D=np.concatenate([r-S for r in rivals],axis=1);ravg=np.stack([r.mean(0) for r in rivals]);best=ravg.min(0);cand=S.mean(0)
    df=pd.DataFrame(dict(origin=t,stratum=f.stratum,loss_bp=y,A10_pinball95=S[:,0],A10_pinball99=S[:,1]))
    for j,l in enumerate(LABELS):df[l]=D[:,j]
    df.to_parquet(P/'pilot_differences.parquet',compression='zstd',index=False)
    rows=[]
    for j,l in enumerate(LABELS):
        r=ravg.reshape(-1)[j];a=cand[j%2];rows.append(dict(contrast=l,n=len(f),rival_bp=r,candidate_bp=a,gain_bp=r-a,gain_pct=100*(r-a)/r))
    pd.DataFrame(rows).to_csv(P/'historical_effects.csv',index=False)
    return f,D,ravg,best,cand
def pool(f,D,b):
    k=b//42;chunks=[]
    for seg in pd.unique(f.stratum):
        g=f.stratum==seg;z=D[g];t=pd.DatetimeIndex(f.loc[g,'origin'])
        assert t.equals(pd.date_range(t[0],periods=len(t),freq='4h'))
        if len(z)<b:continue # 168 bar blocks cannot fit 144-bar December: report pool exclusion; not exclude historical score
        cs=np.vstack([np.zeros(6),np.cumsum(z,axis=0)]);w=(cs[42:]-cs[:-42])/42
        idx=np.arange(len(z)-b+1)[:,None]+np.arange(k)[None,:]*42;chunks.append(w[idx])
    a=np.concatenate(chunks);return a-a.mean((0,1))
def draws(pool,W,seed):
    rng=np.random.default_rng(seed);k=pool.shape[1];mu=[];se=[]
    for j in range(0,R,100):
        ix=rng.integers(len(pool),size=(min(100,R-j),(W+k-1)//k))
        x=pool[ix].reshape(len(ix),-1,6)[:,:W]
        v,s=mean_se(x);mu.append(v);se.append(s)
    return np.concatenate(mu),np.concatenate(se)
def main():
    f,D,ravg,best,cand=prepare()
    rel=lambda pct:(ravg-best+best*pct/100).reshape(-1)
    shifts={'observed':(ravg-cand).reshape(-1),'half_best_advantage':(ravg-best+.5*(best-cand)).reshape(-1)}
    shifts.update({f'reduction_{i:g}pct':rel(i) for i in [.25,.5,1,2,3]})
    rows=[];sizes=[];mde=[]
    for b in [42,84,168]:
        a=pool(f,D,b)
        for years in [1,2,3,5,10,20,30]:
            W=52*years
            mu,se=draws(a,W,42000+100*b+years);assert np.all(se>0)
            _,_,ok=reject(mu,se);global_size=ok.any(1).mean()
            partial=[]
            for j in range(6):
                shift=rel(3);shift[j]=0.
                partial.append(reject(mu+shift,se)[-1][:,j].mean())
            size=dict(block=b,years=years,n=W*42,pool_windows=len(a),global_fwer=global_size,worst_partial_fwer=max(partial),reps=R)
            size.update({f'null_{k}':v for k,v in zip(LABELS,partial)});sizes.append(size)
            for stress in [1.,1.5,2.]:
                def joint(pct):return reject(mu*stress+rel(pct),se*stress)[-1].all(1).mean()
                lo,hi=0.,100.
                for _ in range(22):
                    mid=(lo+hi)/2
                    if joint(mid)>=.8:hi=mid
                    else:lo=mid
                mde.append(dict(block=b,years=years,n=W*42,stress=stress,mde_pct_best_each_level=hi,power=joint(hi),reps=R))
                for label,shift in shifts.items():
                    ok=reject(mu*stress+shift,se*stress)[-1];jointp=ok.all(1).mean()
                    row=dict(block=b,years=years,n=W*42,stress=stress,scenario=label,joint_power=jointp,VaR95_joint=ok[:,::2].all(1).mean(),VaR99_joint=ok[:,1::2].all(1).mean(),mcse=np.sqrt(jointp*(1-jointp)/R),reps=R)
                    row.update(dict(zip(LABELS,ok.mean(0))));rows.append(row)
            print('block',b,'years',years,'global size',round(global_size,4),'worst partial size',round(max(partial),4),'MDE stress1',mde[-3]['mde_pct_best_each_level'],flush=True)
    for fn,tab in [('power',rows),('size',sizes),('mde',mde)]:pd.DataFrame(tab).to_csv(P/(fn+'.csv'),index=False)
    print('rival means',ravg,'sensitivity means',cand,'best means',best,flush=True)
if __name__=='__main__':main()
