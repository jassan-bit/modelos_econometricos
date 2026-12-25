"""Tablas de descripción y ajuste. Solo se ejecutan tras validar la réplica."""
from pathlib import Path
from engine import ROOT, CFG, LABELS, MODELS, VAL, TEST, C, read_panel, load_json
import numpy as np
import pandas as pd

FITS = ROOT / 'fits'
VALIDATION = pd.to_datetime(CFG['validation_blocks'], utc=True)
STOPS = pd.to_datetime(CFG['training_stop_exclusive'], utc=True)
PER_BAR = pd.Timedelta(hours=CFG['h_hours'])
MAIN_POT = str(CFG['POT'][0])


def _model(model):
    label = 'HAR-QREG control r²' if model == 'E14C' else LABELS[int(model[1:])]
    return dict(model=model, name=label)


def _descriptive(data, dev, hold):
    """Muestra de ajuste y paneles de evaluación. Las filas pueden solaparse."""
    windows = [
        ('train_initial', dev[dev.index < STOPS[0]]),
        ('train_final', dev[dev.index < STOPS[-1]]),
        ('validation', dev[dev.scorable]),
    ]
    for k, (a,b) in enumerate(zip(VALIDATION[:-1], VALIDATION[1:]), start=1):
        windows.append((f'V{k}', dev[(dev.index >= a) & (dev.index < b) & dev.scorable]))
    for a,b in CFG['scored_periods']:
        windows.append(('test'+a[:4], hold[(hold.index >= pd.Timestamp(a,tz='UTC')) &
                                           (hold.index < pd.Timestamp(b,tz='UTC')) & hold.scorable]))
    windows.extend([('test', hold[hold.scorable]), ('all_retained', data)])
    rows = []
    for phase, frame in windows:
        r = frame.r
        rv = frame.rv
        assert len(r) and np.isfinite(r).all() and np.isfinite(rv).all() and (rv > 0).all()
        retq = r.quantile([.01, .05, .5, .95, .99])
        rows.append(dict(phase=phase, n=len(r), n_days=frame.index.normalize().nunique(),
                         first_origin=frame.index[0], last_origin=frame.index[-1],
                         last_target=frame.index[-1]+PER_BAR,
                         interruptions=int(np.sum(np.diff(frame.index.asi8) != PER_BAR.value)),
                         r_mean_bp=r.mean(), r_std_bp=r.std(ddof=1), r_skew=r.skew(),
                         r_excess_kurtosis=r.kurt(), r_min_bp=r.min(), r_p01_bp=retq[.01],
                         r_p05_bp=retq[.05], r_median_bp=retq[.5], r_p95_bp=retq[.95],
                         r_p99_bp=retq[.99], r_max_bp=r.max(),
                         loss_p95_bp=-retq[.05], loss_p99_bp=-retq[.01],
                         r_negative_share=(r < 0).mean(), rv_mean_bp2=rv.mean(),
                         rv_median_bp2=rv.median(), sqrt_rv_mean_bp=np.sqrt(rv).mean()))
    return pd.DataFrame(rows)


def _parameters(rows, phase, model, n, info):
    """Recorrer los parámetros naturales de la especificación principal."""
    base = dict(phase=phase, **_model(model), n_fit=n)
    def add(path, x, level=None, kind='parameter'):
        if isinstance(x, dict):
            for key,val in x.items():
                add((path+'.' if path else '')+key, val, level, kind)
        else:
            text = isinstance(x, str)
            rows.append(dict(**base, level=level, kind=kind, parameter=path,
                             value=None if text else x, text_value=x if text else None))
    if 'by_level' in info:
        for c, result in info['by_level'].items():
            add('', result['params'], float(c))
            if 'init_bp' in result:
                add('init_bp', result['init_bp'], float(c), 'initialization')
    else:
        add('', info['params'], kind='setting' if model == 'E1' else 'parameter')
    if 'train_rms_bp' in info:
        add('train_rms_bp', info['train_rms_bp'], kind='normalization')
    if 'thresholds' in info:
        entry = info['thresholds'][MAIN_POT]
        add('threshold_probability', entry['threshold_probability'], kind='setting')
        add('kappa', entry['kappa'], kind='tail_probability')
        if 'threshold_fit' in entry:
            add('sav.init_bp', entry['threshold_fit']['init_bp'], kind='initialization')
    for key,value in info.get('diagnostics', {}).items():
        if key != 'bounded_coordinates':
            add(key, value, kind='diagnostic')


