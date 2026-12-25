"""Pilot feasibility ONLY using the development OOF forecast archive. No historical results access."""
from pathlib import Path
import pandas as pd
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parent
R=5000; LEVELS=[95,99]; LABELS=[f'{r}_{k}' for r in ['A00','B2','E19'] for k in LEVELS]
def scores(y,q,c):return (y-q)*(c-(y<q))
def draws(x,m,seed):
    rng=np.random.default_rng(seed);means=[];ses=[]
    for j in range(0,R,64):
        z=x[rng.integers(len(x),size=(min(64,R-j),m))]
        means.append(z.mean(1));ses.append(z.std(1,ddof=1)/np.sqrt(m))
    return np.concatenate(means),np.concatenate(ses)
def main():
    d=pd.read_parquet(ROOT/'e22_1/forecasts_primary.parquet')
    y=d.loss_bp.to_numpy(); S={r:np.column_stack([scores(y,d[f'{r}_q{k}'].to_numpy(),k/100) for k in LEVELS]) for r in ['A00','B0','A10','B2','E19']}
    K=S['B0'].mean(0);V=np.concatenate([100*(S[r]-S['A10'])/K for r in ['A00','B2','E19']],axis=1)
    rows=[];diag=[]
    for block in [18,42,84]:
        pools=[]
        for fold in sorted(d.fold.unique()):
            x=V[d.fold==fold];cs=np.vstack([np.zeros(6),np.cumsum(x,axis=0)]);pools.append((cs[block:]-cs[:-block])/block)
        x=np.concatenate(pools);x-=x.mean(0)
        for years in [1,2,3,5,10,20,30]:
            m=years*52*42//block;n=m*block
            a,b=draws(x,m,42000+100*block+years);assert np.all(b>0)
            critical=np.quantile(np.max(abs(a/b),axis=1),.95,method='higher')
            mu,se=draws(x,m,543000+100*block+years);assert np.all(se>0)
            cov=(np.max(abs(mu/se),axis=1)<=critical)
            diag.append(dict(block=block,years=years,n=n,critical=critical,coverage_null=float(cov.mean()),mcse=float(np.sqrt(cov.mean()*(1-cov.mean())/R)),pool_blocks=len(x),reps=R))
            # stress scales true variability and its estimated SE together; not a misspecified SE/size simulation.
            for stress in [1.,1.5,2.]:
                half=critical*se*stress;noise=mu*stress
                for delta in [0,.25,.5,1.]:
                    scenarios=[(f'common_{v:g}pct',np.full(6,v)) for v in [.5,1.,2.,3.]]+[('development_mean',V.mean(0)),('zero_equivalence',np.zeros(6))]
                    for label,shift in scenarios:
                        if label=='zero_equivalence' and delta==0:continue
                        lo=shift+noise-half;hi=shift+noise+half
                        ok=((lo>-delta)&(hi<delta)) if label=='zero_equivalence' else lo>delta
                        row=dict(block=block,years=years,n=n,stress=stress,margin_pct=delta,scenario=label,all_true_above_margin=bool(np.all(shift>delta)),frequency_joint=ok[:,:2].all(1).mean(),benchmark_B2_joint=ok[:,2:4].all(1).mean(),E19_joint=ok[:,4:].all(1).mean(),six_joint=ok.all(1).mean(),reps=R)
                        row.update(dict(zip(LABELS,ok.mean(0))))
                        rows.append(row)
            print('block,years',block,years,'coverage',cov.mean(),flush=True)
    pd.DataFrame(rows).to_csv(P/'power.csv',index=False);pd.DataFrame(diag).to_csv(P/'power_size.csv',index=False)
    print('K',K,'development shifts',dict(zip(LABELS,V.mean(0))))
if __name__=='__main__':main()
