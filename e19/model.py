"""E19. Pure scale fit, filtered quantiles and causal prediction."""
from engine import C, loss
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln, digamma
from scipy.stats import t as student
from itertools import product

# The geometric log scale is measured in bp, never annualized.
GRID = list(product(['HAR','HF'], [.75,1.,1.25], [.8,1.], ['t','empirical','half']))
SEED = 42
TINY = 1.e-8


def cell(index):
    return np.asarray(6*np.maximum(index.dayofweek-4,0) + index.hour//4, int)


def observables(d):
    return np.log(np.maximum(d[['rv','rv12','rv6']].to_numpy(), TINY))*.5


def design(d, spec, profile):
    """The only contemporaneous input is the deterministic UTC time code."""
    mode, strength, elasticity, distribution = spec
    group = cell(d.index)
    seasonal = strength * np.asarray(profile)[group]
    x = observables(d) - seasonal
    z = pd.Series(x[:,0], index=d.index)
    fields = {'constant': np.ones(len(d))}
    for lag in (1,6,42):
        fields['mean_'+str(lag)] = z.rolling(lag).mean().shift()
    if mode == 'HF':
        fields['last60'] = np.roll(x[:,1],1)
        fields['last30'] = np.roll(x[:,2],1)
        fields['negative_fraction'] = (d.neg/d.rv-.5).shift()
        fields['net_return'] = (d.r/np.sqrt(d.rv)).shift()
        fields['jump_fraction'] = (1.-d.bpv/d.rv).clip(0.,1.).shift()
    X = pd.DataFrame(fields, index=d.index)
    ready = d.index - pd.Timedelta(hours=4*42) == d.index.to_series().shift(42)
    X.loc[~ready,:] = np.nan
    return X, seasonal[:,0]


def fit_student(residual):
    """Symmetric t with both scale and degrees of freedom estimated, location zero."""
    def objective(theta):
        log_s, nu = theta
        u = (residual/np.exp(log_s))**2/nu
        z = np.mean(np.log1p(u))
        w = np.mean(u/(1.+u))
        nll = log_s+.5*np.log(nu*np.pi)+gammaln(nu/2)-gammaln((nu+1)/2)+.5*(nu+1)*z
        grad = [1-(nu+1)*w, .5*(1/nu+digamma(nu/2)-digamma((nu+1)/2)+z-(nu+1)*w/nu)]
        return nll, np.asarray(grad)
    fits = [minimize(objective, [0., nu], jac=True, method='L-BFGS-B',
                     bounds=[(-4,4),(2.1,80.)],options={'ftol':1e-13,'gtol':1e-9,'maxiter':400})
            for nu in (4.,10.)]
    valid = [fit for fit in fits if fit.success and np.isfinite(fit.fun)]
    if not valid:
        raise ArithmeticError('t fit failed')
    best = min(valid,key=lambda fit:fit.fun)
    return dict(scale=np.exp(best.x[0]),df=best.x[1],nll=best.fun,
                starts=[dict(ok=bool(fit.success),iterations=int(fit.nit),nll=fit.fun) for fit in fits])


def fit(d, spec):
    group = cell(d.index)
    z = observables(d)
    assert set(group)==set(range(18))
    profile = np.stack([z[group==i].mean(axis=0) for i in range(18)])-z.mean(axis=0)
    X, a = design(d, spec, profile)
    eligible = X.notna().all(axis=1).to_numpy()
    y = z[:,0]-a
    A = X.values[eligible]
    beta, _, rank, singular = np.linalg.lstsq(A, y[eligible], rcond=None)
    if rank!=len(beta):
        raise ArithmeticError('Design is singular')
    center=z[:,0].mean()
    fitted = center+spec[2]*(A @ beta-center)+a[eligible]
    eps = -d.r.to_numpy()[eligible]*np.exp(-fitted)
    dist = fit_student(eps)
    empirical = np.quantile(eps,C,method='linear')
    tq = student.ppf(C,df=dist['df'],scale=dist['scale'])
    assert min(tq)>0 and min(empirical)>0
    return dict(spec=list(spec), columns=list(X), observations=int(eligible.sum()),
                n=int(len(d)), end=str(d.index[-1]+pd.Timedelta('4h')),
                center=center, profile=profile.tolist(), beta=beta.tolist(),
                condition=float(singular[0]/singular[-1]),student=dist,
                tq=tq.tolist(), empirical=empirical.tolist())


def quantiles(b, tail):
    empirical = np.asarray(b['empirical'])
    tq = np.asarray(b['tq'])
    return {'empirical':empirical,'t':tq,'half':.5*(tq+empirical)}[tail]


def scale(d, t, b):
    X, a = design(d, b['spec'], b['profile'])
    assert b['columns']==list(X.columns)
    idx = d.index.get_indexer(t)
    if idx.min()<0 or not np.isfinite(X.values[idx]).all():
        raise ValueError('Missing or noncontiguous 42-bar history')
    dev = X.values[idx]@np.array(b['beta'])-b['center']
    s = np.exp(b['center']+b['spec'][2]*dev+a[idx])
    assert np.isfinite(s).all() and (s>0).all()
    return s


def predict(d, t, models):
    assert d.index.is_monotonic_increasing and d.index.is_unique
    assert len(models)==2 and all(pd.Timestamp(b['end'])<=t[0] for b in models)
    raw = np.column_stack([scale(d,t,b)*quantiles(b,b['spec'][3])[k] for k,b in enumerate(models)])
    return raw, np.sort(raw,axis=1)


def synthetic():
    rng = np.random.default_rng(SEED)
    idx = pd.date_range('2021-01-01',periods=1950,tz='UTC',freq='4h')
    f = rng.normal(size=(len(idx),48))*np.exp(.4*(idx.hour==12)+.24*rng.normal(size=len(idx)))[:,None]
    d = pd.DataFrame(dict(rv=(f**2).sum(1),r=f.sum(1),rv12=(f[:,-12:]**2).sum(1),
                          rv6=(f[:,-6:]**2).sum(1),neg=(np.minimum(f,0)**2).sum(1),
                          bpv=abs(f[:,1:]*f[:,:-1]).sum(1)*np.pi/2*48/47),index=idx)
    assert cell(idx).max()==17 and len(np.unique(cell(idx)))==18
    models = [fit(d.iloc[:1500], s) for s in [('HF',1.,1.,'half'),('HAR',.75,.8,'t')]]
    t = idx[1500:]
    raw, q = predict(d,t,models)
    assert (q[:,0]<=q[:,1]).all() and (q>0).all()
    for i in (0,52,339):
        copy = d.loc[:t[i]].copy()
        copy.iloc[-1] = 9.e6
        np.testing.assert_allclose(predict(copy,t[:i+1],models)[0],raw[:i+1],atol=1e-10,rtol=0)
    # Check the HAR filter and seasonal correction against a direct single row.
    b=models[1]
    x=observables(d)[:,0]
    s=.75*np.asarray(b['profile'])[cell(idx),0]
    i=1739
    a=np.array([1., *[(x-s)[i-lag:i].mean() for lag in [1,6,42]]])
    pred=np.exp(b['center']+.8*(a@b['beta']-b['center'])+s[i])*b['tq'][1]
    np.testing.assert_allclose(pred,raw[i-1500,1],rtol=1.e-12)
    return True