def _convergence(phase, model, n, info):
    """Sumas de trabajo lógico para el ajuste principal, incluso si hubo caché."""
    bounds = []
    if isinstance(info['attempts'], list):
        trials = info['attempts']
        method = 'L-BFGS-B'
        bounds = list(map(str,info['diagnostics']['bounded_coordinates']))
        assert n == info['n_train']
    elif model == 'E1':
        method, trials = 'empirical', []
    elif 'by_level' in info:
        method = 'HiGHS-DS' if model in ('E14', 'E14C') else 'Nelder-Mead'
        trials = []
        for key, result in info['by_level'].items():
            trials.extend(result.get('trials',[result]))
            if model in ('E8','E9'):
                pars = result['params']
                if min(pars['persistence'], .999-pars['persistence']) <= 1e-7:
                    bounds.append(key+'.persistence')
                for term in ('absolute','up','down'):
                    if term in pars and pars[term] <= 1e-7:
                        bounds.append(key+'.'+term)
                if pars['intercept_bp']/result['scale_bp'] <= 1e-10+1e-7:
                    bounds.append(key+'.intercept')
    else:
        method = 'Nelder-Mead'
        fit = info['thresholds'][MAIN_POT]
        trials = fit['trials'] + fit.get('threshold_fit',{}).get('trials', [])
        if fit.get('boundary'):
            bounds.append('tail')
    attempts = len(trials)
    valid = sum(bool(t.get('converged',t.get('success'))) for t in trials)
    iterations = sum(t['iterations'] for t in trials)
    if model != 'E1' and not isinstance(info['attempts'],list):
        assert iterations == info['iterations'] and attempts == info['attempts']
    return dict(phase=phase, **_model(model), n_fit=n, method=method,
                converged=info['converged'], attempts=attempts, successful_attempts=valid,
                failed_attempts=attempts-valid, iterations=iterations,
                wall_s=info['wall_s'], boundary=bool(bounds),
                boundary_details=','.join(bounds), mean_nll=info.get('mean_nll'),
                max_gap_bp=max((f.get('duality_gap_bp',0.) for f in info.get('by_level',{}).values()),
                               default=None) if model in ('E14','E14C') else None)


def _thresholds(rows, phase, panel, n, score, logs):
    """Recalcular los excesos del filtro sobre las barras realmente puntuadas."""
    r = panel.r.to_numpy()
    score = np.asarray(score, dtype=bool)
    assert not score[:n].any() and score.any()
    scale = logs['E0']['train_rms_bp']
    p = logs['E0']['params']
    h = np.ones(len(r))
    for t, y in enumerate(r[:-1]/scale):
        h[t+1] = p['omega'] + p['alpha']*(y*y) + p['beta']*h[t]
    sigma = scale*np.sqrt(h)
    for model in ('E10','E11','E12'):
        for prob in CFG['POT']:
            info = logs[model]['thresholds'][str(prob)]
            base = dict(phase=phase, model=model, threshold=prob,
                        primary=prob==CFG['POT'][0], converged=info['converged'])
            if not info['converged']:
                rows.append(dict(**base, reason=info['reason']))
                continue
            par = info['params']
            if model == 'E10':
                threshold = sigma * par['u_standardized']
                excess = -r/sigma - par['u_standardized']
            else:
                a = par['sav']
                threshold = np.full(len(r), info['threshold_fit']['init_bp'])
                for t,x in enumerate(r[:-1]):
                    threshold[t+1] = (a['intercept_bp'] + a['absolute']*abs(x)
                                      + a['persistence']*threshold[t])
                excess = -r/threshold - 1
            hit = excess > 0
            assert int(hit[n-info['n_train']:n].sum()) == info['excess_train']
            assert int(hit[n:].sum()) == info['excess_post'] and len(r)-n == info['n_post']
            xi = info['xi']
            if model == 'E11':
                series = np.empty(len(r)-n)
                state = info['xi_post_first']
                for i,x in enumerate(excess[n:]):
                    series[i] = state
                    if x>0:
                        state = par['omega'] + (1-par['alpha'])*state + par['alpha']*np.log1p(x)
                assert np.isclose(series.mean(), info['xi_post'], atol=1e-10, rtol=1e-10)
                xi_score = series[score[n:]]
                support = 1+excess
            else:
                xi_score = np.full(score.sum(),xi)
                support = 1+xi*excess/par['beta']
            outside = hit & (support <= 0)
            assert int(outside[n:].sum()) == info['outside_support_post']
            rows.append(dict(**base, reason=None, n_train=info['n_train'],
                             excess_train=info['excess_train'], kappa=info['kappa'],
                             n_post=info['n_post'], excess_post=info['excess_post'],
                             n_margin=info['n_post']-score.sum(),
                             excess_margin=info['excess_post']-hit[score].sum(),
                             n_scored=score.sum(), excess_scored=hit[score].sum(),
                             rate_scored=hit[score].mean(),
                             mean_threshold_scored_bp=threshold[score].mean(),
                             xi_train=xi, xi_scored_mean=xi_score.mean(),
                             xi_scored_min=xi_score.min(), xi_scored_max=xi_score.max(),
                             beta=par.get('beta'), omega=par.get('omega'), alpha=par.get('alpha'),
                             min_support_train=info['min_support_train'],
                             min_support_scored=support[score&hit].min() if (score&hit).any() else None,
                             outside_support_post=info['outside_support_post'],
                             outside_support_scored=outside[score].sum(),
                             boundary=info['boundary']))


