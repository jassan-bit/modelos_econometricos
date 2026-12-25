"""E21 frozen candidate: static 95%, frequency-only dynamic 99%."""
import numpy as np
import pandas as pd

def delta(a):
    xi,beta,p,c=(a[k] for k in ('xi','beta','p','level'))
    if not (beta>0 and 0<1-c<p<=1):
        raise ValueError('Invalid tail parameters')
    z=np.log(p/(1-c))
    d=beta*z if xi==0 else beta*np.expm1(xi*z)/xi
    if not (np.isfinite(d) and d>0 and 1+xi*d/beta>0):
        raise ValueError('Invalid tail quantile')
    return d

def trace(loss, scales, tails):
    loss=np.asarray(loss,float)
    scales=np.asarray(scales,float)
    if scales.shape!=(len(loss),2) or not np.isfinite(scales).all() or not np.isfinite(loss).all() or not (scales>0).all():
        raise ValueError('Invalid inputs')
    a,b=tails
    assert (a['level'],b['level'])==(.95,.99)
    assert (a['threshold'],b['threshold'])==(.925,.875)
    d95,d99=delta(a),delta(b)
    raw=np.empty_like(scales)
    states=np.empty(len(loss))
    x=0.
    for i,l in enumerate(loss):
        states[i]=x
        raw[i,0]=scales[i,0]*(a['u']+d95)
        raw[i,1]=scales[i,1]*(b['u']+d99*np.exp(x))
        x=np.clip(2**(-1/6)*x+.30*(float(l>raw[i,1])-.01),-.70,.70)
    assert np.isfinite(raw).all() and (raw>0).all()
    return raw,np.sort(raw,axis=1),states

def predict(d,params):
    from e19.model import scale
    t=d.index[d.index>=pd.Timestamp(params['end'])]
    assert len(t)>0 and d.index.is_unique and d.index.is_monotonic_increasing
    assert t.equals(pd.date_range(params['end'],t[-1],freq='4h'))
    assert pd.Timestamp(params['end'])==pd.Timestamp('2024-12-25',tz='UTC')
    s=np.column_stack([scale(d,t,b) for b in params['scale_models']])
    raw,ordered,states=trace(-d.loc[t,'r'].to_numpy(),s,params['tails'])
    return pd.DataFrame(dict(raw95=raw[:,0],raw99=raw[:,1],var95=ordered[:,0],var99=ordered[:,1],state99=states),index=t)

def synthetic():
    a=dict(level=.95,threshold=.925,u=1.,xi=0.,beta=.8,p=.075)
    b=dict(level=.99,threshold=.875,u=1.,xi=1e-12,beta=.8,p=.125)
    s=np.ones((200,2))
    y=np.r_[np.full(40,12.),np.zeros(160)]
    raw,q,x=trace(y,s,[a,b])
    assert x[0]==0 and x[39]==.7 and x[-1]<0
    assert np.all(raw[:,0]==raw[0,0])
    assert np.all(q[:,0]<=q[:,1])
    for i in (0,10,39,100):
        z=y[:i+1].copy();z[-1]=1000.
        np.testing.assert_array_equal(trace(z,s[:i+1],[a,b])[0],raw[:i+1])
    return True

if __name__=='__main__':
    print(synthetic())
