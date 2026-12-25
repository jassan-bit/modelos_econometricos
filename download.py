"""Obtain only public, monthly Binance spot archives. Stop on checksum mismatch."""
import json, datetime as dt, hashlib, time, urllib.request, sys, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('P5_CACHE', ROOT/'.raw'))
BASE='https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def get(file,interval):
    path=CACHE/file
    if not path.exists():
        with urllib.request.urlopen(BASE+interval+'/'+file, timeout=55) as response:
            raw=response.read()
        if len(raw)<64 or (file.endswith('zip') and not raw.startswith(b'PK')):
            raise ValueError('unexpected archive format')
        path.write_bytes(raw)
    return path
def fetch(args):
    interval,m=args
    f=f'BTCUSDT-{interval}-{m}.zip'
    for i in range(4):
        try:
            ck=get(f+'.CHECKSUM',interval).read_text().split()[0]
            p=get(f,interval)
            if sha(p)!=ck: raise ValueError('checksum mismatch '+f)
            return dict(month=m,interval=interval,bytes=p.stat().st_size,sha256=ck,url=BASE+interval+'/'+f,
                        retrieved_utc=dt.datetime.fromtimestamp(p.stat().st_mtime,dt.timezone.utc).isoformat())
        except Exception as e:
            if i==3:
                print(f,'FAILED',repr(e),flush=True)
                return None
            time.sleep(1.5*(i+1))
def download(interval='5m'):
    CACHE.mkdir(exist_ok=True,parents=True)
    cfg=json.loads((ROOT/'config/design.json').read_text())
    months=pd.period_range(cfg['start_month'],cfg['last_closed_month'],freq='M').astype(str)
    with ThreadPoolExecutor(max_workers=10) as pool:
        rec=list(pool.map(fetch,[(interval,m) for m in months]))
    ok=[r for r in rec if r is not None]
    print(interval,len(ok),'of',len(months),flush=True)
    if len(ok)!=len(months): raise RuntimeError('incomplete download')
    manifest=pd.DataFrame(ok)
    (ROOT/'audit').mkdir(exist_ok=True)
    file=ROOT/'audit'/('sources_'+interval+'.csv')
    if file.exists():
        old=pd.read_csv(file)
        if not old[old.month.isin(months)].sha256.reset_index(drop=True).equals(manifest.sha256): raise ValueError('Binance revised historical archive. Preserve current version and audit upstream change.')
    if not file.exists() or len(old)!=len(months): manifest.to_csv(file,index=False)
if __name__=='__main__':
    for freq in sys.argv[1:] or ['5m','4h']: download(freq)
