"""Fixed E18 rule and retrospective 20-model comparison. See e18/plan.md."""
from engine import ROOT, C, loss, save_json
from e17.replay import PARTS, SIZES, build
from e17.lock import verify
from e17.run import NAMES, SAVED as INPUT
from e17.independent import MODELS as RIVALS
from e18.independent import check
from e18.plot import render
import infer
import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import pandas as pd
from scipy.stats import norm

HOME = ROOT / 'e18'
SAVED = HOME / 'results'
MODELS = RIVALS + ['E18']
LABELS = NAMES + ['Selección por nivel']
SOURCE = ('E17', 'E16-EQ')


def predict(e17_95, equal_99):
    """Pure forecast mapping without the outcome or any estimated parameter."""
    q = np.column_stack([e17_95, equal_99])
    if q.shape[1] != 2 or not np.isfinite(q).all() or np.any(q[:, 0] > q[:, 1]):
        raise ValueError('E18 requires finite, noncrossing source quantiles')
    return q


def select(part, n, folder):
    f = pd.read_parquet(folder / f'{part}_panel.parquet')
    assert np.array_equal(f.model, np.tile(np.repeat(RIVALS, 2), n))
    assert np.array_equal(f.level, np.tile(C, n*len(RIVALS)))
    q = f.var_bp.to_numpy().reshape(n, len(RIVALS), 2)
    v = predict(q[:, RIVALS.index(SOURCE[0]), 0], q[:, RIVALS.index(SOURCE[1]), 1])
    frame = f[f.model == SOURCE[0]].copy()
    y = frame.loss_bp.to_numpy()[::2]
    frame['source_model'] = np.tile(SOURCE, n)
    frame['model'] = 'E18'
    frame['var_raw_bp'] = frame['var_bp'] = v.ravel()
    frame['pinball_bp'] = loss(y, v).ravel()
    frame['hit'] = (y[:, None] > v).ravel()
    frame['crossing'] = False
    return frame


def compare(g, scores, draws, j, identical=False):
    d = scores[:, j] - scores[:, -1]
    if identical:
        assert not d.any()
        dm = p = p2 = reverse = np.nan
        status = 'identical'
    else:
        dm, p2, p, status = infer._dm(g, d)
        assert status == 'ok'
        reverse = norm.cdf(dm)
    ref = scores[:, j].mean()
    result = dict(rival=RIVALS[j], n=len(g), rival_bp=ref, E18_bp=scores[:, -1].mean(),
                  gain_bp=d.mean(), gain_pct=100*d.mean()/ref, status=status, dm=dm,
                  p_one=p, p_reverse=reverse, p_two=p2)
    for block, boot in draws.items():
        suffix = '' if block == 42 else f'_{block}'
        delta = boot[:, j] - boot[:, -1]
        for unit, values in [('bp', delta), ('pct', 100*delta/boot[:, j])]:
            lo, hi = np.quantile(values, [.025, .975])
            result[f'ci_low_{unit}{suffix}'] = lo
            result[f'ci_high_{unit}{suffix}'] = hi
    return result


def adjust(rows, size):
    df = pd.DataFrame(rows)
    test = df.status == 'ok'
    assert test.sum() == size
    for p, col in [('p_one', 'p_holm'), ('p_reverse', 'p_holm_reverse')]:
        df.loc[test, col] = infer._holm(df.loc[test, p])
    df['decision'] = np.select(
        [~test, (df.gain_bp > 0) & (df.p_holm <= .05),
         (df.gain_bp < 0) & (df.p_holm_reverse <= .05)],
        ['identical', 'favorable', 'adverse'], default='inconclusive')
    return df


def means(scores):
    # Use the same summation order even for columns in different memory positions.
    return np.array([math.fsum(v)/len(v) for v in scores.T])


def ordered(mu):
    for j in np.argsort(mu, kind='stable'):
        yield j, dict(model=MODELS[j], name=LABELS[j], rank=1+int((mu < mu[j]).sum()),
                      pinball_bp=mu[j], gain_E0_pct=100*(1-mu[j]/mu[0]), QSS=1-mu[j]/mu[0])


def inference(g, s):
    boot = {h: infer._bootstrap(g, s, h) for h in infer.BLOCKS}
    sets = infer._mcs(s, boot[42])
    assert set(sets) == set(range(len(MODELS))) and all(r['status']=='ok' for r in sets.values())
    return boot, sets


def sensitivity(part, scores):
    """Intersection of all linear inequalities on weight assigned to the 95% score."""
    left, right = 0., 1.
    diff = np.column_stack([means(scores[:, :, k]) for k in range(2)])
    diff = diff[:-1] - diff[-1]
    for d95, d99 in diff:
        if d95 > d99:
            left = max(left, -d99/(d95-d99))
        elif d95 < d99:
            right = min(right, -d99/(d95-d99))
        elif d95 < 0:
            left = 2.
    grid = np.linspace(0, 1, 10001)[:, None]
    feasible = (grid*diff[:, 0]+(1-grid)*diff[:, 1] >= -1e-12).all(axis=1)
    assert np.array_equal(feasible, ((grid >= left-1e-12) & (grid <= right+1e-12)).ravel())
    return dict(sample=part, feasible=left <= right, min_weight_95=left if left <= right else None,
                max_weight_95=right if left <= right else None,
                rivals_better_at_both=[r for r, d in zip(RIVALS, diff) if (d < 0).all()],
                rivals_worse_at_both=[r for r, d in zip(RIVALS, diff) if (d > 0).all()])


