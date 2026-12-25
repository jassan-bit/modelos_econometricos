"""Independent E20 reconstruction from the E19 inputs and frozen coefficients."""
import argparse
from itertools import product
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import genpareto

HOME = Path(__file__).resolve().parent
BASE = HOME.parent / 'e19'
BAR = pd.Timedelta(hours=4)
LEVELS = (.95, .99)
START = pd.Timestamp('2024-12-25', tz='UTC')
STOP = pd.Timestamp('2026-12-25', tz='UTC')
SPECS = list(product((.90, .875, .925), (6, 42, 168), (.04, .12, .30), (0., .5)))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def difference(actual, expected, tol=1.e-9):
    a, b = np.asarray(actual, float), np.asarray(expected, float)
    require(a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all(),
            'Missing or invalid numerical values')
    np.testing.assert_allclose(a, b, rtol=0., atol=tol)
    return float(np.abs(a - b).max())


def selection(params):
    grid = pd.read_csv(HOME / 'grid.csv', float_precision='round_trip')
    folds = pd.read_csv(HOME / 'folds.csv', float_precision='round_trip')
    expected = set(product(range(len(SPECS)), LEVELS))
    require(len(grid) == len(expected) and set(zip(grid.candidate, grid.level)) == expected,
            'Incomplete selection grid')
    require(len(folds) == len(expected)*6, 'Wrong number of validation folds')
    error = 0.
    for row in grid.itertuples():
        f = folds[(folds.candidate == row.candidate) & (folds.level == row.level)]
        require(sorted(f.n) == sorted([360, 366, 366, 372, 366, 324]), 'Wrong validation dates')
        if 'fold' in f:
            require(f.fold.nunique() == 6, 'Repeated validation fold')
        mu = math.fsum(f.n * f.loss_bp) / 2154
        error = max(error, difference(mu, row.mean_loss_bp, 1.e-10))
    for k, level in enumerate(LEVELS):
        g = grid.loc[grid.level == level].sort_values('candidate')
        candidate = int(g.loc[g.mean_loss_bp.idxmin(), 'candidate'])
        require(g.loc[g.selected, 'candidate'].tolist() == [candidate] and
                candidate == params['selected'][k], 'Wrong validation minimum')
        difference(params['tails'][k]['spec'], SPECS[candidate], 0.)
    return dict(cv_cells_checked=len(grid), cv_max_abs_difference_bp=error,
                selection_replicated=True)


def scale(history, model):
    """Rebuild seasonal profiles, lag means and scale on the contiguous rows."""
    idx = history.index
    n = int((idx < START).sum())
    require(n == model['n'] == 3960 and pd.Timestamp(model['end']) == START,
            'Unexpected end of the scale fit')
    cells = np.array([d.hour//4 + (12 if d.weekday() == 6 else 6 if d.weekday() == 5 else 0)
                      for d in idx])
    logs = np.log(np.maximum(history[['rv', 'rv12', 'rv6']].to_numpy(), 1.e-8)) * .5
    center = logs[:n].mean(0)
    profile = np.array([logs[:n][cells[:n] == j].mean(0) - center for j in range(18)])
    difference(model['profile'], profile, 1.e-11)
    difference(model['center'], center[0], 1.e-11)
    mode, strength, elasticity, _ = model['spec']
    require(mode in ('HF', 'HAR'), 'Unknown scale specification')
    seasonal = strength * profile[cells]
    z = logs - seasonal
    # Omit the first 42 rows after each interruption in the calibration history.
    slots = 42 + np.flatnonzero(idx[42:] - idx[:-42] == BAR*42)
    eligible = slots < n
    require(eligible.sum() == model['observations'] and
            np.array_equal(slots[~eligible], np.arange(n, len(idx))), 'Incomplete lag profile')
    terms = [np.ones(len(slots))]
    for width in (1, 6, 42):
        windows = np.lib.stride_tricks.sliding_window_view(z[:, 0], width)
        terms.append(windows[slots-width].mean(1))
    if mode == 'HF':
        prev = history.iloc[slots - 1]
        terms.extend([z[slots - 1, 1], z[slots - 1, 2], prev.neg/prev.rv - .5,
                      prev.r/np.sqrt(prev.rv), np.clip(1 - prev.bpv/prev.rv, 0, 1)])
    design = np.column_stack(terms)
    # A separate QR solution checks the OLS coefficients used by E19.
    q, r = np.linalg.qr(design[eligible], mode='reduced')
    estimate = np.linalg.solve(r, q.T @ z[slots[eligible], 0])
    coefficient_error = difference(model['beta'], estimate, 1.e-9)
    logscale = (1 - elasticity)*center[0] + elasticity*(design @ model['beta']) + seasonal[slots, 0]
    s = np.exp(logscale)
    require(np.all(np.isfinite(s)) and np.all(s > 0), 'Nonpositive or missing scale')
    calibration = -history.r.to_numpy()[slots[eligible]] / s[eligible]
    return s[~eligible], calibration, coefficient_error


