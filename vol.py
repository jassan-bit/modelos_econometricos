"""Paper 5. Estimación fija por máxima verosimilitud y filtrado causal de escala.

Todos los retornos de entrada están en puntos básicos. La varianza realizada
se mide en pb². Ver docs/vol.md para ecuaciones, límites y referencias.
"""
import ctypes as ct
import functools
import math
from pathlib import Path
import subprocess
import tempfile
import time

import numpy as np
from scipy.optimize import minimize
from scipy.special import stdtr, stdtrit, gammaln

LEVELS = np.array([0.95, 0.99])
TRUNCATION = 1000
MODELS = ('E0', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7', 'E13')
_OPTIONS = dict(maxiter=350, ftol=1.e-11, gtol=2.e-6, maxls=50,
                maxfun=12000, eps=1.e-6)
_PTR = ct.POINTER(ct.c_double)


@functools.lru_cache(maxsize=1)
def _kernel():
    """Una biblioteca privada por proceso, eliminada del disco tras cargarla."""
    src = Path(__file__).resolve().with_suffix('.cpp')
    with tempfile.TemporaryDirectory(prefix='paper5_vol_') as temp:
        so = Path(temp) / 'filters.so'
        subprocess.run(['g++', '-std=c++17', '-O3', '-shared', '-fPIC',
                        str(src), '-o', str(so)], check=True)
        fn = ct.CDLL(str(so)).vol_filter
        fn.argtypes = [ct.c_int, ct.c_int, _PTR, _PTR, _PTR, _PTR, _PTR]
        fn.restype = ct.c_double
    return fn


def _setup(m, mean_log_rv):
    # La primera coordenada es log(nu-2). Los restantes dominios corresponden
    # al cambio de variables en _params. Los tres puntos están predefinidos.
    v = (math.log(.1), math.log(78.))
    scale, rho, frac = (-5., 4.), (.01, .9999), (.0001, .9999)
    if m == 0:
        bounds = [scale, rho, frac]
        initial = [[0., .96, .10], [-.6, .80, .20], [.3, .99, .04]]
    elif m == 2:
        bounds = [rho, (-2., 2.)]
        initial = [[.94, .03], [.85, -.05], [.98, .1]]
    elif m == 3:
        bounds = [scale, rho, frac, (-.999, .999)]
        initial = [[0., .96, .10, .2], [-.6, .80, .20, -.2], [.3, .99, .04, 0.]]
    elif m == 4:
        bounds = [scale, (0., 1.5), rho, (-1.5, 1.5)]
        initial = [[-.4, .22, .95, -.04], [0., .13, .98, .02], [-.7, .4, .75, 0.]]
    elif m == 5:
        bounds = [(-11., 1.), (.001, .999), frac, frac, (.5, 2.5), (-.98, .98)]
        initial = [[-2.8, .40, .40, .68, 1.50, .05],
                   [-1.5, .20, .70, .85, 1.00, -.05],
                   [-3.8, .62, .20, .80, 2.00, .1]]
    elif m == 6:
        stay = (.01, .9999)
        bounds = [scale, rho, frac, (.001, 8.), rho, frac, stay, stay]
        initial = [[-1.1, .9, .05, 2.1, .92, .12, .94, .88],
                   [-1.9, .7, .25, 2.2, .98, .05, .82, .95],
                   [-.4, .97, .12, 3., .7, .30, .99, .60]]
    elif m == 7:
        bounds = [scale, (.0001, 1.), rho]
        initial = [[-.4, .1, .95], [0., .055, .98], [-.7, .2, .75]]
    elif m == 13:
        bounds = [scale, rho, frac, (-12., 10.), (.1, 2.5), (-2., 2.), (-1., 2.)]
        x = np.clip(mean_log_rv, -12., 10.)
        initial = [[-.5, .95, .20, x, 1., -.03, .12],
                   [-.2, .80, .50, x, .8, .03, .05],
                   [-.8, .98, .10, x, 1.1, .0, .0]]
    return [v]+bounds, [[math.log(nu-2)]+z for nu, z in zip((5., 9., 3.5), initial)]


def _params(m, z):
    """Parámetros naturales en las unidades transformadas. Orden de vol.cpp."""
    p = dict(nu=2+math.exp(z[0]))
    if m in (0, 3):
        level, rho, frac = z[1:4]
        a = rho*frac
        p.update(omega=math.exp(level)*(1-rho), alpha=a, beta=rho-a)
        if m == 3:
            p.update(alpha=a*(1-z[4]), gamma=2*a*z[4])
    elif m == 2:
        p.update(decay=z[1], eta=z[2])
    elif m in (4, 7):
        p.update(omega=z[1]*(1-z[3]), alpha=z[2], beta=z[3])
        if m == 4:
            p.update(gamma=z[4])
    elif m == 5:
        d = z[2]
        phi = (1-d)*z[3]/2
        beta = (d+phi)*z[4]
        p.update(omega=(1-beta)*math.exp(z[1]), d=d, phi=phi, beta=beta,
                 delta=z[5], gamma=z[6])
    elif m == 6:
        level, rho, frac, gap, rho2, frac2, p11, p22 = z[1:]
        p.update(omega1=math.exp(level)*(1-rho), alpha1=rho*frac, beta1=rho*(1-frac),
                 omega2=math.exp(level+gap)*(1-rho2), alpha2=rho2*frac2, beta2=rho2*(1-frac2),
                 p11=p11, p22=p22)
    elif m == 13:
        level, rho, frac, x, phi, tau1, tau2 = z[1:]
        beta, gamma = rho*(1-frac), rho*frac/phi
        p.update(omega=(1-beta)*level-gamma*x, beta=beta, gamma=gamma,
                 xi=x-phi*level, phi=phi, tau1=tau1, tau2=tau2)
    return {k: float(v) for k, v in p.items()}


def _weights(p):
    """Truncamiento de 1-(1-phi*L)(1-L)^d/(1-beta*L)."""
    from scipy.signal import lfilter
    j = np.arange(2., TRUNCATION+1.)
    d, phi, beta = p['d'], p['phi'], p['beta']
    delta = d*np.r_[1., np.cumprod((j-1-d)/j)]
    num = np.r_[delta[0]+phi-beta, delta[1:]-phi*delta[:-1]]
    return lfilter([1.], [1., -beta], num)


def _fi_sigma(y, p):
    w = _weights(p)
    shocks = (np.abs(y)-p['gamma']*y)**p['delta']
    # En t=0 solo hay rezagos previos a la muestra, fijados en una unidad.
    xx = np.r_[np.ones(TRUNCATION), shocks[:-1]]
    power = p['omega']/(1-p['beta'])+np.convolve(xx, w, 'valid')
    return power**(1/p['delta'])


def _fi_nll(y, p):
    s = _fi_sigma(y, p)
    nu = p['nu']
    c = gammaln((nu+1)/2)-gammaln(nu/2)-.5*math.log(math.pi*(nu-2))
    return np.mean(np.log(s)+.5*(nu+1)*np.log1p((y/s)**2/(nu-2)))-c


def _mix_quantiles(h, nu):
    """Mezcla predictiva. Bisección vectorial acotada por cuantiles de estados."""
    a, b, prob = (w[:, None] for w in h.T)
    s1, s2 = np.sqrt(a*(nu-2)/nu), np.sqrt(b*(nu-2)/nu)
    tq = stdtrit(nu, LEVELS)
    lo, hi = np.minimum(s1,s2)*tq, np.maximum(s1,s2)*tq
    for _ in range(56):
        mid = (lo+hi)/2
        cdf = prob*stdtr(nu, mid/s1)+(1-prob)*stdtr(nu, mid/s2)
        left = cdf < LEVELS
        lo, hi = np.where(left, mid, lo), np.where(left, hi, mid)
    return (lo+hi)/2


def _ptr(a):
    return a.ctypes.data_as(_PTR)


def fit_predict(model: str, r: np.ndarray, rv: np.ndarray, n: int):
    """Devuelve VaR de pérdidas para r[n:], bitácora y trayectorias auxiliares.

    Barras completas en orden temporal. r[t] es el retorno que aún no se
    observa al generar q[t-n]. El train fijo r[:n] determina los parámetros.
    """
    start = time.perf_counter()
    if model not in MODELS:
        raise ValueError(f'Modelo no reconocido: {model}')
    m = int(model[1:])
    r = np.asarray(r, dtype=np.float64)
    if r.ndim != 1 or not 2 <= n <= len(r) or not np.isfinite(r).all():
        raise ValueError('Se requiere una serie finita y una ventana de ajuste válida')
    unit = float(np.sqrt(np.mean(r[:n]**2)))
    if not (0 < unit < np.inf):
        raise ValueError('Escala de entrenamiento no válida')
    y = np.ascontiguousarray(r/unit)
    x = None
    if m == 13:
        rv = np.asarray(rv, dtype=np.float64)
        if rv.shape != r.shape or np.any(rv <= 0) or not np.isfinite(rv).all():
            raise ValueError('E13 requiere varianza realizada finita y positiva')
        x = np.ascontiguousarray(np.log(rv/unit**2))
    bounds, initials = _setup(m, np.mean(x[:n]) if m == 13 else 0.)
    yp, xp = _ptr(y), (_ptr(x) if m == 13 else None)
    kernel = _kernel() if m != 5 else None
    sd = ct.c_double(0.)
    def nll(z):
        p = _params(m, z)
        if m == 5:
            val = _fi_nll(y[:n], p)
        else:
            vec = np.array(list(p.values()), dtype=np.float64)
            val = kernel(m, n, yp, xp, _ptr(vec), None, ct.byref(sd))
        return float(val) if np.isfinite(val) else 1.e12

    attempts, eligible = [], []
    for k, init in enumerate(initials):
        res = minimize(nll, init, method='L-BFGS-B', bounds=bounds, options=_OPTIONS)
        valid = bool(res.success and np.isfinite(res.fun) and res.fun < 1.e11)
        attempts.append(dict(start=k+1, converged=valid, iterations=int(res.nit),
                             evaluations=int(res.nfev), message=str(res.message),
                             mean_nll=float(res.fun), initial=_params(m,init)))
        if valid:
            eligible.append((float(res.fun), k, res))
    if not eligible:
        raise RuntimeError(f'{model}: ningún intento válido. {attempts}')
    value, k, res = min(eligible, key=lambda v: v[:2])
    p = _params(m, res.x)
    nu = p['nu']
    diagnostics = {'bounded_coordinates': [i for i,(v,(lo,hi)) in enumerate(zip(res.x,bounds))
                                              if min(v-lo, hi-v) <= 1.e-5]}
    extra = {}
    if m == 5:
        sigma = _fi_sigma(y, p)*unit
        w = _weights(p)
        diagnostics.update(truncation=TRUNCATION, sum_weights=float(w.sum()),
                           min_weight=float(w.min()))
    else:
        out = np.zeros((len(r),3), dtype=np.float64)
        vec = np.array(list(p.values()), dtype=np.float64)
        if not np.isfinite(kernel(m, len(y), yp, xp, _ptr(vec), _ptr(out), None)):
            raise FloatingPointError(f'{model}: trayectoria no finita')
        if m == 13:
            nll(res.x)  # Desviación de medición perfilada solo con el entrenamiento.
            p['measurement_sd'] = sd.value
            diagnostics['persistence'] = p['beta']+p['gamma']*p['phi']
        if m == 6:
            h1, h2, prob = out.T
            sigma = np.sqrt(prob*h1+(1-prob)*h2)*unit
            extra.update(prob1=prob, sigma1=np.sqrt(h1)*unit, sigma2=np.sqrt(h2)*unit)
            diagnostics.update(train_mean_prob1=float(np.mean(prob[:n])),
                               duration1=1./(1-p['p11']), duration2=1./(1-p['p22']))
        else:
            sigma = np.sqrt(out[:,0])*unit
        if m in (0, 3):
            diagnostics['persistence'] = p['alpha']+p['beta']+.5*p.get('gamma',0.)
        if m == 2:
            diagnostics['eta_bp'] = p['eta']*unit
    if m == 6:
        q = _mix_quantiles(out[n:], nu)*unit
    else:
        q = sigma[n:,None]*(math.sqrt((nu-2)/nu)*stdtrit(nu, LEVELS))
    if not (np.isfinite(q).all() and (q>0).all() and (q[:,0] <= q[:,1]).all()):
        raise FloatingPointError(f'{model}: cuantiles inválidos')
    extra['sigma'] = sigma
    info = dict(model=model, n_train=int(n), converged=True, params=p, train_rms_bp=unit,
                mean_nll=value, diagnostics=diagnostics, iterations=int(res.nit),
                attempts=attempts, chosen_start=k+1, seconds=time.perf_counter()-start)
    return q, info, extra


def self_test():
    """Prueba independiente de ecuaciones, verosimilitud y causalidad."""
    import json
    from scipy.stats import t, norm
    from scipy.special import binom
    from numpy.testing import assert_allclose as close
    rng = np.random.default_rng(42)
    n, size = 1000, 1072
    e = rng.standard_t(6, size)*math.sqrt(4/6)
    variance = np.ones(size)
    for j in range(1, size):
        variance[j] = .025+variance[j-1]*(.85+.125*e[j-1]**2)
    r = 100*np.sqrt(variance)*e
    rv = 10000*variance*np.exp(.45*rng.normal(size=size)+.08*(e*e-1))
    for m in MODELS:
        q, info, aux = fit_predict(m, r, rv, n)
        json.dumps(info, allow_nan=False)
        p, scale = info['params'], info['train_rms_bp']
        nu = p['nu']
        tscale = math.sqrt((nu-2)/nu)
        y, x = r/scale, np.log(rv/scale**2)
        h = (aux['sigma']/scale)**2
        f, z = np.log(h), y/np.sqrt(h)
        lp = t.logpdf(y, df=nu, scale=np.sqrt(h)*tscale)
        if m != 'E6':
            close(t.cdf(q, df=nu, scale=aux['sigma'][n:,None]*tscale),
                  np.tile(LEVELS,(size-n,1)), atol=1.e-9, rtol=0.)
        if m == 'E0':
            close(h[1:], (p['omega']+p['alpha']*y*y+p['beta']*h)[:-1])
        elif m == 'E2':
            close(h[1:], (p['decay']*h+(1-p['decay'])*(y-p['eta'])**2)[:-1])
        elif m == 'E3':
            a = p['alpha']+p['gamma']*(y<0)
            close(h[1:], (p['omega']+a*y*y+p['beta']*h)[:-1])
        elif m == 'E4':
            center = t.expect(np.abs, args=(nu,), scale=tscale)
            pred = p['omega']+p['beta']*f+p['alpha']*(np.abs(z)-center)+p['gamma']*z
            close(f[1:], pred[:-1], atol=1.e-10)
        elif m == 'E5':
            # Coeficientes fraccionales por serie binomial y división de polinomios.
            j = np.arange(TRUNCATION+1)
            frac = (-1.)**j*binom(p['d'], j)
            poly = np.convolve(frac, [1., -p['phi']])[:len(j)]
            w = -np.convolve(poly, p['beta']**j)[1:len(j)]
            close(_weights(p), w, atol=1.e-10)
            sh = (np.abs(y)-p['gamma']*y)**p['delta']
            hist = np.r_[np.ones(len(w)), sh]
            for k in [0, 1, n-1, n, size-1]:
                expected = p['omega']/(1-p['beta'])+w@hist[k:k+len(w)][::-1]
                close(h[k]**(p['delta']/2), expected)
        elif m == 'E6':
            prob = aux['prob1']
            s1, s2 = aux['sigma1']/scale, aux['sigma2']/scale
            for i, s in [('1', s1), ('2', s2)]:
                pred = p['omega'+i]+p['alpha'+i]*y*y+p['beta'+i]*s*s
                close(s[1:]**2, pred[:-1])
            close(prob[0], (1-p['p22'])/(2-p['p11']-p['p22']))
            pdf1 = prob*t.pdf(y, df=nu, scale=s1*tscale)
            pdf2 = (1-prob)*t.pdf(y, df=nu, scale=s2*tscale)
            lp = np.log(pdf1+pdf2)
            close(prob[1:], ((p['p11']*pdf1+(1-p['p22'])*pdf2)/(pdf1+pdf2))[:-1])
            c1 = t.cdf(q, df=nu, scale=aux['sigma1'][n:,None]*tscale)
            c2 = t.cdf(q, df=nu, scale=aux['sigma2'][n:,None]*tscale)
            close(c1*prob[n:,None]+c2*(1-prob[n:,None]),
                  np.tile(LEVELS,(size-n,1)), atol=1.e-11, rtol=0.)
        elif m == 'E7':
            # Gradiente numérico respecto de la logvarianza.
            eps = 1.e-5
            def logdensity(a):
                return t.logpdf(y, df=nu, scale=np.exp(a/2)*tscale)
            grad = (logdensity(f+eps)-logdensity(f-eps))/(2*eps)
            pred = p['omega']+p['beta']*f+p['alpha']*grad*2*(nu+3)/nu
            close(f[1:], pred[:-1], atol=1.e-8)
        elif m == 'E13':
            close(f[1:], (p['omega']+p['beta']*f+p['gamma']*x)[:-1], atol=1.e-10)
            err = x-p['xi']-p['phi']*f-p['tau1']*z-p['tau2']*(z*z-1)
            close(np.sqrt(np.mean(err[:n]**2)), p['measurement_sd'])
            lp += norm.logpdf(err, scale=p['measurement_sd'])
        close(-np.mean(lp[:n]), info['mean_nll'], atol=1.e-10, rtol=0.)
        # Modificar también la propia barra objetivo detecta uso contemporáneo.
        for stop in (n+1, n+25, n+60):
            a, b = r[:stop].copy(), rv[:stop].copy()
            a[-1] += 4321.
            b[-1] *= 300.
            shorter, _, _ = fit_predict(m, a, b, n)
            close(shorter, q[:stop-n], atol=1.e-9, rtol=0.)
        print(m, 'OK', flush=True)


if __name__ == '__main__':
    self_test()
