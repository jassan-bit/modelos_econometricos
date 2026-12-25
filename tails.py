"""Pronósticos de pérdidas en pb a una barra. Especificaciones en docs/tails.md."""
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize
from scipy.signal import lfilter

LEVELS = np.array([0.95, 0.99])
THRESHOLDS = (0.90, 0.875, 0.925)
WARMUP = 42
MIN_EXCEEDANCES = 100


def _check_loss(y, q, c):
    err = y - q
    return float(np.mean(err * (c - (err < 0))))


def _minimize(fun, starts, bounds):
    """Optimización determinista con límites y registro de todos los intentos."""
    trials = []
    valid = []
    for i, x in enumerate(starts):
        ans = minimize(fun, x, method='Nelder-Mead', bounds=bounds,
                       options=dict(maxiter=1500, xatol=1e-8, fatol=1e-10))
        good = bool(ans.success and np.isfinite(ans.fun) and ans.fun < 1e30)
        trials.append(dict(start=list(map(float, x)), success=good,
                           iterations=int(ans.nit), evaluations=int(ans.nfev),
                           objective=float(ans.fun) if good else None,
                           message=str(ans.message)))
        if good:
            valid.append((ans.fun, i, ans.x))
    if not valid:
        raise RuntimeError(f'Ningún arranque convergió en el dominio admisible: {trials}')
    value, i, coef = min(valid, key=lambda v: (v[0], v[1]))
    report = dict(converged=True, attempts=len(starts), selected_start=i,
                  iterations=sum(t['iterations'] for t in trials),
                  objective=float(value), trials=trials)
    return coef, report


def _recursion(initial, persistence, shocks):
    """Devuelve (estado inicial, estado tras la primera innovación, ...)."""
    updates, _ = lfilter([1.0], [1.0, -persistence], shocks,
                         zi=[persistence * initial])
    return np.r_[initial, updates]


def _cav_path(r, pars, q0):
    """q[t] emplea r[t-1]. Primero se filtra la historia de calentamiento."""
    intercept, b, up, *down = pars
    lag = r[:-1]
    shocks = (up * np.maximum(lag, 0) + down[0] * np.maximum(-lag, 0)
              if down else up * np.abs(lag))
    return _recursion(q0, b, intercept + shocks)


@lru_cache(maxsize=10)
def _cav_fit(training_bytes, c, asymmetric):
    """La clave contiene exclusivamente r[:n]. E11 y E12 comparten el ajuste SAV."""
    r = np.frombuffer(training_bytes, dtype=np.float64)
    scale = float(np.mean(np.abs(r)))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Escala nula en el ajuste CAViaR")
    x = r / scale
    q0 = max(1e-8, float(np.quantile(-x[:WARMUP], c)))
    base = max(1e-8, float(np.quantile(-x, c)))

    def objective(pars):
        q = _cav_path(x, pars, q0)
        return _check_loss(-x[WARMUP:], q[WARMUP:], c)

    starts = []
    for b in (0.45, 0.85, 0.97):
        k = base * (1 - b)
        starts.append([0.4*k, b] + [0.6*k]*(2 if asymmetric else 1))
    bounds = [(1e-10, None), (0.0, 0.999)] + [(0.0, None)]*(2 if asymmetric else 1)
    pars, info = _minimize(objective, starts, bounds)
    pars[0] *= scale
    keys = ['intercept_bp', 'persistence'] + (
        ['up', 'down'] if asymmetric else ['absolute'])
    info.update(params=dict(zip(keys, pars.tolist())), init_bp=q0*scale,
                pinball_train_bp=scale*info['objective'], scale_bp=scale)
    return pars, info


def _cav(r, n, c, asymmetric=False):
    pars, info = _cav_fit(r[:n].tobytes(), float(c), asymmetric)
    q = _cav_path(r, pars, info['init_bp'])
    if not np.isfinite(q).all() or np.any(q <= 0):
        raise ValueError("Cuantil CAViaR inválido")
    return q, info


