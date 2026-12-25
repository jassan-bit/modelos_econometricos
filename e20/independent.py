"""Rebuild scores, ranks and E20 inference without fitting or inference imports."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HOME = Path(__file__).resolve().parent
MODELS = [f'E{i}' for i in range(17)] + ['E16-EQ', 'E17', 'E18', 'E19', 'E20']
RIVALS = ('E19', 'E18', 'E17', 'E16-EQ')
SOURCES = {0.95: 'E17', 0.99: 'E16-EQ'}
BAR = pd.Timedelta(hours=4)
PERIODS = {
    'historical': [('2025-01-01', '2025-12-25'), ('2026-01-01', '2026-08-25')],
    'extension': [('2026-09-01', '2026-12-01')],
    'december': [('2026-12-01', '2026-12-25')],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def align(frame, **axes):
    expected = pd.MultiIndex.from_product(axes.values(), names=list(axes))
    indexed = frame.set_index(list(axes), verify_integrity=True)
    require(len(indexed) == len(expected) and indexed.index.difference(expected).empty,
            f'Missing or extra coordinates in {list(axes)}')
    return indexed.reindex(expected)


def dm(delta, slots):
    """Direct Bartlett sum through physical lag 41. Interior gaps occupy slots."""
    if not np.any(delta):
        return 0., 1., 1.
    x = np.zeros(slots[-1] + 1)
    x[slots] = delta - delta.mean()
    total = np.dot(x, x)
    for lag in range(1, 42):
        total += 2 * (42 - lag) / 42 * np.dot(x[:-lag], x[lag:])
    require(total > 1.e-14 * np.dot(delta, delta), 'Degenerate HAC variance')
    z = float(delta.sum() / math.sqrt(total))
    return z, .5 * math.erfc(z / math.sqrt(2)), math.erfc(abs(z) / math.sqrt(2))


def holm(p):
    """Monotone step-down adjustment including ties."""
    result, previous = {}, 0.
    for i, key in enumerate(sorted(p, key=p.get)):
        require(0 <= p[key] <= 1, 'Invalid p-value')
        previous = max(previous, (len(p) - i) * p[key])
        result[key] = min(1., previous)
    return result


def sample(part, panel, ranks, pairs):
    spans = [pd.date_range(start, stop, freq=BAR, tz='UTC', inclusive='left')
             for start, stop in PERIODS[part]]
    t = spans[0].append(spans[1:])
    slots = np.asarray((t - t[0]) // BAR, dtype=int)
    n = len(t)
    errors = {}

    def close(name, observed, expected):
        left, right = np.asarray(observed, float), np.asarray(expected, float)
        require(left.shape == right.shape and np.isfinite(left).all() and np.isfinite(right).all(),
                f'{part} invalid {name}')
        np.testing.assert_allclose(left, right, atol=1.e-10, rtol=1.e-10, err_msg=part+' '+name)
        errors[name] = max(errors.get(name, 0.), float(np.max(np.abs(left - right))))

    require(panel.origin.dt.tz is not None and panel.target.dt.tz is not None,
            'Time zone required')
    require((panel.target - panel.origin == BAR).all(), 'Incorrect horizon')
    require((panel.status == 'ok').all() and (panel.split == part).all(),
            'Unsuccessful forecast or wrong sample')
    data = align(panel, origin=t, model=MODELS, level=list(SOURCES))

    def cube(name):
        return data[name].to_numpy().reshape(n, len(MODELS), 2)

    y = cube('loss_bp')
    require(np.isfinite(y).all() and (y == y[:, :1, :1]).all(), 'Inconsistent realized loss')
    raw = cube('var_raw_bp')
    v = np.sort(raw, axis=2)
    close('var_bp', cube('var_bp'), v)
    crosses = raw[:, :, 0] > raw[:, :, 1]
    require((cube('crossing') == crosses[:, :, None]).all(), 'Incorrect crossing flags')
    hits = y > v
    require(np.array_equal(cube('hit'), hits), 'Incorrect exceptions')
    level = np.array(list(SOURCES))
    scores = np.maximum(level * (y - v), (1 - level) * (v - y))
    close('pinball_bp', cube('pinball_bp'), scores)

    table = align(ranks, level=list(SOURCES), model=MODELS)
    tests = align(pairs, level=list(SOURCES), rival=RIVALS)
    require((tests.n == n).all(), 'Wrong number of paired observations')
    if 'n' in table:
        require((table.n == n).all(), 'Ranking sample size')
    require(pd.api.types.is_bool_dtype(tests.favorable), 'Expected boolean favorable flags')
    gains, one, two, reverse, levels = {}, {}, {}, {}, {}
    for k, (c, source) in enumerate(SOURCES.items()):
        require(np.array_equal(v[:, MODELS.index('E18'), k], v[:, MODELS.index(source), k]),
                'E18 must be an exact duplicate of its source at each level')
        means = np.array([math.fsum(col) / n for col in scores[:, :, k].T])
        counts = hits[:, :, k].sum(axis=0)
        places = np.array([1 + (means < mu).sum() for mu in means])
        group = table.loc[c]
        close('pinball_mean_bp', group.pinball_bp, means)
        close('exceptions', group.exceptions, counts)
        close('rate', group.rate, counts / n)
        close('rank', group['rank'], places)
        for name, expected in [
            ('mean_var_bp', v[:, :, k].mean(axis=0)), ('expected', np.full(len(MODELS), n * (1-c))),
            ('QSS', 1 - means/means[0]), ('gain_E0_pct', 100 * (1 - means/means[0])),
            ('error_pp', 100 * (counts/n - (1-c)))
        ]:
            if name in group:
                close(name, group[name], expected)
        if 'crossings' in group:
            close('crossings', group.crossings, crosses.sum(axis=0))
        for rival in RIVALS:
            key = c, rival
            j = MODELS.index(rival)
            d = scores[:, j, k] - scores[:, -1, k]
            gains[key] = float(d.mean())
            stat, one[key], two[key] = dm(d, slots)
            row = tests.loc[key]
            reverse[key] = .5 * math.erfc(-stat / math.sqrt(2)) if np.any(d) else 1.
            close('p_reverse', row.p_reverse, reverse[key])
            close('rival_bp', row.rival_bp, means[j])
            close('E20_bp', row.E20_bp, means[-1])
            close('gain_bp', row.gain_bp, gains[key])
            close('gain_pct', row.gain_pct, 100 * (1 - means[-1] / means[j]))
            close('dm', row.dm, stat)
            close('p_one', row.p_one, one[key])
            close('p_two', row.p_two, two[key])
        levels[str(c)] = dict(e20_rank=int(places[-1]), e20_pinball_bp=float(means[-1]),
                              e20_exceptions=int(counts[-1]), rate=float(counts[-1] / n),
                              best=[m for m, rank in zip(MODELS, places) if rank == 1])

    h8, b8, rev8 = holm(one), holm(two), holm(reverse)
    h6 = holm({key: p for key, p in one.items() if key[1] != 'E18'})
    require(len(h8) == 8 and len(h6) == 6, 'Incorrect hypothesis count')
    for key in one:
        c, rival = key
        unique = (c, SOURCES[c] if rival == 'E18' else rival)
        row = tests.loc[key]
        close('holm8', row.holm8, h8[key])
        close('holm8_two', row.holm8_two, b8[key])
        close('holm8_reverse', row.holm8_reverse, rev8[key])
        close('holm6', row.holm6, h6[unique])
        win = gains[key] > 0 and h8[key] <= .05
        if 'adverse' in tests:
            loss = gains[key] < 0 and rev8[key] <= .05
            require(row.adverse == loss, f'Incorrect adverse flag for {key}')
        require(row.favorable == win, f'Incorrect favorable flag for {key}')
    for c in SOURCES:
        levels[str(c)]['favorable_rivals'] = [
            r for r in RIVALS if gains[c, r] > 0 and h8[c, r] <= .05]
        levels[str(c)]['adverse_rivals'] = [
            r for r in RIVALS if gains[c, r] < 0 and rev8[c, r] <= .05]
        levels[str(c)]['bilateral_wins'] = [
            r for r in RIVALS if gains[c, r] > 0 and b8[c, r] <= .05]
    wins = sum(len(d['favorable_rivals']) for d in levels.values())
    return dict(origins=n, calendar_gap_bars=int(slots[-1] + 1 - n),
                e20_records=2*n, e20_crossings=int(crosses[:, -1].sum()),
                rankings_verified=len(table), comparisons_verified=len(tests),
                unique_comparisons=len(h6), holm_wins=wins, all_eight_favorable=wins == 8,
                holm6_unique_wins=sum(gains[k] > 0 and h6[k] <= .05 for k in h6),
                levels=levels, max_abs_error=errors)


def check(out):
    """Read only the four forecast archives and E20 comparison tables."""
    out = Path(out)
    base = HOME.parent
    e20 = pd.read_parquet(out / 'forecasts.parquet')
    e19 = pd.read_parquet(base / 'e19/results/forecasts.parquet')
    e18 = pd.read_parquet(base / 'e18/results/forecasts.parquet')
    ranking = pd.read_csv(out / 'ranking.csv', float_precision='round_trip')
    pairs = pd.read_csv(out / 'pairs.csv', float_precision='round_trip')
    for frame, model in [(e20, 'E20'), (e19, 'E19'), (e18, 'E18')]:
        require((frame.model == model).all() and frame.split.isin(PERIODS).all(),
                f'Unexpected {model} records')
    for table in [ranking, pairs]:
        require(table['sample'].isin(PERIODS).all(), 'Unexpected sample')
    report = {}
    for part in PERIODS:
        old = pd.read_parquet(base / 'e17/results' / f'{part}_panel.parquet')
        combined = pd.concat([old, e18[e18.split == part], e19[e19.split == part],
                              e20[e20.split == part]],
                             ignore_index=True)
        report[part] = sample(part, combined, ranking[ranking['sample'] == part],
                              pairs[pairs['sample'] == part])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=HOME / 'results')
    print(json.dumps(check(parser.parse_args().out), indent=2, allow_nan=False))
