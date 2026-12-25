"""Six predeclared one-sided paired tests; weekly means and HAC Bartlett.
Asymptotic normal reference is conditional on weak dependence; validate size
before activation. Holm handles arbitrary cross-contrast dependence given valid p.
"""
import numpy as np
from scipy.stats import norm

LABELS=['E19_95','E19_99','E20_95','E20_99','E21_95','E21_99']
C=np.array([.95,.99])
def pinball(y,q):
    return (y[...,None]-q)*(C-(y[...,None]<q))

def weekly(d):
    d=np.asarray(d,float)
    if d.ndim!=2 or d.shape[1]!=6 or len(d)%42 or not np.isfinite(d).all():raise ValueError('complete weeks/6 paired differences required')
    return d.reshape(-1,42,6).mean(1)

def mean_se(x,lag=3):
    x=np.asarray(x,float)
    if x.ndim<2 or x.shape[-1]!=6 or not np.isfinite(x).all():raise ValueError('invalid weekly matrix')
    n=x.shape[-2]
    if n<=lag+1:raise ValueError('insufficient weeks for HAC')
    mu=x.mean(-2);a=x-mu[...,None,:];v=(a*a).sum(-2)
    for k in range(1,lag+1):
        v+=2*(1-k/(lag+1))*(a[...,k:,:]*a[...,:-k,:]).sum(-2)
    return mu,np.sqrt(np.maximum(v,0))/n

def holm(p):
    p=np.asarray(p,float)
    if p.shape[-1]!=6 or not np.isfinite(p).all():raise ValueError('six valid probabilities required')
    order=np.argsort(p,axis=-1,kind='stable')
    adj=np.minimum(1,np.maximum.accumulate(np.take_along_axis(p,order,axis=-1)*np.arange(6,0,-1),axis=-1))
    return np.take_along_axis(adj,np.argsort(order,axis=-1),axis=-1)

def reject(mu,se):
    mu,se=np.broadcast_arrays(mu,se)
    z=np.divide(mu,se,out=np.zeros_like(mu,dtype=float),where=se>0)
    p=np.where(se>0,norm.sf(z),1.)
    adj=holm(p);ok=(mu>0)&(adj<=.05)
    return p, adj,ok

def analyze(d,lag=3):
    mu,se=mean_se(weekly(d),lag)
    p,adj,ok=reject(mu,se)
    width=norm.ppf(1-.05/(2*6))*se
    return [dict(contrast=k,mean_bp=m,se_bp=s,p_one=pp,p_holm=ph,favorable=bool(o),bonferroni_low_bp=m-w,bonferroni_high_bp=m+w) for k,m,s,pp,ph,o,w in zip(LABELS,mu,se,p,adj,ok,width)]
if __name__=='__main__':
    x=np.array([.001,.02,.03,.04,.06,.2]);np.testing.assert_allclose(holm(x),[.006,.1,.12,.12,.12,.2])
    a=np.arange(42*10*6,dtype=float).reshape(-1,6);mu,se=mean_se(weekly(a));np.testing.assert_allclose(mu,a.mean(0))
    assert np.all(se>0) and not reject(np.ones(6),np.zeros(6))[-1].any()
    print('PASS Holm, HAC shape and zero-variance gate')
