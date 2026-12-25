"""Design-only calibration amendment: independent null simulations; no test data."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from power import prepare,pool,draws,R
from statistics import LABELS,holm
P=Path(__file__).resolve().parent
def empirical_p(z,dist):
    p=np.zeros_like(z)
    for a in dist:
        for j in range(6):
            p[:,j]=np.maximum(p[:,j],(1+R-np.searchsorted(a[:,j],z[:,j],side='left'))/(R+1))
    return p
def hits(mean,se,dist):
    p=empirical_p(mean/se,dist);return (mean>0)&(holm(p)<=.05)
def main():
    f,D,ravg,best,cand=prepare();pools={b:pool(f,D,b) for b in [42,84,168]}
    rel=lambda pct:(ravg-best+best*pct/100).reshape(-1)
    shifts={'observed':(ravg-cand).reshape(-1),'half_best_advantage':(ravg-best+.5*(best-cand)).reshape(-1)}
    shifts.update({f'reduction_{i:g}pct':rel(i) for i in [.25,.5,1,2,3]})
    sizes=[];powers=[];mde=[];manifest=[]
    for years in [1,2,3,5,10,20,30]:
        W=52*years;dists=[]
        for b in pools:
            mu,se=draws(pools[b],W,841000+100*b+years);assert np.all(se>0)
            a=np.sort(mu/se,axis=0);dists.append(a)
            manifest.append(dict(years=years,block=b,n=W*42,seed=841000+100*b+years,digest_sha256=hashlib.sha256(a.astype('<f8').tobytes()).hexdigest(),reps=R))
        for b in pools:
            mu,se=draws(pools[b],W,962000+100*b+years);assert np.all(se>0)
            size=hits(mu,se,dists).any(1).mean();partial=[]
            for j in range(6):
                shift=rel(3);shift[j]=0;partial.append(hits(mu+shift,se,dists)[:,j].mean())
            row=dict(block=b,years=years,n=W*42,global_fwer=size,worst_partial_fwer=max(partial),reps=R,
                     global_mcse=np.sqrt(size*(1-size)/R),worst_partial_mcse=np.sqrt(max(partial)*(1-max(partial))/R))
            row.update(dict(zip(LABELS,partial)));sizes.append(row)
            for stress in [1.,1.5,2.]:
                def prob(pct):return hits(mu*stress+rel(pct),se*stress,dists).all(1).mean()
                lo,hi=0.,100.
                for _ in range(19):
                    mid=(lo+hi)/2
                    if prob(mid)>=.8:hi=mid
                    else:lo=mid
                mde.append(dict(block=b,years=years,n=W*42,stress=stress,mde_pct_best_each_level=hi,power=prob(hi),reps=R))
                for label,shift in shifts.items():
                    ok=hits(mu*stress+shift,se*stress,dists);power=ok.all(1).mean()
                    row=dict(block=b,years=years,n=W*42,stress=stress,scenario=label,joint_power=power,VaR95_joint=ok[:,::2].all(1).mean(),VaR99_joint=ok[:,1::2].all(1).mean(),mcse=np.sqrt(power*(1-power)/R),reps=R)
                    row.update(dict(zip(LABELS,ok.mean(0))));powers.append(row)
            print('years',years,'block',b,'global',size,'worst partial',max(partial),'MDE',mde[-3]['mde_pct_best_each_level'],flush=True)
    for fn,tab in [('calibrated_size',sizes),('calibrated_power',powers),('calibrated_mde',mde),('calibration_manifest',manifest)]:pd.DataFrame(tab).to_csv(P/(fn+'.csv'),index=False)
if __name__=='__main__':main()
