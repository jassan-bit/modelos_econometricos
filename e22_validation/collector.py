"""Generate exact 4h input features from manually collected Binance spot 5m closes.
No current/future price requests or automated collector activated.
"""
from pathlib import Path
import sys,argparse,hashlib,json
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
CUTOFF=pd.Timestamp('2026-12-25',tz='UTC')
ANCHOR_SHA='1f592b050c6c8679ebb522846328a86df13142e43c708794e91c98c857f70ef4'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def closes(a):
    if a.shape[1]!=12 or a.empty:raise ValueError('12-column Binance kline format required')
    ts=pd.to_numeric(a.iloc[:,0],errors='raise');end=pd.to_numeric(a.iloc[:,6],errors='raise')
    if not ((ts==ts.astype('int64')).all() and (end==end.astype('int64')).all()):raise ValueError('invalid timestamp')
    unit,step=('us',300_000_000) if ts.median()>1e15 else ('ms',300_000)
    if not (end-ts==step-1).all():raise ValueError('invalid interval closing time')
    t=pd.DatetimeIndex(pd.to_datetime(ts,unit=unit,utc=True),name='origin')
    b=a.iloc[:,[1,2,3,4,5,8]].astype(float);b.columns=['o','h','l','c','vol','trades']
    if not t.is_unique or not t.is_monotonic_increasing or not t.equals(t.floor('5min')) or not np.isfinite(b).all().all() or not (b.l>0).all() or not (b.vol>=0).all() or not (b.trades>=0).all() or not (b.h>=b[['o','c']].max(axis=1)).all() or not (b.l<=b[['o','c']].min(axis=1)).all():raise ValueError('invalid kline values')
    return b.c.set_axis(t)
def aggregate(c,anchor,start,stop):
    start=pd.Timestamp(start);stop=pd.Timestamp(stop)
    if start.tz is None or stop.tz is None or start!=start.floor('4h') or stop!=stop.floor('4h') or stop<=start:raise ValueError('require complete UTC 4h intervals')
    if not c.index.equals(pd.date_range(start,stop,freq='5min',inclusive='left',name='origin')) or not np.isfinite(c).all() or not (c>0).all() or not np.isfinite(anchor) or anchor<=0:raise ValueError('missing/extra 5m candles or missing previous close; no imputation')
    a=pd.concat([pd.Series([anchor],index=pd.DatetimeIndex([start-pd.Timedelta('5min')])),c])
    five=(1e4*np.log(a/a.shift())).iloc[1:];idx=c.index[::48];end=c.iloc[47::48].set_axis(idx)
    b=pd.DataFrame(index=idx);prev=np.r_[anchor,end.to_numpy()[:-1]]
    b['r']=1e4*np.log(end/prev);b['rv']=(five*five).resample('4h').sum(min_count=48)
    x=five.to_numpy().reshape(-1,48);x2=x*x;absolute=abs(x)
    for k in (12,6,3):b[f'rv{k}']=x2[:,-k:].sum(1)
    for k in (12,6):b[f'r{k}']=x[:,-k:].sum(1)
    b['neg']=(np.minimum(x,0)**2).sum(1);b['bpv']=(np.pi/2)*(48/47)*(absolute[:,1:]*absolute[:,:-1]).sum(1);b['maxsq']=x2.max(1);b['abs5']=abs(x).sum(1)
    if not np.isfinite(b).all().all() or not (b.rv>0).all():raise ValueError('bad aggregate')
    return b
def build(anchor_zip,raw_file,stop,out):
    if sha(anchor_zip)!=ANCHOR_SHA:raise ValueError('December 24 official archive SHA mismatch')
    old=closes(pd.read_csv(anchor_zip,header=None,compression='zip'))
    assert old.index.equals(pd.date_range('2026-12-24',periods=288,freq='5min',tz='UTC',name='origin'))
    stop=pd.Timestamp(stop)
    if stop>pd.Timestamp.now(tz='UTC'):raise ValueError('future close')
    f=Path(raw_file);raw=pd.DataFrame(json.loads(f.read_text())) if f.suffix=='.json' else pd.read_csv(f,header=None)
    d=aggregate(closes(raw),float(old.iloc[-1]),CUTOFF,stop)
    path=Path(out)
    if path.exists():raise FileExistsError(path)
    d.to_parquet(path,compression='zstd')
    manifest=dict(source='BTCUSDT spot Binance 5m; manually retrieved; reviewer verify source metadata',anchor_zip_sha256=sha(anchor_zip),raw_sha256=sha(raw_file),aggregate_sha256=sha(path),start=str(CUTOFF),end=str(stop),n=len(d),built_at=str(pd.Timestamp.now(tz='UTC')))
    path.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
def self_test():
    rng=np.random.default_rng(42);r=rng.normal(0,1,144);anchor=100.;close=anchor*np.exp(np.cumsum(r)/1e4);t=pd.date_range('2020-01-01',periods=144,freq='5min',tz='UTC',name='origin');a=pd.Series(close,index=t)
    b=aggregate(a,anchor,t[0],t[-1]+pd.Timedelta('5min'))
    np.testing.assert_allclose(b.r,r.reshape(-1,48).sum(1),atol=1e-9)
    np.testing.assert_allclose(b.rv,(r*r).reshape(-1,48).sum(1),atol=1e-9)
    try:aggregate(a.iloc[1:],anchor,t[0],t[-1]+pd.Timedelta('5min'))
    except ValueError:pass
    else:raise AssertionError('gap accepted')
    print('PASS synthetic 5m aggregation and missing bar rejection; raw exchange retrieval not executed')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--anchor-zip');p.add_argument('--raw-file');p.add_argument('--stop');p.add_argument('--out');a=p.parse_args()
    if a.self_test:self_test()
    else:build(a.anchor_zip,a.raw_file,a.stop,a.out)
