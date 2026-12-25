"""Diciembre de 2026, días cerrados de Binance spot. El acceso empieza en panel()."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import hashlib
import json
import re
import time

import numpy as np
import pandas as pd

from download import CACHE, ROOT, fetch
from e16.extend_data import _archive

BASE = 'https://data.binance.vision/data/spot/daily/klines/BTCUSDT/'
START = pd.Timestamp('2026-12-01', tz='UTC')
FREQ = {'5m': 300, '4h': 14400}


def _fetch_day(job):
    interval, day = job
    name = f'BTCUSDT-{interval}-{day}.zip'
    path = CACHE/name
    url = BASE+interval+'/'+name
    ckfile = CACHE/(name+'.CHECKSUM')
    for i in range(4):
        try:
            if ckfile.exists():
                checksum = ckfile.read_bytes()
            else:
                with urlopen(url+'.CHECKSUM',timeout=55) as src:
                    checksum = src.read()
            fields = checksum.decode('ascii').split()
            if (len(fields)!=2 or fields[1].lstrip('*')!=name or
                    not re.fullmatch('[a-fA-F0-9]{64}',fields[0])):
                raise ValueError('CHECKSUM inválido para '+name)
            if path.exists():
                data = path.read_bytes()
            else:
                with urlopen(url,timeout=55) as src:
                    data = src.read()
            digest = hashlib.sha256(data).hexdigest()
            if digest != fields[0].lower() or not data.startswith(b'PK'):
                raise ValueError('Integridad del ZIP inválida para '+name)
            if not ckfile.exists():
                ckfile.write_bytes(checksum)
            if not path.exists():
                path.write_bytes(data)
            return dict(day=day,interval=interval,bytes=len(data),sha256=digest,url=url,
                        retrieved_utc=pd.Timestamp(path.stat().st_mtime,unit='s',tz='UTC').isoformat())
        except (OSError,ValueError) as err:
            if i==3:
                raise RuntimeError('Fallo de descarga o integridad de '+name) from err
            time.sleep(1.5*(i+1))


def _read(record):
    day, interval = record['day'], record['interval']
    path = CACHE/f'BTCUSDT-{interval}-{day}.zip'
    raw = pd.read_csv(path,header=None,compression='zip')
    if raw.shape[1]!=12 or raw.empty or not all(
            pd.api.types.is_integer_dtype(raw[j]) for j in (0,6)):
        raise ValueError('Formato de velas inválido en '+path.name)
    sec = FREQ[interval]
    unit = 'us' if raw[0].median()>1e15 else 'ms'
    ticks = sec*(10**6 if unit=='us' else 1000)
    grid = pd.date_range(day,tz='UTC',freq=f'{sec}s',periods=86400//sec,name='origin')
    t = pd.DatetimeIndex(pd.to_datetime(raw[0],unit=unit,utc=True),name='origin').astype(grid.dtype)
    b = raw[[1,2,3,4,5,8]].astype(float)
    b.columns = ['o','h','l','c','vol','trades']
    bad_time = raw[6]-raw[0]!=ticks-1
    bad = (bad_time | ~np.isfinite(b).all(axis=1) | (b.l<=0) | (b.vol<0) |
           (b.trades<0) | (b.h<b[['o','c']].max(axis=1)) | (b.l>b[['o','c']].min(axis=1)))
    record.update(unit=unit,rows=len(t),expected_rows=len(grid),duplicates=int(t.duplicated().sum()),
                  invalid=int(bad.sum()),gaps=len(grid.difference(t)),exact_grid=bool(t.equals(grid)),
                  offgrid=int((t!=t.floor(f'{sec}s')).sum()),invalid_close_time=int(bad_time.sum()),
                  zero_volume=int((b.vol==0).sum()),checksum_verified=True)
    b.index=t
    return b


def _anchor():
    """Comprobar el cierre anterior con los archivos mensuales usados para E16."""
    manifest = pd.read_csv(ROOT/'e16/results/extension_sources.csv')
    prices, hashes = [], {}
    for interval, sec in FREQ.items():
        record = fetch((interval,'2026-11'))
        known = manifest[(manifest.month=='2026-11') & (manifest.interval==interval)]
        if not record or known.sha256.tolist()!=[record['sha256']]:
            raise ValueError('No se pudo confirmar el archivo de noviembre de '+interval)
        b = _archive(record)
        if record['invalid'] or not record['exact_grid'] or b.index[-1]+pd.Timedelta(seconds=sec)!=START:
            raise ValueError('Ancla mensual inválida')
        prices.append(float(b.c.iloc[-1]))
        hashes[interval] = record['sha256']
    if prices[0]!=prices[1]:
        raise ValueError('Los cierres de noviembre no coinciden')
    return prices[0], hashes


def panel(out,last_day):
    """Devuelve seis barras por día UTC, desde 1 hasta last_day inclusive."""
    if type(last_day) is not int or not 1<=last_day<=24:
        raise ValueError('El último día de diciembre debe estar entre 1 y 24')
    out = Path(out)
    out.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    anchor, hashes = _anchor()
    stop = START+pd.Timedelta(days=last_day)
    days = pd.date_range(START,stop,freq='D',inclusive='left').strftime('%Y-%m-%d')
    jobs = [(f,d) for d in days for f in FREQ]
    with ThreadPoolExecutor(max_workers=8) as pool:
        sources = list(pool.map(_fetch_day,jobs))
    batches = {f:[] for f in FREQ}
    for record in sources:
        batches[record['interval']].append(_read(record))
    table = pd.DataFrame(sources)
    csv = out/'daily_sources.csv'
    for old in {csv, ROOT/'e17/results/daily_sources.csv'}:
        if old.is_file():
            prior = pd.read_csv(old).set_index('url').sha256
            if not table.url.map(prior).eq(table.sha256).all():
                raise ValueError('Los archivos diarios no coinciden con el manifiesto guardado')
    table.to_csv(csv,index=False)
    qa = dict(instrument='BTCUSDT Binance spot',status='invalid',archives_verified=len(table),
              anchor_close_usdt=anchor,anchor_monthly_sha256=hashes,first_origin=str(START),
              last_origin=str(stop-pd.Timedelta(hours=4)),last_target=str(stop),n_days_scored=last_day,
              timestamp_units=sorted(table.unit.unique().tolist()),return_unit='bp',rv_unit='bp^2')
    for f in FREQ:
        sub = table[table.interval==f]
        for key in ['rows','duplicates','invalid','gaps','offgrid','invalid_close_time','zero_volume']:
            qa[key+'_'+f] = int(sub[key].sum())
    def dump():
        (out/'daily_quality.json').write_text(json.dumps(qa,indent=2,allow_nan=False)+'\n')
    if not table.exact_grid.all() or table.invalid.sum():
        dump()
        raise ValueError('Rejilla o velas diarias inválidas, revisar daily_sources.csv')
    five, four = pd.concat(batches['5m']), pd.concat(batches['4h'])
    grid = pd.date_range(START,stop,freq='4h',inclusive='left',name='origin')
    a = five.resample('4h').agg(dict(o='first',h='max',l='min',c='last',vol='sum',trades='sum'))
    vol_diff = (a.vol-four.vol).abs()
    for name,key in zip(['open','high','low','4h_close','trade_count'],['o','h','l','c','trades']):
        qa['mismatch_'+name] = int(a[key].ne(four[key]).sum())
    qa['volume_difference_above_1e_5'] = int((vol_diff>1e-5).sum())
    prices = np.r_[anchor,five.c.to_numpy()]
    intra = (10000*np.log(prices[1:]/prices[:-1])).reshape(-1,48)
    rv = pd.Series(intra.ravel()**2,index=five.index).resample('4h').sum(min_count=48)
    r = 10000*np.log(a.c/a.c.shift(fill_value=anchor))
    diff_r = np.max(np.abs(intra.sum(axis=1)-r.to_numpy()))
    rv2 = (np.diff(10000*np.log(prices)).reshape(-1,48)**2).sum(axis=1)
    qa.update(ohlcv_agreement=bool(not any(v for k,v in qa.items() if k.startswith('mismatch_'))
                  and qa['volume_difference_above_1e_5']==0),max_abs_volume_difference=float(vol_diff.max()),
              fully_contiguous=bool(a.index.equals(grid) and four.index.equals(grid) and rv.index.equals(grid)),
              max_abs_return_difference_bp=float(diff_r),max_abs_rv_difference_bp2=float(np.max(abs(rv2-rv))),
              positive_rv=int((rv>0).sum()),complete_4h=int(five.c.resample('4h').count().eq(48).sum()),
              n_scored=len(a),min_returns_per_rv=int(np.isfinite(intra).sum(axis=1).min()))
    valid = (qa['ohlcv_agreement'] and qa['fully_contiguous'] and qa['complete_4h']==len(grid)
             and qa['positive_rv']==len(grid) and qa['min_returns_per_rv']==48 and diff_r<1e-7
             and np.allclose(rv2,rv,atol=1e-7,rtol=1e-10))
    qa['status'] = 'ok' if valid else 'invalid'
    dump()
    if not valid:
        raise ValueError('No coinciden velas, rendimientos o varianzas. Revisar daily_quality.json')
    return pd.DataFrame(dict(r=r,rv=rv,scorable=True),index=grid)
