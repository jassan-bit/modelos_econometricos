"""E20 archived controls as an EXPLORATORY design surrogate; no E22 forecasts.
Moving blocks sampled jointly within contiguous archives. All inference conditional
on observed pilot dispersion, not parametric improvement evidence or E22 power.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
P=Path(__file__).resolve().parent
ROOT=P.parent
SEED=42
REPS=5000
LEVELS=(.95,.99)
NAMES=['frequency_95','severity_95','frequency_99','severity_99']

def pinball(y,q,c):
    return (y-q)*(c-(y<q))

def get_panel():
    c=pd.read_parquet(ROOT/'e20/results/controls.parquet')
    p=pd.read_parquet(ROOT/'e20/results/forecasts.parquet')
    keys=['origin','level','split']
    assert not c.duplicated(keys).any() and not p.duplicated(keys).any()
    assert len(c)==len(p)
    x=c.merge(p[keys+['loss_bp','var_raw_bp','var_bp','pinball_bp']],on=keys,validate='one_to_one')
    assert len(x)==len(c)
    for a,k in [('A00','static_raw_bp'),('A10','hits_only_raw_bp'),('A01','severity_only_raw_bp'),('A11','var_raw_bp')]:
        x[a]=pinball(x.loss_bp,x[k],x.level)
    np.testing.assert_allclose(pinball(x.loss_bp,x.var_bp,x.level),x.pinball_bp,rtol=1e-10,atol=1e-10)
    x['frequency']=.5*((x.A00-x.A10)+(x.A01-x.A11))
    x['severity']=.5*((x.A00-x.A01)+(x.A10-x.A11))
    x['interaction']=(x.A01-x.A11)-(x.A00-x.A10)
    x['combined']=x.A00-x.A11
    np.testing.assert_allclose(x.frequency+x.severity,x.combined,rtol=1e-10,atol=1e-10)
    return x

def adjust(p):
    ix=np.argsort(p,axis=1)
    ps=np.take_along_axis(p,ix,axis=1)
    adj=np.minimum(1,np.maximum.accumulate(ps*np.arange(p.shape[1],0,-1),axis=1))
    return np.take_along_axis(adj,np.argsort(ix,axis=1),axis=1)

def evaluate(mu,se,df,delta,decision):
    if decision=='superiority':
        p=t.sf((mu-delta)/se,df)
    elif decision=='equivalence':
        p=np.maximum(t.sf((mu+delta)/se,df),t.cdf((mu-delta)/se,df))
    else: raise ValueError(decision)
    hit=adjust(np.where(np.isfinite(p),p,1))<=.05
    return np.r_[hit.mean(0),hit.all(1).mean(),hit.any(1).mean()]

def main():
    x=get_panel()
    cols=['A00','A10','A01','A11','frequency','severity','interaction','combined']
    rr=x.groupby(['split','level'])[cols].agg(['size','mean'])
    summary=x.groupby(['split','level'])[cols].mean().reset_index()
    summary['n']=x.groupby(['split','level']).size().to_numpy()
    for col in ['frequency','severity','interaction','combined']:
        summary[col+'_relative_pct']=100*summary[col]/summary.A00
    summary.to_csv(P/'pilot_factorial.csv',index=False)
    y=x[x.split=='historical'].copy()
    y.origin=pd.to_datetime(y.origin,utc=True)
    z=y.pivot(index='origin',columns='level',values=['frequency','severity','A00']).sort_index()
    ref=np.array([z['A00'][c].mean() for c in LEVELS for _ in range(2)])
    d=100*np.column_stack([z[k][c] for c in LEVELS for k in ['frequency','severity']])/ref
    times=z.index
    assert len(d)==3564 and not np.isnan(d).any()
    hist=d.mean(0);center=d-hist
    rows=[]
    for block in [18,42,84]:
        cs=np.vstack([np.zeros(4),np.cumsum(center,axis=0)])
        starts=np.flatnonzero((times[block-1:]-times[:len(times)-block+1])==pd.Timedelta(hours=4*(block-1)))
        block_means=(cs[starts+block]-cs[starts])/block
        # Center the moving-block distribution itself, as edge weighting differs.
        block_means-=block_means.mean(0)
        for weeks in [13,26,52,104,156,208,260]:
            m=weeks*42//block
            if m<6: continue
            n=m*block
            rng=np.random.default_rng(SEED+block*1000+weeks)
            means=[];ses=[]
            for k in range(0,REPS,128):
                a=block_means[rng.integers(len(block_means),size=(min(REPS-k,128),m))]
                means.append(a.mean(1));ses.append(a.std(1,ddof=1)/np.sqrt(m))
            means=np.concatenate(means);se=np.concatenate(ses);df=m-1
            for delta in [.25,.5,1.0]:
                scenarios=[('superiority','boundary_all',np.full(4,delta)),
                           ('superiority','observed_proxy_effects',hist),
                           ('equivalence','boundary_all',np.full(4,delta)),
                           ('equivalence','true_zero',np.zeros(4)),
                           ('equivalence','observed_proxy_effects',hist)]
                for shift in [.5,1.,2.]:
                    if shift>delta: scenarios.append(('superiority',f'common_{shift:g}pct',np.full(4,shift)))
                for method,case,mu in scenarios:
                    r=evaluate(means+mu,se,df,delta,method)
                    rows.append(dict(block=block,weeks_nominal=weeks,n=n,blocks=m,valid_source_starts=len(starts),margin_relative_pct=delta,decision=method,scenario=case,**dict(zip(NAMES,r[:4])),joint=r[4],any=r[5],mc_se_joint=np.sqrt(r[4]*(1-r[4])/REPS),reps=REPS))
    pd.DataFrame(rows).to_csv(P/'power_proxy.csv',index=False)
    print(summary.to_string(index=False));print('proxy historical effects %',hist)
    print('saved',len(rows),'power scenarios')
if __name__=='__main__': main()
