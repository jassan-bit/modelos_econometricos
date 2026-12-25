"""Verified, unlagged 4 h observables for E19. No network access or file writes.

Each row is indexed by its *opening* instant and becomes known four hours
later. Lag all signals before use. r, r12, r6 and abs5 are in basis points,
all other quantities in squared basis points. Source ZIPs are read only
from P5_CACHE (by default .raw). Original source manifests pin their SHA-256.
"""
import csv
from itertools import islice
import json

import numpy as np
import pandas as pd

from download import CACHE, ROOT, sha

CFG = json.loads((ROOT / 'config/design.json').read_text())


def _sources(development):
    end_month = '2024-12' if development else '2026-11'
    months = pd.period_range(CFG['start_month'], end_month, freq='M').astype(str)
    days = [] if development else list(
        pd.date_range('2026-12-01', periods=24, freq='D').strftime('%Y-%m-%d'))
    records = {}
    sources = [ROOT / 'audit/sources_5m.csv']
    if not development:
        sources.extend(ROOT / 'e17/results' / f'{part}_sources.csv'
                       for part in ('extension', 'daily'))
    for path in sources:
        with path.open(newline='') as stream:
            rows = csv.DictReader(stream)
            if development:
                rows = islice(rows, len(months))
            for row in rows:
                if row['interval'] != '5m':
                    continue
                key = row.get('month') or row['day']
                if row['url'].split('/')[-1] != f'BTCUSDT-5m-{key}.zip':
                    raise ValueError('Unexpected archive for '+key)
                if records.setdefault(key, row['sha256']) != row['sha256']:
                    raise ValueError('Conflicting checksum for '+key)
    expected = list(months) + days
    if set(records) != set(expected):
        raise ValueError('Missing or unexpected dates in the 5m manifests')
    return [(key, records[key]) for key in expected]


def _close(key, digest):
    path = CACHE / f'BTCUSDT-5m-{key}.zip'
    if sha(path) != digest:
        raise ValueError('SHA-256 mismatch for '+path.name)
    a = pd.read_csv(path, header=None, compression='zip')
    if a.empty or a.shape[1] != 12 or not all(
            pd.api.types.is_integer_dtype(a[j]) for j in (0, 6)):
        raise ValueError('Invalid kline format in '+path.name)
    unit, ticks = ('us', 300_000_000) if a[0].median() > 1e15 else ('ms', 300_000)
    t = pd.DatetimeIndex(pd.to_datetime(a[0], unit=unit, utc=True), name='origin')
    if (not t.is_unique or not t.is_monotonic_increasing or
            not t.equals(t.floor('5min')) or
            not (t.strftime('%Y-%m' if len(key)==7 else '%Y-%m-%d') == key).all()):
        raise ValueError('Invalid opening times in '+path.name)
    b = a[[1, 2, 3, 4, 5, 8]].astype(float)
    b.columns = ['o', 'h', 'l', 'c', 'vol', 'trades']
    bad = (~np.isfinite(b).all(axis=1) | (b.l <= 0) | (b.vol < 0) |
           (b.trades < 0) | (b.h < b[['o','c']].max(axis=1)) |
           (b.l > b[['o','c']].min(axis=1)) | (a[6]-a[0] != ticks-1))
    return b.c.mask(bad).set_axis(t)


def build(development=True):
    """Read through December 2024 by default. False adds all dates through Dec 24, 2026.

    Both outputs start in January 2023 and include calendar margins. The omitted
    interval in 2023 is removed only after computing within-bar statistics.
    """
    if type(development) is not bool:
        raise TypeError('development must be True or False')
    close = pd.concat([_close(*pair) for pair in _sources(development)])
    stop = CFG['test'][0] if development else '2026-12-25'
    grid = pd.date_range(CFG['start_month']+'-01', stop, tz='UTC',
                         freq='5min', inclusive='left', name='origin')
    close = close.reindex(grid)
    five = 1e4*np.log(close/close.shift())
    index = grid[::48]
    end = close.iloc[47::48].set_axis(index)
    # Same formula and compensated group reduction as in prepare.py.
    bars = pd.DataFrame(index=index)
    bars['r'] = 1e4*np.log(end/end.shift())
    bars['rv'] = (five*five).resample('4h').sum(min_count=48)
    x = five.to_numpy().reshape(-1, 48)
    x2, absolute = x*x, np.abs(x)
    for k in (12, 6, 3):
        bars[f'rv{k}'] = x2[:, -k:].sum(axis=1)
    for k in (12, 6):
        bars[f'r{k}'] = x[:, -k:].sum(axis=1)
    bars['neg'] = (np.minimum(x, 0)**2).sum(axis=1)
    # Finite-sample correction for 47 adjacent pairs within each 48-return bar.
    bars['bpv'] = (np.pi/2)*(48/47)*(absolute[:, 1:]*absolute[:, :-1]).sum(axis=1)
    bars['maxsq'] = x2.max(axis=1)
    bars['abs5'] = absolute.sum(axis=1)
    a, b = [pd.Timestamp(z, tz='UTC') for z in CFG['omitted_training_days']]
    first = pd.Timestamp(CFG['first_training_day'], tz='UTC')
    bars = bars.loc[(index >= first) & ((index < a) | (index >= b))].copy()
    if not np.isfinite(bars).all().all() or not bars.rv.gt(0).all():
        raise ValueError('Incomplete or invalid bar in the retained calendar')
    np.testing.assert_allclose(x2.sum(axis=1), (five*five).resample('4h').sum(
        min_count=48).to_numpy(), rtol=1e-12, atol=1e-10, equal_nan=True)
    return bars