def _gpd_fit(y):
    """Máxima verosimilitud GPD con localización cero sobre excesos positivos."""
    m = float(y.mean())
    z = y / m

    def objective(p):
        xi, logscale = p
        ratio = z * np.exp(-logscale)
        if np.min(1 + xi*ratio) <= 0:
            return 1e40
        kernel = np.log1p(xi*ratio) / xi if xi != 0 else ratio
        return float(logscale + (1 + xi)*kernel.mean() + np.log(m))

    starts = [[xi, np.log1p(-xi)] for xi in (0.01, 0.20, 0.50)]
    (xi, logscale), info = _minimize(objective, starts, [(-0.49, 3.0), (-12., 12.)])
    beta = float(m*np.exp(logscale))
    if beta <= 0 or not np.isfinite(beta) or np.min(1 + xi*y/beta) <= 0:
        raise ValueError("Soporte GPD o escala inadmisible")
    info.update(params=dict(xi=float(xi), beta=beta),
                boundary=bool(xi <= -.49+1e-7 or xi >= 3-1e-7 or abs(logscale) >= 12-1e-7))
    return float(xi), beta, info


def _gpd_tail(xi, beta, kappa):
    """Exceso pronosticado en unidades del ajuste."""
    log_ratio = np.log(kappa / (1 - LEVELS))
    return beta * (np.expm1(xi*log_ratio)/xi if xi != 0 else log_ratio)


def _shape_fit(y):
    """D'Innocenzo et al. (2026), ecuaciones 1–4. Índice i en tiempo de eventos."""
    logs = np.log1p(y)
    initial = float(logs.mean())

    def objective(p):
        log_omega, alpha = p
        f = _recursion(initial, 1-alpha, np.exp(log_omega)+alpha*logs)[:-1]
        return float(np.mean(np.log(f) + (1 + 1/f)*logs))

    starts = [[np.log(w), a] for w, a in ((1e-5, .005), (1e-4, .04), (.001, .2))]
    bounds = [(np.log(1e-9), np.log(5.0)), (1e-6, .999)]
    (log_omega, a), info = _minimize(objective, starts, bounds)
    omega = float(np.exp(log_omega))
    info.update(params=dict(omega=omega, alpha=float(a), f0=initial),
                boundary=bool(omega <= 1.01e-9 or omega >= 5-1e-7 or
                              a <= 1.1e-6 or a >= .999-1e-7))
    return info


def _shape_series(excess, params):
    """Mapeo de tiempo de sucesos a barras, siempre antes de ver la pérdida actual."""
    events = excess > 0
    alpha = params['alpha']
    shock = params['omega'] + alpha*np.log1p(excess[events])
    f = _recursion(params['f0'], 1-alpha, shock)
    return f[np.cumsum(events, dtype=np.int64) - events]


