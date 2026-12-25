"""Recalculate E18 contrasts from matched forecasts. Run python -m e18.significance."""
from engine import ROOT
import argparse
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
import infer
from e18.independent import (RIVALS, MODELS, SOURCES, WINDOWS, _calendar, _dm,
                             _holm, check)

ORIGINAL = ROOT / 'e18' / 'results'
REFERENCE = ROOT / 'e18' / 'significancia'
CUT = .05


def holm(s, family):
    """Check the adjustment using independent array and dictionary algorithms."""
    assert s.index.is_unique and len(s) == family and s.between(0, 1).all()
    res = infer._holm(s)
    second = _holm(s.to_dict(), family)
    np.testing.assert_allclose(res, [second[k] for k in s.index], atol=1e-14, rtol=0)
    return pd.Series(res, index=s.index)


def panel(part):
    all18 = pd.read_parquet(ORIGINAL/'forecasts.parquet')
    base = pd.read_parquet(ROOT/'e17'/'results'/f'{part}_panel.parquet')
    f = pd.concat([base, all18.loc[all18.split == part]], ignore_index=True)
    t = _calendar(part)
    ix = pd.MultiIndex.from_product([t, MODELS, list(SOURCES)], names=['origin','model','level'])
    f = f.set_index(ix.names, verify_integrity=True)
    assert len(f)==len(ix) and ix.difference(f.index).empty
    f = f.reindex(ix)
    def cube(col):
        return f[col].to_numpy().reshape(len(t), len(MODELS), 2)
    v, actual = cube('var_bp'), cube('loss_bp')
    assert np.all(actual == actual[:, :1, :1]) and np.isfinite(v).all()
    errors = actual-v
    score = np.maximum(errors*np.array([.95, .99]), -errors*(1-np.array([.95, .99])))
    np.testing.assert_array_equal(score, cube('pinball_bp'))
    assert np.all(v[:, :, 0] <= v[:, :, 1])
    return infer._grid(t), score, actual[:, 0, 0], v[:, -1, :]


def full_family(g, x, label, part):
    """Bilateral sensitivity including every pair of distinct forecast streams."""
    keep = list(range(20))
    if label != 'mean':
        source = MODELS.index(SOURCES[float(label)])
        assert np.array_equal(x[:, source], x[:, -1])
        keep.remove(source)
    rows = []
    for i, j in combinations(keep, 2):
        d = x[:, i]-x[:, j]
        stat, p2, _, status = infer._dm(g, d)
        if status != 'ok':
            raise ValueError('Unexpected non-testable pair')
        z, up, down = _dm(d, g)
        np.testing.assert_allclose([stat, p2], [z, 2*min(up,down)], atol=1.e-11, rtol=1.e-11)
        rows.append(dict(sample=part, score=label, first=MODELS[i], second=MODELS[j],
                         diff_first_minus_second_bp=d.mean(), dm=stat, p_two=p2))
    return rows


