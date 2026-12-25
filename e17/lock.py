"""Fit an E17 rule using only the published development inputs."""
from engine import ROOT, CFG, C, loss, load_json, save_json
from freeze import simplex
from evaluate import archive
from e16.lock import digest,primal
import pandas as pd
import numpy as np
HOME=ROOT/'e17'
IDS=[14,13,9]
REGIMES=['low','middle','high']
GRID=[1,2,5,10,20]

def contract(u,n,k):
    nominal=np.asarray(n)[...,None]*(1-C)
    a=nominal/(nominal+np.asarray(k))
    return a[...,None]*u+(1.-a[...,None])/3.

def mix(q,state,w):
    return np.einsum('njk,nkj->nk',q[:,IDS,:],np.asarray(w)[state])

def rawfit(q,y,state,block):
    rows=[]
    result=np.zeros((3,2,3))
    counts=np.bincount(state,minlength=3)
    for g,label in enumerate(REGIMES):
        mask=state==g
        for k,c in enumerate(C):
            X=q[mask][:,IDS,k]
            if len(X):
                w,info=simplex(X,y[mask],c)
                gap=abs(primal(X,y[mask],c)-info['pinball_bp'])
                assert gap<1e-8
            else:w=np.ones(3)/3;gap=0.
            result[g,k]=w
            rows.append(dict(fit_through=block,regime=label,level=c,n=len(X),nominal_excess=len(X)*(1-c),
                        E14=w[0],E13=w[1],E9=w[2],primal_gap_bp=gap))
    return result,counts,rows

def derive():
    f,t,y,raw,q,a=archive('validation')
    assert len(t)==2154 and t.equals(pd.date_range('2024-01-01','2024-12-25',freq='4h',tz='UTC',inclusive='left'))
    assert (f.split=='validation').all() and (f.status=='ok').all() and (f.target-f.origin==pd.Timedelta('4h')).all()
    assert np.array_equal(f.model,np.tile(np.repeat([f'E{i}' for i in range(15)],2),len(t)))
    assert np.array_equal(f.level,np.tile(C,15*len(t))) and np.array_equal(f.loss_bp,y.repeat(30))
    assert pd.DatetimeIndex(f.origin).equals(t.repeat(30)) and np.array_equal(q,np.sort(raw,axis=2))
    original=load_json(ROOT/'frozen/blend.json')
    cuts=original['vol6_cuts']
    assert np.isfinite(a.prior_vol6).all()
    state=np.digitize(a.prior_vol6,cuts)
    stops=np.cumsum(np.array(CFG['validation_days'])*6)
    totals=np.zeros((len(GRID),2))
    folds=[];fits=[]
    for j,n in enumerate(stops):
        u,count,rows=rawfit(q[:n],y[:n],state[:n],f'V{j+1}')
        fits.extend(rows)
        if j==5:break
        sl=slice(n,stops[j+1])
        assert t[n-1]+pd.Timedelta('4h')<=t[n]
        for i,kappa in enumerate(GRID):
            ww=contract(u,count,kappa)
            predicted=mix(q[sl],state[sl],ww)
            scores=loss(y[sl],predicted)
            totals[i]+=scores.sum(axis=0)
            for k,c in enumerate(C):
                folds.append(dict(forecast_block=f'V{j+2}',train_end=str(t[n-1]+pd.Timedelta('4h')),
                       first_origin=str(t[n]),last_origin=str(t[stops[j+1]-1]),n_fit=n,
                       n_score=len(predicted),level=c,kappa=kappa,score_bp=scores[:,k].mean()))
    totals/=len(t)-stops[0]
    best=len(GRID)-1-np.argmin(totals[::-1],axis=0)
    selected=np.array(GRID)[best]
    cv=pd.DataFrame([dict(level=c,kappa=v,n=len(t)-stops[0],pinball_bp=totals[i,k],selected=i==best[k])
            for k,c in enumerate(C) for i,v in enumerate(GRID)])
    weights=contract(u,count,selected)
    assert (weights>0).all() and np.allclose(weights.sum(axis=2),1) and (np.ptp(weights,axis=0).max(axis=1)>0).all()
    static=contract(np.array(load_json(ROOT/'e16/freeze.json')['weights']),len(y),selected)
    final=[]
    for g,label in enumerate(REGIMES):
        for k,c in enumerate(C):
            x=weights[g,k]
            final.append(dict(regime=label,level=c,n=count[g],nominal_excess=count[g]*(1-c),kappa=selected[k],
                     share_equal=selected[k]/(count[g]*(1-c)+selected[k]),E14=x[0],E13=x[1],E9=x[2]))
    files=[HOME/'plan.md',HOME/'lock.py',ROOT/'frozen/parameters.json',ROOT/'frozen/blend.json',
           ROOT/'config/design.json',ROOT/'e16/freeze.json',ROOT/'forecasts/aux/validation.parquet',
           *sorted((ROOT/'forecasts/validation').glob('bars*parquet'))]
    frozen=dict(previous_release='ceac6130373d900372f8671511be042b645b9d7b',levels=C.tolist(),
           components=IDS,regimes=REGIMES,cuts=cuts,selection_grid=GRID,kappa=selected.tolist(),
           weights=weights.tolist(),unshrunk=u.tolist(),static=static.tolist(),
           development_n=len(t),tuning_n=int(len(t)-stops[0]),seed=42,last_december_day=24,
           inputs={str(p.relative_to(ROOT)):digest(p) for p in files})
    return frozen,{'weights':pd.DataFrame(final),'cv_folds':pd.DataFrame(folds),'cv_grid':cv,'raw_weights':pd.DataFrame(fits)}

def verify():
    frozen=load_json(HOME/'freeze.json')
    for p,val in frozen['inputs'].items():assert digest(ROOT/p)==val,p
    b,tables=derive()
    for key in b:
        if key in ['weights','static','unshrunk']:np.testing.assert_allclose(b[key],frozen[key],atol=1e-9,rtol=0)
        else:assert b[key]==frozen[key],key
    for name,df in tables.items():
        pd.testing.assert_frame_equal(df,pd.read_csv(HOME/(name+'.csv')),rtol=1e-9,atol=1e-9,check_dtype=False)
    return frozen

if __name__=='__main__':
    if (HOME/'freeze.json').exists():
        print('Reproduced',verify()['kappa'])
    else:
        b,tables=derive()
        for name,df in tables.items():
            df.to_csv(HOME/(name+'.csv'),index=False)
        save_json(HOME/'freeze.json',b)
        print(tables['weights'].to_string(index=False))