def _threshold(model, r, n, sigma, prob):
    cav_info = None
    if model == 'E10':
        z = -r / sigma
        u = float(np.quantile(z[:n], prob, method='linear'))
        if u <= 0:
            raise ValueError("El umbral de pérdidas estandarizadas no es positivo")
        threshold = sigma * u
        excess = z - u
        start = 0
    else:
        threshold, cav_info = _cav(r, n, prob)
        excess = -r/threshold - 1
        start = WARMUP
    train = excess[start:n]
    test = excess[n:]
    y = train[train > 0]
    post = test[test > 0]
    if len(y) < MIN_EXCEEDANCES:
        raise ValueError(f"Umbral {prob:g} con únicamente {len(y)} excesos de ajuste")
    kappa = len(y)/len(train) if model == 'E10' else 1-prob
    if kappa <= 1-LEVELS.min():
        raise ValueError("Masa de cola insuficiente para extrapolar")
    if model == 'E11':
        info = _shape_fit(y)
        f = _shape_series(excess[start:], info['params'])
        if not np.isfinite(f).all() or np.min(f) <= 0:
            raise ValueError("Forma dinámica inválida")
        f_train, f_post = f[:n-start], f[n-start:]
        q = threshold[n:, None] * np.exp(f_post[:, None]*np.log(kappa/(1-LEVELS)))
        xi, xi_post = float(f_train.mean()), float(f_post.mean())
        support = 1+y
        post_support = 1+post
        info.update(xi_train_range=[float(f_train.min()), float(f_train.max())],
                    xi_post_range=[float(f_post.min()), float(f_post.max())],
                    xi_train_last=float(f_train[-1]), xi_post_first=float(f_post[0]))
    else:
        xi, beta, info = _gpd_fit(y)
        xi_post = xi
        support = 1 + xi*y/beta
        post_support = 1 + xi*post/beta
        tail = _gpd_tail(xi, beta, kappa)
        if np.any(1 + xi*tail/beta <= 0):
            raise ValueError("Pronóstico GPD fuera del soporte")
        if model == 'E10':
            q = sigma[n:, None] * (u + tail)
            info['params']['u_standardized'] = u
        else:
            q = threshold[n:, None] * (1+tail)
    if not np.isfinite(q).all() or np.any(q <= threshold[n:, None]):
        raise ValueError("Extrapolación de cola no válida")
    if cav_info is not None:
        info['threshold_fit'] = cav_info
        info['params']['sav'] = cav_info['params']
        info['iterations'] += cav_info['iterations']
        info['attempts'] += cav_info['attempts']
    info.update(threshold_probability=prob, kappa=kappa, n_train=len(train), n_post=len(test),
                excess_train=len(y), excess_post=len(post), xi=xi, xi_post=xi_post,
                min_support_train=float(np.min(support)),
                min_support_post=float(post_support.min()) if len(post) else None,
                outside_support_post=int(np.count_nonzero(post_support <= 0)))
    return q, info


def _tail_predictions(model, r, n, sigma):
    thresholds = {}
    sensitivity = {}
    for prob in THRESHOLDS:
        key = str(prob)
        try:
            path, fit = _threshold(model, r, n, sigma, prob)
        except (RuntimeError, ValueError, FloatingPointError) as exc:
            if prob == THRESHOLDS[0]:
                raise
            thresholds[key] = dict(converged=False, reason=str(exc))
            continue
        thresholds[key] = fit
        if prob == THRESHOLDS[0]:
            q = path
        else:
            sensitivity[key] = path
    first = thresholds[str(THRESHOLDS[0])]
    shapes = [d['xi'] for d in thresholds.values() if d['converged']]
    info = dict(thresholds=thresholds, params=first['params'], converged=True,
                attempts=first['attempts'], iterations=first['iterations'],
                xi_range_by_threshold=[min(shapes), max(shapes)])
    return q, info, {'sensitivity': sensitivity}


def _linear_quantile(y, X, c):
    """LP dual de la regresión cuantílica. Solo una restricción por columna."""
    scale = np.sqrt(np.mean(X**2, axis=0))
    if np.any(scale == 0):
        raise ValueError("Regresor de escala nula en HAR-QREG")
    W = X / scale
    if np.linalg.matrix_rank(W) < W.shape[1]:
        raise ValueError("Matriz singular en HAR-QREG")
    b = (1-c)*W.sum(axis=0)
    res = linprog(-y, A_eq=W.T, b_eq=b, bounds=(0., 1.), method='highs-ds',
                  options={'maxiter': 100000, 'primal_feasibility_tolerance': 1e-8,
                           'dual_feasibility_tolerance': 1e-8})
    if not res.success:
        raise RuntimeError(f"HAR-QREG: {res.message}")
    beta = -res.eqlin.marginals / scale
    primal = _check_loss(y, X @ beta, c)
    dual = float(-res.fun / len(y) - (1-c)*y.mean())
    gap = abs(primal-dual)
    if gap > 1e-7*max(1., abs(primal)):
        raise RuntimeError(f"Brecha primal-dual demasiado alta: {gap}")
    params = dict(zip(['intercept_bp', 'vol1', 'vol6', 'vol42'], beta.tolist()))
    return beta, dict(converged=True, attempts=1, iterations=int(res.nit),
                      params=params, pinball_train_bp=primal, duality_gap_bp=gap)


