"""Conditional joint power on paired historical differences, no new observations.
Blocks are sampled jointly within observed contiguous segments (never bridge the
historical gap). Simulated prospective horizons are full continuous calendars.
The Bartlett HAC is recomputed on every replicate using rolling sums.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
import infer
OUT=Path(__file__).resolve().parent/'results'
REPS=5000

def sampling(d,t,n,block):
    rng=np.random.default_rng(42)
    starts=np.flatnonzero((t[block-1:]-t[:len(t)-block+1])==pd.Timedelta(hours=4*(block-1)))
    assert len(starts)
    z=d-d.mean(0)
    means=np.empty((REPS,4)); se=np.empty_like(means)
    for i in range(0,REPS,64):
        b=min(REPS-i,64)
        ix=(rng.choice(starts,size=(b,(n+block-1)//block))[:,:,None]+np.arange(block)).reshape(b,-1)[:,:n]
        a=z[ix]
        m=a.mean(1); means[i:i+b]=m
        a-=m[:,None,:]
        # Bartlett covariance = sum of squares of 42-bar sums, including boundary zero padding
        cs=np.cumsum(np.pad(a,((0,0),(1,41),(0,0))),axis=1)
        w=cs[:,1:].copy()
        w[:,42:]-=cs[:,1:-42]
        se[i:i+b]=np.sqrt(np.sum(w*w,axis=1)/(42*n*n))
    return means,se

def reject(means,se,shift):
    p=norm.sf((means+shift)/se)
    p=np.where(np.isfinite(p),p,1.)
    ix=np.argsort(p,axis=1); p0=np.take_along_axis(p,ix,axis=1)
    adj=np.minimum(1,np.maximum.accumulate(p0*np.arange(4,0,-1),axis=1))
    adjusted=np.take_along_axis(adj,np.argsort(ix,axis=1),axis=1)
    hit=(adjusted<=.05)&(means+shift>0)
    return hit.mean(0),hit.all(1).mean(),hit.any(1).mean()

def main():
    f=pd.read_csv(OUT/'differentials.csv'); f=f[f['sample']=='historical']
    cols=['E19_0.95','E20_0.95','E19_0.99','E20_0.99']
    d=f[cols].to_numpy(); t=pd.DatetimeIndex(pd.to_datetime(f.origin,utc=True))
    p=pd.read_csv(OUT/'pairs.csv'); p=p[p['sample']=='historical']
    rivals=np.array([p.loc[(p.level==c)&(p.rival==m),'rival_pinball'].iloc[0] for c,m in ((.95,'E19'),(.95,'E20'),(.99,'E19'),(.99,'E20'))])
    best=np.repeat(rivals.reshape(2,2).min(1),2)
    hist=d.mean(0); e21=rivals-hist; gap=best-e21
    rows=[]
    for block in (42,18,84):
        for weeks in (52,104,156,208,260):
            n=weeks*42; means,se=sampling(d,t,n,block)
            shifts={'global_null':np.zeros(4),'half_historical':rivals-best+.5*gap,'full_historical':rivals-best+gap}
            for pct in (.25,.5,1.): shifts[f'reduction_{pct:g}pct']=rivals-best+best*pct/100
            lo,hi=0.,100.
            for _ in range(24):
                mid=(lo+hi)/2
                if reject(means,se,rivals-best+best*mid/100)[1]>=.8:hi=mid
                else:lo=mid
            for scen,shift in shifts.items():
                marg,joint,any_=reject(means,se,shift)
                rows.append(dict(block=block,weeks=weeks,n=n,expected_95=n*.05,expected_99=n*.01,scenario=scen,power_E19_95=marg[0],power_E20_95=marg[1],power_E19_99=marg[2],power_E20_99=marg[3],joint_power=joint,any_rejection=any_,mc_se=np.sqrt(joint*(1-joint)/REPS),mde_joint_pct=hi,reps=REPS))
            print(block,weeks,'half joint',rows[-5]['joint_power'],'MDE',hi,flush=True)
    pd.DataFrame(rows).to_csv(OUT/'power.csv',index=False)
if __name__=='__main__':main()