def check_tail(z, tail, level):
    tau = tail['spec'][0]
    require(tail['threshold'] == tau and tail['level'] == level, 'Wrong threshold or level')
    u = float(np.quantile(z, tau, method='linear'))
    excess = z[z > u] - u
    p = len(excess) / len(z)
    require(len(z) == tail['n'] and len(excess) == tail['excess'] >= 100 and u > 0
            and p > 1 - level, 'Invalid calibration of excesses')
    difference([u, p], [tail['u'], tail['p']], 1.e-10)
    xi, beta = tail['xi'], tail['beta']
    support = 1 + xi*excess/beta
    require(beta > 0 and support.min() > 0, 'Invalid Pareto support')
    difference(tail['min_support'], support.min(), 1.e-10)
    estimated = genpareto(xi, scale=beta)
    opt = tail['optimizer']
    require(opt['converged'] and not opt['boundary'], 'Failed GPD fit')
    difference(opt['objective'], -estimated.logpdf(excess).mean(), 1.e-9)
    delta = float(estimated.isf((1 - level)/p))
    difference(tail['delta'], delta, 1.e-10)
    return u, delta


def replay(losses, scales, tail, threshold, delta):
    """Each transition uses the observed loss only after forming its own quantile."""
    _, half_life, rate, weight = tail['spec']
    rho = math.exp(-math.log(2)/half_life)
    xi, beta, c = tail['xi'], tail['beta'], tail['level']
    standardized = losses / scales
    excess = standardized - threshold
    above = excess > 0
    # Frozen distribution in units of the current scale, including finite endpoints.
    law = genpareto(xi)
    state = np.zeros(len(losses) + 1)
    raw = np.empty(len(losses))
    for i in range(len(losses)):
        factor = math.exp(state[i])
        raw[i] = scales[i] * (threshold + factor*delta)
        severity = (2*law.cdf(excess[i]/(beta*factor)) - 1) if above[i] else 0.
        impulse = float(losses[i] > raw[i]) - (1 - c) + weight*severity
        state[i+1] = min(.70, max(-.70, rho*state[i] + rate*impulse))
    beta_t = beta*np.exp(state[:-1])
    outside = above & (excess >= law.support()[1] * beta_t)
    return raw, state[:-1], standardized, beta_t, above, outside


def verify(out=None):
    out = Path(out) if out is not None else HOME / 'results'
    frozen = json.loads((HOME / 'freeze.json').read_text())
    require(pd.Timestamp(frozen['end']) == START and len(frozen['scale_models']) == 2
            and len(frozen['tails']) == 2, 'Invalid E20 freeze')
    info = selection(frozen)
    history = pd.concat([pd.read_parquet(BASE / 'development.parquet')] +
                        [pd.read_parquet(path) for path in sorted((BASE / 'inputs').glob('bars_*.parquet'))])
    require(history.index.is_monotonic_increasing and history.index.is_unique, 'Unordered inputs')
    times = pd.date_range(START, STOP, freq=BAR, inclusive='left')
    require(history.index[history.index >= START].equals(times), 'Missing state update')
    states = pd.read_parquet(out / 'states.parquet')
    require(pd.DatetimeIndex(states.origin).equals(times.repeat(2)) and
            np.array_equal(states.level, np.tile(LEVELS, len(times))), 'Incomplete state log')
    losses = -history.r.loc[times].to_numpy()
    audit, raw = {}, []
    for k, level in enumerate(LEVELS):
        model, tail = frozen['scale_models'][k], frozen['tails'][k]
        values, train_z, coeff_error = scale(history, model)
        threshold, delta = check_tail(train_z, tail, level)
        pred, path, z, beta_t, high, outside = replay(losses, values, tail, threshold, delta)
        rows = states.iloc[k::2]
        require(np.array_equal(rows.above_threshold, high) and
                np.array_equal(rows.outside_support, outside), 'Incorrect GPD event flags')
        audit[str(level)] = dict(ols_max_abs_error=coeff_error,
              max_scale_error_bp=difference(rows.scale_bp, values, 1.e-8),
              max_standardized_error=difference(rows.z, z),
              max_state_error=difference(rows.state, path),
              max_tail_scale_error=difference(rows.beta_t, beta_t),
              threshold=threshold, delta=delta, excesses=int(high.sum()),
              outside_support=int(outside.sum()))
        if 'var_raw_bp' in rows:
            difference(rows.var_raw_bp, pred, 1.e-8)
        raw.append(pred)
    table = pd.read_parquet(out / 'forecasts.parquet')
    keep = ((times.year == 2025) & (times < pd.Timestamp('2025-12-25', tz='UTC'))) | (
        (times.year == 2026) & ((times < pd.Timestamp('2026-08-25', tz='UTC')) |
                               (times >= pd.Timestamp('2026-09-01', tz='UTC'))))
    origins = times[keep]
    require(len(origins) == 4254 and pd.DatetimeIndex(table.origin).equals(origins.repeat(2))
            and np.array_equal(table.level, np.tile(LEVELS, len(origins))), 'Forecast calendar')
    difference(table.loss_bp, losses[keep].repeat(2), 0.)
    pre = np.column_stack(raw)[keep]
    crossings = pre[:, 0] > pre[:, 1]
    require(np.array_equal(table.crossing, crossings.repeat(2)), 'Wrong crossing flags')
    err = difference(table.var_raw_bp, pre.ravel(), 1.e-8)
    after = difference(table.var_bp, np.sort(pre, axis=1).ravel(), 1.e-8)
    return dict(**info, forecasts_reconstructed=len(table), max_abs_difference_bp=max(err, after),
                state_rows_verified=len(states), unscored_origins=int((~keep).sum()),
                crossings=int(crossings.sum()), lags_checked_utc=True, levels=audit)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=HOME / 'results')
    print(json.dumps(verify(parser.parse_args().out), indent=2, allow_nan=False))