def _har_design(series):
    obs = pd.Series(series, dtype=np.float64).shift(1)
    lagged = [np.sqrt(obs.rolling(h).mean().to_numpy()) for h in (1, 6, 42)]
    return np.column_stack([np.ones(len(series)), *lagged])


def fit_predict(model, r, rv, n, sigma):
    """Ajustar una vez con r[:n] y pronosticar r[n:] en puntos básicos de pérdida.

    sigma contiene la predicción de E0 para cada barra, incluidas las de entrenamiento.
    rv es la varianza realizada en pb² de cada barra. Se usa únicamente para E14.
    Las columnas de q corresponden al 95 % y al 99 %, sin ordenar a posteriori.
    """
    r = np.asarray(r, dtype=np.float64)
    n = int(n)
    if r.ndim != 1 or not 0 < n < len(r) or not np.all(np.isfinite(r)):
        raise ValueError("Retornos no finitos, dimensiones o partición inválidas")
    if model != 'E1' and n <= WARMUP:
        raise ValueError("Historia de entrenamiento insuficiente")
    if model == 'E1':
        w = min(n, 2190)
        hist = pd.Series(-r).shift().rolling(w)
        q = np.column_stack([hist.quantile(c, interpolation='linear').to_numpy()[n:]
                             for c in LEVELS])
        return q, dict(converged=True, params=dict(window=w, interpolation='linear'),
                       attempts=1, iterations=0), {}
    if model in ('E10', 'E11', 'E12'):
        if model == 'E10':
            sigma = np.asarray(sigma, dtype=np.float64)
            if sigma.shape != r.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0):
                raise ValueError("Filtro de escala E0 inválido")
        return _tail_predictions(model, r, n, sigma)
    if model not in ('E8', 'E9', 'E14', 'E14C'):
        raise ValueError(f"Modelo desconocido: {model}")
    if model in ('E14', 'E14C'):
        variance = np.asarray(rv, dtype=np.float64) if model == 'E14' else r**2
        if variance.shape != r.shape or not np.all(np.isfinite(variance)) or np.any(variance < 0):
            raise ValueError("Medida de varianza inválida")
        X = _har_design(variance)
    q = np.empty((len(r)-n, len(LEVELS)))
    fits = {}
    for j, c in enumerate(LEVELS):
        if model in ('E8', 'E9'):
            path, fit = _cav(r, n, c, asymmetric=model == 'E9')
            q[:, j] = path[n:]
        else:
            beta, fit = _linear_quantile(-r[WARMUP:n], X[WARMUP:n], c)
            q[:, j] = np.einsum('ij,j->i', X[n:], beta)
        fits[str(c)] = fit
    if not np.isfinite(q).all():
        raise ValueError("Pronósticos no finitos")
    return q, dict(converged=True, params={c:f['params'] for c,f in fits.items()},
                   iterations=sum(x['iterations'] for x in fits.values()),
                   attempts=sum(x['attempts'] for x in fits.values()), by_level=fits), {}