def data(part):
    g, scores, y, q = panel(part)
    targets, allpairs, coverage = [], [], []
    for k, label in enumerate(['0.95','0.99','mean']):
        joint = label == 'mean'
        x = scores.mean(axis=2) if joint else scores[:, :, k]
        boot = infer._bootstrap(g, x, 42)
        allpairs.extend(full_family(g, x, label, part))
        if not joint:
            a = infer._coverage(g, y, q[:,k], float(label))
            for name in ['uc', 'ind', 'cc', 'dq']:
                coverage.append(dict(sample=part, level=label, n=len(g), test=name,
                    exceptions=a['exceptions'], rate=a['rate'], expected=a['expected'],
                    statistic=a['dq' if name=='dq' else 'lr_'+name], p=a['p_'+name]))
        for j, rival in enumerate(RIVALS):
            identity = not joint and rival == SOURCES[float(label)]
            d = x[:, j]-x[:, -1]
            if identity:
                assert not d.any()
                stat = p1 = p2 = np.nan
            else:
                stat, p2, p1, status = infer._dm(g, d)
                assert status == 'ok'
            gain = d.mean()
            ci = 100*(boot[:, j]-boot[:, -1])/boot[:, j]
            low, high = np.quantile(ci, [.025, .975])
            targets.append(dict(sample=part, score=label, rival=rival, n=len(g),
                status='identical' if identity else 'ok', gain_bp=gain, gain_pct=100*gain/x[:, j].mean(),
                ci_low_pct=low, ci_high_pct=high, dm=stat, p_one=p1, p_two=p2))
    a, b, c = map(pd.DataFrame, (targets, allpairs, coverage))
    c['p_holm_8'] = holm(c.p, 8)
    for joint, family, total in [(False,36,342), (True,19,190)]:
        subset = (a.score.eq('mean')==joint) & a.status.eq('ok')
        full = b.score.eq('mean')==joint
        for side in ['one','two']:
            a.loc[subset, 'holm_'+side] = holm(a.loc[subset,'p_'+side], family)
        b.loc[full, 'holm_two_all_pairs'] = holm(b.loc[full, 'p_two'], total)
    ref = b[b.second=='E18'].set_index(['score','first'],verify_integrity=True)
    a['holm_two_all_pairs'] = [ref.loc[(r.score,r.rival),'holm_two_all_pairs']
                               if r.status=='ok' else np.nan for r in a.itertuples()]
    # Pairwise p-values in this sensitivity use the same underlying DM statistic.
    for r in a.query('status == "ok"').itertuples():
        assert abs(r.p_two-ref.loc[(r.score,r.rival),'p_two']) < 1.e-12
    for joint, kind in [(False,'pairs'), (True,'joint_pairs')]:
        main = pd.read_csv(ORIGINAL/f'{part}_{kind}.csv',float_precision='round_trip')
        df = a[a.score.eq('mean')==joint].reset_index(drop=True)
        assert main.rival.equals(df.rival)
        if not joint:
            assert np.array_equal(main.level,df.score.astype(float))
        for col in ['gain_bp','gain_pct','ci_low_pct','ci_high_pct','dm','p_one','p_two','holm_one']:
            np.testing.assert_allclose(df[col], main['p_holm' if col=='holm_one' else col],
                                       atol=1e-11, rtol=1e-11, equal_nan=True)
    cov = pd.read_csv(ORIGINAL/f'{part}_coverage.csv',float_precision='round_trip')
    cov = cov[cov.model=='E18'].set_index('level')
    for row in c.itertuples():
        expected = cov.loc[float(row.level),'p_'+row.test]
        np.testing.assert_allclose(row.p, expected, rtol=1e-10, atol=1e-20)
    return a,b,c


def calculate(out):
    audit = check(ORIGINAL)
    assert sum(r['origins'] for r in audit.values()) == 4254
    a,b,c = [pd.concat(frames,ignore_index=True) for frames in zip(*(data(s) for s in WINDOWS))]
    for joint, count in [(False,108),(True,57)]:
        mask = (a.score.eq('mean')==joint)&a.status.eq('ok')
        for side in ['one','two']:
            a.loc[mask,'holm_'+side+'_all_periods'] = holm(a.loc[mask,'p_'+side], count)
    assert a.status.eq('identical').sum()==6 and len(b)==1596 and len(c)==24
    assert a.loc[a.status.eq('identical'),['dm','p_one','p_two','holm_one','holm_two']].isna().all().all()
    counts = []
    for col in ['holm_one','holm_two','holm_one_all_periods','holm_two_all_periods','holm_two_all_pairs']:
        wins = (a[col] <= CUT) & (a.gain_bp>0)
        losses = (a[col] <= CUT) & (a.gain_bp<0)
        for (sample, score), vals in a.groupby(['sample','score'],sort=False):
            favored = vals.loc[wins.loc[vals.index], 'rival'].tolist()
            worse = vals.loc[losses.loc[vals.index], 'rival'].tolist()
            counts.append(dict(sample=sample,score=score,test=col,valid=vals[col].count(),
                               favorable=len(favored),rivals=' '.join(favored),
                               adverse=len(worse),better_rivals=' '.join(worse)))
    out.mkdir(exist_ok=True, parents=True)
    for filename, table in [('contrastes',a), ('todos_los_pares',b), ('cobertura',c),
                            ('resumen',pd.DataFrame(counts))]:
        table.to_csv(out/f'{filename}.csv',index=False)
    print('Rebuilt 108 level-specific and 57 mean-score tests, 6 identities, '
          '24 coverage diagnostics and 1596 sensitivity contrasts.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT/'.local/e18_significance')
    args = parser.parse_args()
    out = args.out.resolve()
    if out in (REFERENCE.resolve(), ORIGINAL.resolve()):
        raise ValueError('Choose a separate output folder')
    calculate(out)
    for fname in ('contrastes','todos_los_pares','cobertura','resumen'):
        path = fname+'.csv'
        pd.testing.assert_frame_equal(pd.read_csv(out/path), pd.read_csv(REFERENCE/path),
                                      rtol=1e-9, atol=1e-11)
    print('All four published tables verified.')


if __name__=='__main__':
    main()
