"""Calibrate empirical max-|t| cutoff using independent pilot resampling streams.
Finite-sample proxy only; independent simulated draws are NOT independent markets.
"""
from power_proxy import get_panel, NAMES, P, REPS, SEED, LEVELS
import numpy as np
import pandas as pd

def sample(pool,m,seed):
    rng=np.random.default_rng(seed); means=[];ses=[]
    for k in range(0,REPS,128):
        a=pool[rng.integers(len(pool),size=(min(REPS-k,128),m))]
        means.append(a.mean(1));ses.append(a.std(1,ddof=1)/np.sqrt(m))
    return np.concatenate(means),np.concatenate(ses)

def main():
    x=get_panel();x=x[x.split=='historical'].copy();x.origin=pd.to_datetime(x.origin,utc=True)
    z=x.pivot(index='origin',columns='level',values=['frequency','severity','A00']).sort_index()
    ref=np.array([z['A00'][c].mean() for c in LEVELS for _ in range(2)])
    d=100*np.column_stack([z[k][c] for c in LEVELS for k in ['frequency','severity']])/ref
    hist=d.mean(0);d-=hist
    cs=np.vstack([np.zeros(4),np.cumsum(d,axis=0)])
    rows=[]
    for block in [18,42,84]:
        starts=np.flatnonzero((z.index[block-1:]-z.index[:len(z)-block+1])==pd.Timedelta(hours=4*(block-1)))
        pool=(cs[starts+block]-cs[starts])/block
        pool-=pool.mean(0)
        for weeks in [13,26,52,104,156,208,260]:
            m=weeks*42//block
            if m<6:continue
            n=m*block
            cal,se=sample(pool,m,SEED+100000+block*1000+weeks)
            maxima=np.max(np.divide(np.abs(cal),se,out=np.full_like(cal,np.inf),where=se>0),axis=1)
            cutoff=np.quantile(maxima,.95,method='higher')
            a,sa=sample(pool,m,SEED+200000+block*1000+weeks)
            coverage=np.all(np.abs(a)<=cutoff*sa,axis=1).mean()
            for delta in [.25,.5,1.]:
                scenarios=[('all_positive_1pct',np.ones(4),np.ones(4)),('all_positive_2pct',np.full(4,2.),np.ones(4)),('all_equivalent_zero',np.zeros(4),np.zeros(4)),('mixed_99_frequency_2pct',np.array([0,0,2,0]),np.array([0,0,1,0])),('observed_proxy',hist,np.where(hist>delta,1,np.where(hist < -delta,-1,0)))]
                for name,shift,target in scenarios:
                    if np.any((target==1)&(shift<=delta)):continue
                    lo=a+shift-cutoff*sa;hi=a+shift+cutoff*sa
                    dec=np.where(lo>delta,1,np.where(hi< -delta,-1,np.where((lo> -delta)&(hi<delta),0,9)))
                    ok=dec==target
                    rows.append(dict(block=block,weeks_nominal=weeks,n=n,margin_relative_pct=delta,scenario=name,cutoff=cutoff,simultaneous_coverage_proxy=coverage,**dict(zip(NAMES,ok.mean(0))),joint=ok.all(1).mean(),reps_calibration=REPS,reps_evaluation=REPS))
    out=pd.DataFrame(rows)
    out.to_csv(P/'power_simultaneous.csv',index=False)
    print(out.query("block==42 and margin_relative_pct==0.5 and weeks_nominal in [52,104,156,260]")[['weeks_nominal','scenario','simultaneous_coverage_proxy',*NAMES,'joint']].to_string(index=False))
if __name__=='__main__':main()
