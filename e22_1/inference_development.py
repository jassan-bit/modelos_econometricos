"""Conditional development diagnostics only, not a confirmatory inference.
No test data, model fitting, or new selection. Degenerate effects remain zero.
"""
from pathlib import Path
import pandas as pd
import numpy as np
P=Path(__file__).resolve().parent
REPS=5000
LEVELS=[95,99]

def sample_stratified(f,d,block,rng):
    # Independent resampled means within each of six validation folds, same rows across contrasts;
    # blocks never cross a refit. Keep each fold's original n.
    n=len(d);means=np.zeros((REPS,d.shape[1]))
    for fold in sorted(f.fold.unique()):
        loc=f.fold.to_numpy()==fold;x=d[loc];L=len(x);m,r=divmod(L,block)
        cs=np.vstack([np.zeros(x.shape[1]),np.cumsum(x,axis=0)])
        b=cs[block:]-cs[:-block]
        ix=rng.integers(len(b),size=(REPS,m))
        means+=b[ix].sum(1)
        if r:
            tail=cs[r:]-cs[:-r];means+=tail[rng.integers(len(tail),size=REPS)]
    means/=n
    return means-means.mean(0)

def pool_blocks(f,d,block):
    pools=[]
    for fold in sorted(f.fold.unique()):
        x=d[f.fold.to_numpy()==fold];cs=np.vstack([np.zeros(x.shape[1]),np.cumsum(x,axis=0)])
        pools.append((cs[block:]-cs[:-block])/block)
    v=np.concatenate(pools);return v-v.mean(0)

def draws(pool,m,seed):
    rng=np.random.default_rng(seed);means=[];ses=[]
    for k in range(0,REPS,128):
        a=pool[rng.integers(len(pool),size=(min(REPS-k,128),m))]
        means.append(a.mean(1));ses.append(a.std(1,ddof=1)/np.sqrt(m))
    return np.concatenate(means),np.concatenate(ses)

def main():
    data=pd.read_parquet(P/'development_forecasts.parquet')
    rows=[];powers=[]
    for name in ['primary','sensitivity']:
        f=data[data.scale==name].reset_index(drop=True)
        base=[f[f'B0_loss{k}'].mean() for k in LEVELS]
        labels=['F95','M95','F99','M99','A10_vs_E19_95','A10_vs_E19_99','A10_vs_B2_95','A10_vs_B2_99']
        v=np.column_stack([100*f[f'{eff}{k}']/base[j] for j,k in enumerate(LEVELS) for eff in ['F','M']]+[100*(f[f'{b}_loss{k}']-f[f'A10_loss{k}'])/base[j] for b in ['E19','B2'] for j,k in enumerate(LEVELS)])
        deg=np.all(v==0,axis=0)
        for block in [18,42,84]:
            b=sample_stratified(f,v,block,np.random.default_rng(42+block))
            sd=b.std(0,ddof=1);active=np.flatnonzero((~deg[:4])&(sd[:4]>0))
            benchmark=np.flatnonzero((~deg[4:])&(sd[4:]>0))+4
            cutoff_fc=np.quantile(np.max(abs(b[:,active]/sd[active]),axis=1),.95) if len(active) else np.nan
            cutoff_bm=np.quantile(np.max(abs(b[:,benchmark]/sd[benchmark]),axis=1),.95) if len(benchmark) else np.nan
            for i,k in enumerate(labels):
                mean=v[:,i].mean();cutoff=cutoff_fc if i<4 else cutoff_bm
                # identity not an empirically estimated confidence interval
                lo,hi=(np.nan,np.nan) if deg[i] or sd[i]==0 else mean+np.quantile(b[:,i],[.025,.975])
                rows.append(dict(scale=name,block=block,effect=k,mean_relative_pct=mean,identically_zero=bool(deg[i]),bootstrap_sd=sd[i],pointwise_lower=lo,pointwise_upper=hi,simultaneous_lower=mean-cutoff*sd[i] if not deg[i] and sd[i]>0 else np.nan,simultaneous_upper=mean+cutoff*sd[i] if not deg[i] and sd[i]>0 else np.nan,n=len(f),reps=REPS))
            if not len(active):continue
            pool=pool_blocks(f,v[:,active],block)
            for weeks in [52,104,156,208,260]:
                m=weeks*42//block;n=m*block
                mu0,se0=draws(pool,m,123000+block*1000+weeks)
                cut=np.quantile(np.max(np.divide(abs(mu0),se0,out=np.full_like(mu0,np.inf),where=se0>0),axis=1),.95,method='higher')
                mu,se=draws(pool,m,456000+block*1000+weeks)
                coverage=np.all(np.abs(mu)<=cut*se,axis=1).mean()
                for delta in [.25,.5,1.]:
                    for desc,shift,target in [('equiv_zero',np.zeros(len(active)),0),('common_1pct',np.ones(len(active)),1),('common_2pct',np.full(len(active),2.),1),('development_mean',v[:,active].mean(0),1)]:
                        if desc.startswith('common') and (shift<=delta).any():continue
                        lo=mu+shift-cut*se;hi=mu+shift+cut*se
                        ok=(lo>delta) if target==1 else ((lo>-delta)&(hi<delta))
                        row=dict(scale=name,block=block,weeks=weeks,n=n,margin_pct=delta,scenario=desc,conditional_coverage=coverage,frequency_effects_joint=ok.all(1).mean(),four_effects_joint='not_estimable: exact zero magnitude state',reps=REPS)
                        row.update({labels[i]:float(ok[:,j].mean()) for j,i in enumerate(active)})
                        powers.append(row)
    pd.DataFrame(rows).to_csv(P/'conditional_intervals.csv',index=False)
    pd.DataFrame(powers).to_csv(P/'conditional_power.csv',index=False)
    print(pd.DataFrame(rows).query("scale=='primary' and block==42").to_string(index=False))
    print(pd.DataFrame(powers).query("scale=='primary' and block==42 and margin_pct==.5 and weeks in [52,156,260]").to_string(index=False))
if __name__=='__main__':main()
