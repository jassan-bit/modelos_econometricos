"""Extensión histórica de BTCUSDT. El acceso a Binance solo sucede al llamar panel."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np
import pandas as pd

from download import CACHE, ROOT, fetch, sha

START = pd.Timestamp('2026-08-25', tz='UTC')
EVAL = pd.Timestamp('2026-09-01', tz='UTC')
END = pd.Timestamp('2026-12-01', tz='UTC')
BAR = pd.Timedelta(hours=4)
ANCHOR = START - BAR
MONTHS = ('2026-08', '2026-09', '2026-10', '2026-11')


def _archive(record):
    """Comprobar archivo, malla UTC completa y último instante de cada vela."""
    interval, month = record['interval'], record['month']
    filename = f'BTCUSDT-{interval}-{month}.zip'
    path = CACHE / filename
    expected_sha = path.with_name(filename+'.CHECKSUM').read_text().split()[0]
    if not (sha(path) == expected_sha == record['sha256']):
        raise ValueError('SHA-256 no coincide para '+filename)
    a = pd.read_csv(path, compression='zip', header=None)
    if a.shape[1] != 12 or a.empty:
        raise ValueError('Esquema de vela inesperado en '+filename)
    if not all(pd.api.types.is_integer_dtype(a[j]) for j in (0, 6)):
        raise ValueError('Marcas de apertura o de cierre sin precisión entera en '+filename)
    seconds = 300 if interval == '5m' else 14400
    unit = 'us' if a[0].median() > 1e15 else 'ms'
    ticks = seconds * (10**6 if unit == 'us' else 1000)
    first = pd.Timestamp(month+'-01', tz='UTC')
    grid = pd.date_range(first, first+pd.offsets.MonthBegin(), freq=f'{seconds}s',
                         inclusive='left', name='origin')
    t = pd.DatetimeIndex(pd.to_datetime(a[0], unit=unit, utc=True), name='origin')
    t = t.astype(grid.dtype)
    b = a[[1, 2, 3, 4, 5, 8]].astype(float)
    b.columns = ['o', 'h', 'l', 'c', 'vol', 'trades']
    bad_time = a[6] - a[0] != ticks-1
    bad = (~np.isfinite(b).all(axis=1) | (b.l <= 0) |
           (b.h < b[['o','c']].max(axis=1)) | (b.l > b[['o','c']].min(axis=1)) |
           (b.vol < 0) | (b.trades < 0) | bad_time)
    b.index = t
    record.update(unit=unit, rows=len(t), expected_rows=len(grid),
                  first_open=str(t[0]), last_open=str(t[-1]),
                  duplicates=int(t.duplicated().sum()), gaps=len(grid.difference(t)),
                  offgrid=int((t != t.floor(f'{seconds}s')).sum()),
                  invalid_close_time=int(bad_time.sum()), invalid=int(bad.sum()),
                  zero_volume=int((b.vol==0).sum()), exact_grid=bool(t.equals(grid)),
                  checksum_verified=True)
    return b


def _identity(sources, existing):
    """Detectar revisiones de archivos ya usados sin cambiar el manifiesto base."""
    for entry in sources:
        interval, month = entry['interval'], entry['month']
        base = ROOT / 'audit' / f'sources_{interval}.csv'
        candidates = [existing]
        if month == '2026-08':
            candidates.append(base)
        for old in candidates:
            if not old.is_file():
                continue
            manifest = pd.read_csv(old)
            match = manifest[(manifest.month == month) & (manifest.interval == interval)]
            if len(match) and not (match.sha256 == entry['sha256']).all():
                raise ValueError(f'Archivo revisado en origen para {interval} {month}')


def panel(outdir):
    """Devolver r,rv,scorable para 42 barras de estado y 546 barras puntuables.

    r representa el retorno logarítmico en pb y rv la suma de cuadrados de 48
    retornos de cinco minutos en pb². El índice es la apertura de la barra UTC.
    """
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    csv = out / 'extension_sources.csv'
    report = out / 'extension_quality.json'
    jobs = [(interval, m) for interval in ('5m','4h') for m in MONTHS]
    with ThreadPoolExecutor(max_workers=8) as pool:
        sources = list(pool.map(fetch, jobs))
    missing = [job for job, entry in zip(jobs,sources) if entry is None]
    if missing:
        raise RuntimeError(f'No se verificaron todos los archivos de Binance: {missing}')
    _identity(sources, csv)
    frames = {'5m': [], '4h': []}
    for entry in sources:
        frames[entry['interval']].append(_archive(entry))
    pd.DataFrame(sources).to_csv(csv, index=False)
    audit = dict(instrument='BTCUSDT Binance spot', source_months=len(MONTHS),
                 archives_verified=len(sources), first_origin=str(START),
                 first_evaluation_origin=str(EVAL), last_origin=str(END-BAR),
                 last_target=str(END), anchor_origin=str(ANCHOR), anchor_target=str(START),
                 timestamp_units=sorted({e['unit'] for e in sources}),
                 return_unit='bp', rv_unit='bp^2', status='invalid')
    for interval in frames:
        subset = [item for item in sources if item['interval']==interval]
        for key in ('rows','duplicates','offgrid','gaps','invalid_close_time','invalid'):
            audit[key+'_'+interval] = sum(item[key] for item in subset)
    if any(not item['exact_grid'] or item['invalid'] for item in sources):
        report.write_text(json.dumps(audit,indent=2)+'\n')
        raise ValueError('Datos incompletos o velas inválidas. Revisar extension_sources.csv')

    # Se conserva la barra de 20:00 UTC del 24 de agosto como ancla, sin reemitirla.
    five = pd.concat(frames['5m'])
    four = pd.concat(frames['4h'])
    index = pd.date_range(ANCHOR, END, freq='4h', inclusive='left', name='origin')
    official = four.loc[index]
    returns = 10000*np.log(five.c/five.c.shift())
    grouped = five.loc[ANCHOR:].resample('4h')
    reconstructed = grouped.agg({'o':'first','h':'max','l':'min','c':'last',
                                 'vol':'sum','trades':'sum'}).loc[index]
    counts = grouped.c.count().loc[index]
    rv = returns.loc[ANCHOR:].pow(2).resample('4h').sum(min_count=48).loc[index]
    closes = reconstructed.c
    r = 10000*np.log(closes/closes.shift())
    volume_error = (reconstructed.vol - official.vol).abs()
    full = counts.eq(48)
    valid_rv = rv.gt(0) & np.isfinite(rv)
    match = closes.eq(official.c)
    observed = full & valid_rv & match & np.isfinite(r)
    previous_42 = observed.astype(int).shift().rolling(42).sum().eq(42)
    scorable = observed & previous_42 & (index>=EVAL)
    panel_out = pd.DataFrame(dict(r=r, rv=rv, scorable=scorable),index=index).iloc[1:].copy()
    requested = pd.date_range(START,END,freq='4h',inclusive='left',name='origin')
    evaluation = pd.date_range(EVAL,END,freq='4h',inclusive='left',name='origin')
    anchor_ok = bool(full.iloc[0] and match.iloc[0] and
                     closes.iloc[0]==five.loc[START-pd.Timedelta(minutes=5),'c'])
    # Verificación independiente de los 48 retornos por barra y su suma telescópica.
    intra = returns.loc[START:].to_numpy().reshape(-1,48)
    rv_err = np.max(np.abs((intra**2).sum(axis=1)-panel_out.rv.to_numpy()))
    telescoping = np.max(np.abs(intra.sum(axis=1)-panel_out.r.to_numpy()))
    audit.update(anchor_close_usdt=float(official.c.iloc[0]), anchor_ok=anchor_ok,
                 ohlcv_scope='anchor plus extension', compared_4h=len(index),
                 complete_4h=int(full.sum()), positive_rv=int(valid_rv.iloc[1:].sum()),
                 mismatch_open=int(reconstructed.o.ne(official.o).sum()),
                 mismatch_high=int(reconstructed.h.ne(official.h).sum()),
                 mismatch_low=int(reconstructed.l.ne(official.l).sum()),
                 mismatch_4h_close=int((~match).sum()),
                 mismatch_trade_count=int(reconstructed.trades.ne(official.trades).sum()),
                 volume_difference_above_1e_5=int((volume_error>1e-5).sum()),
                 max_abs_volume_difference=float(volume_error.max()),
                 n_5m_extension=int(intra.size), n_4h_extension=len(panel_out),
                 min_returns_per_rv=int(np.isfinite(intra).sum(axis=1).min()),
                 max_abs_rv_difference_bp2=float(rv_err),
                 max_abs_return_difference_bp=float(telescoping),
                 n_state_only=int((~panel_out.scorable).sum()),
                 n_scored=int(panel_out.scorable.sum()), n_days_scored=len(evaluation)//6,
                 fully_contiguous=bool(panel_out.index.equals(requested)),
                 exact_scored_grid=bool(panel_out.index[panel_out.scorable].equals(evaluation)))
    audit['ohlcv_agreement'] = not any(audit[key] for key in
        ('mismatch_open','mismatch_high','mismatch_low','mismatch_4h_close','volume_difference_above_1e_5'))
    valid = (audit['ohlcv_agreement'] and anchor_ok and observed.iloc[1:].all() and audit['fully_contiguous'] and
             audit['exact_scored_grid'] and audit['n_state_only']==42 and
             audit['n_scored']==546 and np.isfinite(intra).all() and telescoping<1e-7 and
             np.allclose((intra**2).sum(axis=1),panel_out.rv,rtol=1e-12,atol=1e-8))
    audit['status'] = 'ok' if valid else 'invalid'
    report.write_text(json.dumps(audit,indent=2,allow_nan=False,ensure_ascii=False)+'\n')
    if not valid:
        raise ValueError('Ancla, rendimientos, RV o calendario de la extensión inválidos')
    return panel_out