def self_test():
    """Contrastes sin datos de mercado. Se puede ejecutar con python tails.py."""
    import json
    from scipy.stats import genpareto

    rng = np.random.default_rng(42)
    n, size = 2600, 2840
    r = np.empty(size)
    sigma = np.empty(size)
    z = rng.standard_t(6, size=size) * np.sqrt(4/6)
    sigma[0] = 100.
    for i in range(size):
        if i:
            sigma[i] = np.sqrt(400 + .1*r[i-1]**2 + .86*sigma[i-1]**2)
        r[i] = sigma[i]*z[i]
    rv = sigma**2*rng.gamma(shape=8, scale=1/8, size=size)
    checks = []
    for model in ('E1', 'E8', 'E9', 'E10', 'E11', 'E12', 'E14', 'E14C'):
        q, info, extra = fit_predict(model, r, rv, n, sigma)
        assert q.shape == (size-n, 2) and np.all(np.isfinite(q)) and info['converged']
        json.dumps(info, allow_nan=False)
        if model == 'E1':
            for t in (n, n+50, size-1):
                np.testing.assert_allclose(q[t-n], np.quantile(-r[t-2190:t], LEVELS))
        elif model in ('E8', 'E9'):
            for j, c in enumerate(LEVELS):
                d = info['params'][str(c)]
                up = d['up'] if model == 'E9' else d['absolute']
                down = d['down'] if model == 'E9' else d['absolute']
                expected = (d['intercept_bp'] + d['persistence']*q[:-1, j]
                            + up*np.maximum(r[n:-1], 0) + down*np.maximum(-r[n:-1], 0))
                np.testing.assert_allclose(expected, q[1:, j])
        elif model in ('E10', 'E11', 'E12'):
            assert set(extra['sensitivity']) == {'0.875', '0.925'}
            for cut, fit in info['thresholds'].items():
                path = q if cut == '0.9' else extra['sensitivity'][cut]
                assert fit['min_support_train'] > 0 and fit['excess_train'] >= MIN_EXCEEDANCES
                kappa, par = fit['kappa'], fit['params']
                if model == 'E10':
                    u = par['u_standardized']*sigma[n:]
                else:
                    s = par['sav']
                    threshold = fit['threshold_fit']['init_bp']
                    us = []
                    for t in range(size):
                        if t >= n:
                            us.append(threshold)
                        threshold = s['intercept_bp'] + s['persistence']*threshold + s['absolute']*abs(r[t])
                    u = np.array(us)
                assert fit['excess_post'] == int(np.sum(-r[n:] > u))
                if model == 'E11':
                    f = fit['xi_post_first']
                    predicted = []
                    for loss, threshold in zip(-r[n:], u):
                        predicted.append(threshold*(kappa/(1-LEVELS))**f)
                        if loss > threshold:
                            f += par['omega'] + par['alpha']*(np.log(loss/threshold)-f)
                    np.testing.assert_allclose(path, predicted)
                else:
                    tail = genpareto.isf((1-LEVELS)/kappa, par['xi'], scale=par['beta'])
                    scale = sigma[n:] if model == 'E10' else u
                    np.testing.assert_allclose(path, u[:, None]+scale[:, None]*tail)
        else:
            v = rv if model == 'E14' else r**2
            for t in (n, n+50, size-1):
                for j, c in enumerate(LEVELS):
                    p = info['params'][str(c)]
                    expected = p['intercept_bp'] + sum(p[f'vol{k}']*np.sqrt(v[t-k:t].mean())
                                                       for k in (1, 6, 42))
                    np.testing.assert_allclose(expected, q[t-n, j])
        for end in (n+1, n+31, size-7):
            a, b = r[:end].copy(), rv[:end].copy()
            a[-1], b[-1] = -1e5, 1e10
            qt, _, alt = fit_predict(model, a, b, n, sigma[:end])
            np.testing.assert_array_equal(qt, q[:end-n])
            for key, value in extra.get('sensitivity', {}).items():
                np.testing.assert_array_equal(alt['sensitivity'][key], value[:end-n])
        checks.append(model)
    np.testing.assert_allclose(_gpd_tail(0., 1., .10), np.log([2., 10.]))
    return dict(models=checks, synthetic_seed=42, train=n, evaluation=size-n,
                truncations_per_model=3, status='ok')


if __name__ == '__main__':
    import json
    print(json.dumps(self_test()))