def _blend(params, convergence, n):
    weights = load_json(ROOT/'frozen'/'blend.json')['weights']['full']
    jobs = load_json(FITS/'E15.json')['full']
    assert len(weights) == len(jobs) == len(C)
    for c, w, job in zip(C, weights, jobs):
        assert min(w) >= 0 and abs(sum(w)-1)<1e-8 and len(w) == len(CFG['components'])
        assert job['gap_bp'] < 1e-7*max(1.,job['pinball_bp'])
        for comp,value in zip(CFG['components'], w):
            params.append(dict(phase='blend', **_model('E15'), n_fit=n, level=c,
                               kind='weight', parameter=f'weight_E{comp}', value=value, text_value=None))
    convergence.append(dict(phase='blend', **_model('E15'), n_fit=n, method='HiGHS-DS',
                            converged=True, attempts=len(jobs), successful_attempts=len(jobs),
                            failed_attempts=0, iterations=sum(d['iterations'] for d in jobs),
                            wall_s=sum(d['seconds'] for d in jobs), boundary=min(map(min,weights))<=1e-7,
                            boundary_details='zero_weight' if min(map(min,weights))<=1e-7 else '',
                            max_gap_bp=max(d['gap_bp'] for d in jobs)))


def generate(directory):
    """Generar las cuatro tablas sin ajustar ni modificar parámetros."""
    replay = load_json(ROOT/'audit'/'replay.json')
    if not replay['all_parameters_equal']:
        raise RuntimeError('La réplica no coincide con el ajuste congelado')
    final = load_json(FITS/'replay.json')
    locked = load_json(ROOT/'frozen'/'parameters.json')
    assert {m:final[m]['params'] for m in MODELS} == locked
    dev, hold = read_panel('development.csv'), read_panel('holdout.csv')
    assert dev.index[-1]<TEST and hold.index[0]==TEST
    assert dev.scorable.sum()==replay['scored_validation'] and hold.scorable.sum()==replay['scored_test']
    data = pd.concat([dev, hold])
    assert data.index.is_unique and data.index.is_monotonic_increasing and dev[dev.scorable].index[0]==VAL
    params, convergence, thresholds = [], [], []
    for k,stop in enumerate(STOPS):
        n = int((data.index<stop).sum())
        assert n == CFG['training_days'][k]*6
        if k+1 < len(STOPS):
            phase = f'V{k+1}'
            logs = load_json(FITS/f'{phase}.json')
            panel = dev[dev.index<VALIDATION[k+1]]
            score = panel.scorable & (panel.index>=VALIDATION[k])
            assert score.sum() == CFG['validation_days'][k]*6
        else:
            phase = 'replay'
            logs = final
            panel = data
            score = panel.scorable & (panel.index>=TEST)
            assert n == replay['n_fit']
            before = load_json(FITS/'freeze.json')
            for model in MODELS:
                assert before[model]['params'] == locked[model]
                convergence.append(_convergence('freeze', model, n, before[model]))
        assert set(logs) == set(MODELS)
        for model in MODELS:
            _parameters(params, phase, model, n, logs[model])
            convergence.append(_convergence(phase, model, n, logs[model]))
        _thresholds(thresholds, phase, panel, n, score, logs)
    _blend(params, convergence, replay['scored_validation'])
    results = {'T01_descriptive':_descriptive(data,dev,hold),
               'T04_parameters':pd.DataFrame(params),
               'T14_convergence':pd.DataFrame(convergence),
               'POT_diagnostics':pd.DataFrame(thresholds)}
    directory = Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    for name, frame in results.items():
        frame.to_csv(directory/(name+'.csv'),index=False)
    return results


if __name__ == '__main__':
    for name, frame in generate(ROOT/'tables').items():
        print(name, len(frame))