def evaluate(part, forecast, folder, out):
    f = pd.read_parquet(folder / f'{part}_panel.parquet')
    t = pd.DatetimeIndex(forecast.origin.iloc[::2])
    n = len(t)
    y = forecast.loss_bp.values[::2]
    g = infer._grid(t)
    q = np.concatenate([f.var_bp.to_numpy().reshape(n, 19, 2),
                        forecast.var_bp.to_numpy().reshape(n, 1, 2)], axis=1)
    raw = np.concatenate([f.var_raw_bp.to_numpy().reshape(n, 19, 2), q[:, -1:]], axis=1)
    scores = loss(y, q)
    assert np.array_equal(scores[:, :-1].ravel(), f.pinball_bp)
    assert np.array_equal(scores[:, -1].ravel(), forecast.pinball_bp)
    regimes = forecast.regime.values[::2]
    subsets = [('regime', r, regimes == r) for r in ['low','middle','high']]
    if part == 'historical':
        subsets.extend(('year', str(yr), t.year == yr) for yr in [2025, 2026])
    ranking, coverage, pairs, groups = [], [], [], []
    for k, c in enumerate(C):
        s = scores[:, :, k]
        draws, sets = inference(g, s)
        for j, row in ordered(means(s)):
            tests = infer._coverage(g, y, q[:, j, k], c)
            coverage.append(dict(level=c, model=MODELS[j], n=n, **tests))
            ranking.append(dict(level=c, n=n, **row, mean_var_bp=tests['mean_var_bp'],
                                exceptions=tests['exceptions'], expected=tests['expected'],
                                rate=tests['rate'], coverage_error_pp=100*(tests['rate']-(1-c)),
                                crossings=int((raw[:, j, 0] > raw[:, j, 1]).sum()), **sets[j]))
        for j, rival in enumerate(RIVALS):
            pairs.append(dict(level=c, **compare(g, s, draws, j, rival==SOURCE[k])))
        for group, label, mask in subsets:
            if mask.any():
                for j, row in ordered(means(s[mask])):
                    hits = y[mask] > q[mask, j, k]
                    groups.append(dict(group=group, segment=label, level=c, n=mask.sum(),
                                       **row, exceptions=hits.sum(), rate=hits.mean()))
    tests = adjust(pairs, 36)
    # The average is taken within a forecast origin, retaining cross-quantile dependence.
    joint = scores.mean(axis=2)
    draws, sets = inference(g, joint)
    joint_tests = adjust([compare(g, joint, draws, j) for j in range(len(RIVALS))], 19)
    both = [dict(n=n, **row, **sets[j]) for j, row in ordered(means(joint))]
    summary = sensitivity(part, scores)
    summary['rivals_significantly_worse_at_both'] = [
        model for model in RIVALS if (tests.loc[tests.rival == model, 'decision'] == 'favorable').all()]
    for name, table in [('ranking', ranking), ('coverage', coverage), ('pairs', tests),
                        ('subgroups', groups), ('joint_ranking', both), ('joint_pairs', joint_tests)]:
        pd.DataFrame(table).to_csv(out / f'{part}_{name}.csv', index=False)
    return summary


def compute(out, folder=INPUT):
    from e17.independent import check as check_inputs
    check_inputs(INPUT)
    if folder != INPUT:
        for part in PARTS:
            path = f'{part}_panel.parquet'
            pd.testing.assert_frame_equal(pd.read_parquet(INPUT/path), pd.read_parquet(folder/path),
                                          check_exact=True)
    out.mkdir(parents=True, exist_ok=True)
    records = pd.concat([select(p, n, folder) for p, n in zip(PARTS, SIZES)], ignore_index=True)
    records.to_parquet(out/'forecasts.parquet', index=False, compression='zstd', compression_level=9)
    records = pd.read_parquet(out/'forecasts.parquet')
    stats = {}
    for part in PARTS:
        stats[part] = evaluate(part, records[records.split==part], folder, out)
    save_json(out/'sensitivity.json', stats)
    render(out)
    audit = check(out)
    save_json(out/'verification.json', audit)
    print('E18 verified:', [(p, audit[p]['origins'], audit[p]['holm_wins']) for p in PARTS])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT/'.local/e18_reproduction')
    parser.add_argument('--from-prices', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if out == SAVED.resolve() or out == INPUT.resolve():
        raise ValueError('Choose a separate destination to protect the published archives')
    params = verify()
    if args.from_prices:
        with TemporaryDirectory() as tmp:
            build(Path(tmp), params)
            compute(out, Path(tmp))
    else:
        compute(out)
    for path in sorted(SAVED.glob('*.csv')):
        pd.testing.assert_frame_equal(pd.read_csv(path), pd.read_csv(out/path.name),
                                      rtol=1.e-9, atol=1.e-10)
    pd.testing.assert_frame_equal(pd.read_parquet(SAVED/'forecasts.parquet'),
                                  pd.read_parquet(out/'forecasts.parquet'), check_exact=True)


if __name__ == '__main__':
    main()
