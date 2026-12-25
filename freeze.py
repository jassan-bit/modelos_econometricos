"""Estimate the one challenger and all auxiliary controls before scoring."""
from engine import (ROOT,LOCAL,COMP,CFG,MODELS,C,TEST,VAL,loss,read_panel,save_json,load_json)
import time, json, hashlib, sys, platform
import numpy as np
import pandas as pd
import scipy, pyarrow
from scipy.optimize import linprog
import tails
F=ROOT/'frozen'
T=ROOT/'tables'
def simplex(X,y,c):
    # Maximise y'v - t subject to X'v <= t and c-1 <= v_i <= c.
    # Negative inequality marginals are the primal simplex weights.
    a=time.perf_counter()
    res=linprog(np.r_[-y,1.],A_ub=np.c_[X.T,-np.ones(X.shape[1])],b_ub=np.zeros(X.shape[1]),
                bounds=[(c-1,c)]*len(y)+[(None,None)],method='highs-ds',
                options={'primal_feasibility_tolerance':1e-8,'dual_feasibility_tolerance':1e-8})
    if not res.success:raise RuntimeError(res.message)
    w=-res.ineqlin.marginals
    assert min(w)>=-1e-9 and abs(w.sum()-1)<1e-8
    w=np.maximum(w,0);w/=w.sum()
    u=y-X@w
    s=np.mean(u*(c-(u<0)))
    gap=abs(s+res.fun/len(y))
    assert gap<1e-7*max(1,s)
    return w,dict(seconds=time.perf_counter()-a,iterations=int(res.nit),gap_bp=gap,pinball_bp=s)
def validation():
    folds=[]
    for k in range(6):
        with np.load(LOCAL/f'V{k+1}.npz') as a:
            folds.append(dict(a))
    d=read_panel('development.csv')
    data=d[(d.index>=VAL)&d.scorable]
    joined={name:np.concatenate([a[name] for a in folds]) for name in folds[0]}
    assert np.array_equal(joined.pop('origin'),data.index.asi8)
    return data,joined
def matrices(pred):
    raw=np.stack([pred[f'E{i}'] for i in range(15)],axis=1)
    return raw,np.sort(raw,axis=2)
def blend(q,w):
    return np.einsum('njk,kj->nk',q[:,COMP,:],np.array(w))
def recalibrate(y,q):
    b={}
    for j in range(15):
        b[str(j)]=[]
        for k,c in enumerate(C):
            X=np.column_stack([np.ones(len(q)),q[:,0,k]]+([q[:,j,k]] if j else []))
            co,info=tails._linear_quantile(y,X,c)
            b[str(j)].append(co.tolist())
    return b
def qr_forecast(q,b):
    forecasts=np.empty_like(q)
    for j in range(15):
        for k in range(2):
            co=b[str(j)][k]
            forecasts[:,j,k]=co[0]+q[:,0,k]*co[1]+(q[:,j,k]*co[2] if j else 0.)
    return forecasts
def main():
    T.mkdir(exist_ok=True)
    val,pred=validation()
    y=-val.r.to_numpy()
    raw,q=matrices(pred)
    rows=[]
    individual=loss(y,q).mean(0)
    best=individual.argmin(0).tolist()
    for k,c in enumerate(C):
        for j in range(15):
            rows.append(dict(level=c,model=f'E{j}',n=len(y),pinball_bp=individual[j,k],
                             rate=(y>q[:,j,k]).mean(),crossings=(raw[:,j,0]>raw[:,j,1]).sum()))
    pd.DataFrame(rows).sort_values(['level','pinball_bp']).to_csv(T/'validation.csv',index=False)
    wrows=[];weights={};details={}
    for v in ['B1','B2','B3','B4','B5','full']+[f'omit_E{j}' for j in COMP]:
        n=(val.index<pd.Timestamp(CFG['validation_blocks'][int(v[1])],tz='UTC')).sum() if v.startswith('B') else len(y)
        inc=[i for i,j in enumerate(COMP) if v!=f'omit_E{j}']
        w=np.zeros((2,5))
        details[v]=[]
        for k,c in enumerate(C):
            w[k,inc],st=simplex(q[:n,np.array(COMP)[inc],k],y[:n],c)
            details[v].append(st)
            for i,j in enumerate(COMP):
                wrows.append(dict(variant=v,level=c,component=f'E{j}',weight=w[k,i],n=n))
        weights[v]=w.tolist()
    controls=recalibrate(y,q)
    d=read_panel('development.csv')
    vol=np.sqrt(d.rv.rolling(6).mean()).shift()
    cuts=vol.loc[d.index<pd.Timestamp(CFG['training_stop_exclusive'][0],tz='UTC')].quantile([.5,.9]).to_list()
    frozen=dict(components=COMP,weights=weights,validation_winners=best,qr=controls,vol6_cuts=cuts)
    save_json(F/'blend.json',frozen)
    save_json(ROOT/'fits'/'E15.json',details)
    pd.DataFrame(wrows).to_csv(T/'T10_weights.csv',index=False)
    save_json(ROOT/'audit'/'runtime.json',dict(python=sys.version,platform=platform.platform(),numpy=np.__version__,
        scipy=scipy.__version__,pandas=pd.__version__,pyarrow=pyarrow.__version__))
    print('E15',weights['full'],'Best individual (validation)',best)
    assert np.isfinite(blend(q,weights['full'])).all()
    params=load_json(F/'parameters.json')
    assert set(params)==set(MODELS)
if __name__=='__main__':main()
