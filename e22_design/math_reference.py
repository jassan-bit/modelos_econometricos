"""Reference equations and deterministic synthetic tests only. No fitting or real data."""
import numpy as np
from scipy.special import expit, logit
from scipy.stats import genpareto

def quantile(c,s,u,p,beta,xi,body):
    """Conditional body quantile with empirical support's upper endpoint u."""
    if not (0<c<1 and s>0 and 0<p<1 and beta>0 and 0<=xi<1):
        raise ValueError('invalid primary parameters')
    if c<=1-p:
        return s*np.quantile(body,c/(1-p),method='linear')
    log_r=np.log(p/(1-c))
    return s*(u+beta*(log_r if xi==0 else np.expm1(xi*log_r)/xi))

def trace(y,s,u,p0,beta0,xi,body,hp,hb,ap,ab):
    """Four counterfactual forecast cells on one common history and fixed parameters.
    Here y[i] is the loss for the interval whose forecast origin is i; only state i+1
    can access it. eta and h are design inputs, never inferred by this module.
    """
    y,s=np.asarray(y,float),np.asarray(s,float);body=np.sort(np.asarray(body,float))
    if not (y.shape==s.shape and y.ndim==1 and np.isfinite(y).all() and np.isfinite(s).all() and (s>0).all() and len(body)>1 and body[-1]==u and np.isfinite(body).all() and 0<p0<1 and beta0>0 and 0<=xi<1 and hp>0 and hb>0 and ap>=0 and ab>=0):
        raise ValueError('invalid input')
    xp=xb=0.
    q=np.zeros((len(y),4,2))
    params=np.zeros((len(y),2))
    scores=np.zeros((len(y),4,2))
    for i,(loss,vol) in enumerate(zip(y,s)):
        p=p0 if xp==0. else expit(logit(p0)+xp)
        beta=beta0*np.exp(xb)
        z=loss/vol;I=z>u;excess=z-u
        for j,(pj,bj) in enumerate(((p0,beta0),(p,beta0),(p0,beta),(p,beta))):
            for k,c in enumerate((.95,.99)):
                q[i,j,k]=quantile(c,vol,u,pj,bj,xi,body)
            scores[i,j,0]=-np.log(pj if I else 1-pj)
            scores[i,j,1]=-genpareto.logpdf(excess,xi,scale=bj) if I else 0.
        params[i]=p,beta
        innovation=2*genpareto.cdf(excess,xi,scale=beta)-1 if I else 0.
        xp=np.clip(2.**(-1./hp)*xp+ap*(float(I)-p),-1.5,1.5)
        xb=np.clip(2.**(-1./hb)*xb+ab*innovation,-1.5,1.5)
    assert np.isfinite(q).all() and np.isfinite(scores).all()
    assert (np.diff(q,axis=2)>=0).all()
    return q,params,scores

def self_test():
    rng=np.random.default_rng(42)
    u=1.2;body=np.linspace(-4,u,1000)
    scale=np.exp(rng.normal(4,.3,400))
    y=scale*np.r_[rng.standard_t(4,100),np.ones(70)*12,-np.ones(100),rng.standard_t(4,130)]
    tests=0
    for xi in (0.,1e-12,.2,.8):
        for p in (.02,.05,.10,.50):
            for c in (.95,.99):
                q=quantile(c,1.,u,p,.8,xi,body)
                if c>1-p:
                    np.testing.assert_allclose(q,u+genpareto.isf((1-c)/p,xi,scale=.8),rtol=1e-10)
                else:
                    assert q<=u+1e-10
                tests+=1
        q,params,scores=trace(y,scale,u,.1,.8,xi,body,6,42,.3,.12)
        # State sharing: the marginal scores are equal whenever that component is fixed.
        np.testing.assert_array_equal(scores[:,0,0],scores[:,2,0])
        np.testing.assert_array_equal(scores[:,1,0],scores[:,3,0])
        np.testing.assert_array_equal(scores[:,0,1],scores[:,1,1])
        np.testing.assert_array_equal(scores[:,2,1],scores[:,3,1])
        # No current or future loss affects a forecast.
        for i in (0,45,169,300,399):
            mutated=y.copy();mutated[i:]+=1e6
            f,pp,ss=trace(mutated[:i+1],scale[:i+1],u,.1,.8,xi,body,6,42,.3,.12)
            np.testing.assert_array_equal(f,q[:i+1]); np.testing.assert_array_equal(pp,params[:i+1])
            tests+=1
        f,_,_=trace(y,scale,u,.1,.8,xi,body,6,42,0.,0.)
        for k in range(1,4):np.testing.assert_array_equal(f[:,0],f[:,k])
        tests+=1
    print(f'PASS: {tests} deterministic synthetic quantile/prefix/zero-dynamics checks plus score-sharing and coherence assertions. No data fit.')
if __name__=='__main__':self_test()
