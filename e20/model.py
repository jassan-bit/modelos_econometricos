"""Filtered POT with a predictable excess-scale correction for each loss quantile."""
from engine import CFG, C
from e19.model import scale
from tails import _gpd_fit, _gpd_tail
from itertools import product
from math import exp, log1p, isfinite
import numpy as np
import pandas as pd

GRID = list(product(CFG['POT'], (6,42,168), (.04,.12,.30), (0.,.5)))
BAR = pd.Timedelta('4h')
BOUND = .70


def estimate(d,b,k,tau):
    """In-sample standardized losses at the E19 fit. No gap is bridged."""
    assert d.index[-1]+BAR==pd.Timestamp(b['end']) and len(d)==b['n']
    t=d.index[d.index.to_series().diff(42)==42*BAR]
    z=-d.loc[t,'r'].to_numpy()/scale(d,t,b)
    u=float(np.quantile(z,tau,method='linear'))
    y=z[z>u]-u
    p=len(y)/len(z)
    if len(z)!=b['observations'] or u<=0 or p<=.05 or len(y)<CFG['min_excess']:
        raise ValueError('Invalid POT threshold')
    xi,beta,info=_gpd_fit(y)
    if info['boundary'] or not info['converged']:
        raise ArithmeticError('Invalid GPD optimum')
    delta=float(_gpd_tail(xi,beta,p)[k])
    assert isfinite(delta) and delta>0 and 1+xi*delta/beta>0
    return dict(level=C[k],threshold=tau,n=len(z),excess=len(y),p=p,u=u,xi=xi,beta=beta,
                delta=delta,min_support=float(np.min(1+xi*y/beta)),optimizer=info)


def signal(y,xi,beta):
    """Bounded severity innovation, using the upper endpoint when xi is negative."""
    if y<=0:return 0.
    v=y/beta
    if xi==0:return 1.-2.*exp(-v)
    if 1.+xi*v<=0:return 1.
    return 1.-2.*exp(-log1p(xi*v)/xi)


def trace(y,s,a,spec,hit_weight=1.):
    """Columns are forecast, pre-outcome log multiplier and standardized loss."""
    tau,h,eta,w=spec
    assert tau==a['threshold'] and len(y)==len(s)
    u,xi,beta,dq,alpha=a['u'],a['xi'],a['beta'],a['delta'],1.-a['level']
    rho=2.**(-1./h)
    path=np.empty((len(s),3))
    x=0.
    for i,(l,vol) in enumerate(zip(y,s)):
        m=exp(x)
        q=vol*(u+dq*m)
        z=l/vol
        path[i]=q,x,z
        # Data from this bar only enter the following forecast.
        error=hit_weight*(float(l>q)-alpha) + w*signal(z-u,xi,beta*m)
        x=max(-BOUND,min(BOUND,rho*x+eta*error))
    assert np.isfinite(path).all() and (path[:,0]>0).all()
    return path


def predict(d,params):
    t=d.index[d.index>=pd.Timestamp(params['end'])]
    assert len(t)>0 and d.index.is_unique and d.index.is_monotonic_increasing
    assert t.equals(pd.date_range(params['end'],t[-1],freq=BAR))
    y=-d.loc[t,'r'].to_numpy()
    pieces=[]
    for k,(m,a) in enumerate(zip(params['scale_models'],params['tails'])):
        assert a['level']==C[k] and m['end']==params['end']
        s=scale(d,t,m)
        spec=a['spec']
        q,x,z=trace(y,s,a,spec).T
        u,beta,xi=a['u'],a['beta'],a['xi']
        stat=s*(u+a['delta'])
        base,_,_=trace(y,s,a,[*spec[:3],0.]).T
        sev,_,_=trace(y,s,a,spec,hit_weight=0.).T
        pieces.append(pd.DataFrame(dict(origin=t,level=C[k],scale_bp=s,z=z,state=x,
            beta_t=beta*np.exp(x),above_threshold=z>u,outside_support=1+xi*np.maximum(z-u,0)/(beta*np.exp(x))<=0,
            var_raw_bp=q,static_raw_bp=stat,hits_only_raw_bp=base,severity_only_raw_bp=sev)))
    return pd.concat(pieces).sort_values(['origin','level'],ignore_index=True)


def synthetic():
    from scipy.stats import genpareto
    for xi in (-.24,0.,1.e-12,.18):
        b=.8
        for y in (0.01,.08,1.,4.,15.):
            np.testing.assert_allclose(signal(y,xi,b),2*genpareto.cdf(y,xi,scale=b)-1,atol=1e-12)
        for k,c in enumerate(C):
            delta=_gpd_tail(xi,b,.1)[k]
            np.testing.assert_allclose(delta,genpareto.isf((1-c)/.1,xi,scale=b),rtol=1e-12)
            a=dict(u=1.,threshold=.9,xi=xi,beta=b,delta=delta,level=c)
            s=np.ones(200)
            y=np.r_[np.full(40,12.),np.zeros(160)]
            for w in (0.,.5):
                spec=[.9,6,.3,w]
                f=trace(y,s,a,spec)
                assert f[0,1]==0 and f[1,0]>f[0,0] and f[39,1]==BOUND and f[-1,1]<0
                y1=y.copy()
                y1[10:]=0.
                assert np.array_equal(trace(y1,s,a,spec)[:11,:2],f[:11,:2])
                assert np.all(trace(y,s,a,[.9,6,0.,w])[:,0]==1+delta)
    return True
