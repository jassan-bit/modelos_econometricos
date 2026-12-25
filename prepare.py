"""Quality-only intake, persisted eligibility and chronological separation."""
from pathlib import Path
import pandas as pd,numpy as np,json
from download import CACHE,ROOT,sha
AUDIT=ROOT/'audit'
LOCAL=ROOT/'.local'
CFG=json.loads((ROOT/'config/design.json').read_text())
VAL=pd.Timestamp(CFG['validation_blocks'][0],tz='UTC')
TEST,END=map(lambda d:pd.Timestamp(d,tz='UTC'), CFG['test'])
def read(interval):
    sec=300 if interval=='5m' else 14400
    offgrid=[]
    frames=[]
    quality=[]
    for row in pd.read_csv(AUDIT/f'sources_{interval}.csv').itertuples():
        path=CACHE/row.url.split('/')[-1]
        assert sha(path)==row.sha256
        a=pd.read_csv(path,header=None,compression='zip')
        assert a.shape[1]==12
        unit='us' if a[0].median()>1e15 else 'ms'
        t=pd.DatetimeIndex(pd.to_datetime(a[0],unit=unit,utc=True))
        assert t.is_monotonic_increasing and (t.strftime('%Y-%m')==row.month).all()
        assert not t.duplicated().any()
        off=t!=t.floor(f'{sec}s')
        if off.any():
            offgrid.extend(t[off])
        dt=sec*(10**6 if unit=='us' else 1000)
        a.index=t
        b=a[[1,2,3,4,5,8]].copy()
        b.columns=['o','h','l','c','vol','trades']
        bad=(~np.isfinite(b).all(axis=1)|(b.l<=0)|(b.h<b[['o','c']].max(axis=1))|
            (b.l>b[['o','c']].min(axis=1))|(b.vol<0)|(b.trades<0)|(a[6]-a[0]!=dt-1))
        b['invalid']=bad
        frames.append(b[~off])
        quality.append(dict(month=row.month,interval=interval,rows=len(a),first=t[0],last=t[-1],unit=unit,
                       duplicates=t.duplicated().sum(),offgrid=off.sum(),invalid=bad.sum(),zero_volume=(b.vol==0).sum()))
    pd.DataFrame({'offgrid_open':offgrid}).to_csv(AUDIT/f'offgrid_{interval}.csv',index=False)
    f=pd.concat(frames)
    assert f.index.is_unique and f.index.is_monotonic_increasing
    pd.DataFrame(quality).to_csv(AUDIT/f'quality_{interval}.csv', index=False)
    return f
def main():
    LOCAL.mkdir(exist_ok=True)
    base=read('5m')
    other=read('4h')
    start=base.index[0].floor('4h')
    dt=pd.date_range(start,END,freq='5min',inclusive='left')
    df=base.reindex(dt)
    df.loc[df.invalid.ne(False),'c']=np.nan
    x=10000*np.log(df.c/df.c.shift())
    gaps=pd.Series(df.invalid.isna(),index=dt)
    idx=dt[::48]
    same=other.reindex(idx)
    block=df.resample('4h')
    count=block.c.count()
    close=df.c.iloc[47::48].set_axis(idx)
    prev=close.shift()
    rv=(x*x).resample('4h').sum(min_count=48)
    r=10000*np.log(close/prev)
    ok=(close==same.c)&same.invalid.eq(False)
    mask=pd.DataFrame(index=idx)
    mask.index.name='origin'
    mask['n_valid_5m']=count
    mask['prev_close']=prev.notna()
    mask['rv_valid']=rv.gt(0)&np.isfinite(rv)
    mask['official_close_ok']=ok
    mask['observed']=((count==48)&ok&mask.rv_valid&prev.notna())
    mask['scorable']=mask.observed & mask.observed.astype(int).shift().rolling(42).sum().eq(42)
    def ts(x):return pd.Timestamp(x,tz='UTC')
    first=ts(CFG['first_training_day'])
    omit_a,omit_b=map(ts,CFG['omitted_training_days'])
    allowed=(idx>=first)&~((idx>=omit_a)&(idx<omit_b))
    fitstop=ts(CFG['training_stop_exclusive'][-1])
    mask['period']=np.select([idx<VAL,idx<fitstop,idx<TEST,idx.year==2025],
                             ['train','validation','margin','test2025'],default='test2026')
    mask['retained']=allowed & mask.observed & (idx<ts(CFG['scored_periods'][-1][1]))
    mask['score']=mask.retained & mask.scorable & ( ((idx>=VAL)&(idx<fitstop)) |
        np.logical_or.reduce([(idx>=ts(a))&(idx<ts(b)) for a,b in CFG['scored_periods']]) )
    mask.to_csv(AUDIT/'eligibility.csv.gz',compression={'method':'gzip','mtime':0})
    mask[~mask.retained | ((idx>=VAL)&~mask.score)].to_csv(AUDIT/'omitted_bars.csv')
    d=dt[gaps]
    rg=pd.Series(d)
    rg.groupby(rg.diff().ne(pd.Timedelta('5min')).cumsum()).agg(['first','last','count']).to_csv(AUDIT/'gaps_5m.csv',index=False)
    out=pd.DataFrame(dict(r=r,rv=rv,scorable=mask.score),index=idx)[mask.retained].copy()
    out.index.name='origin'
    out.loc[out.index<TEST].to_csv(LOCAL/'development.csv')
    out.loc[out.index>=TEST].to_csv(LOCAL/'holdout.csv')
    counts=[]
    dates=CFG['validation_blocks']
    intervals=list(zip(dates[:-1],dates[1:]))+CFG['scored_periods']
    active=out.index
    for k,(a,b) in enumerate(intervals):
        nfit=min(k,6)
        end=ts(CFG['training_stop_exclusive'][nfit])
        tr=active[active<end]
        test=out.loc[out.scorable&(active>=ts(a))&(active<ts(b))].index
        assert len(tr)==CFG['training_days'][nfit]*6
        expected=CFG['validation_days']+CFG['test_days']
        assert len(test)==expected[k]*6 and test.equals(pd.date_range(ts(a),ts(b),freq='4h',inclusive='left'))
        assert tr[-1]+pd.Timedelta('4h')<=test[0]
        counts.append(dict(period=f'V{k+1}' if k<6 else 'test'+str(test[0].year),
           fit_first=tr[0],fit_last=tr[-1],fit_bars=len(tr),first_origin=test.min(),last_origin=test.max(),
           last_target=test.max()+pd.Timedelta('4h'),days=len(test)//6,eligible=len(test),
           expected_95=len(test)*.05,expected_99=len(test)*.01))
    pd.DataFrame(counts).to_csv(AUDIT/'T02_partitions.csv',index=False,float_format='%.3f')
    full=count.eq(48)
    discrep=pd.DataFrame(dict(different_open=block.o.first().ne(same.o),different_high=block.h.max().ne(same.h),
                    different_low=block.l.min().ne(same.l),different_close=~ok,volume_error=(block.vol.sum()-same.vol).abs()>1e-5))
    discrep[full&discrep.any(axis=1)].to_csv(AUDIT/'ohlcv_differences.csv')
    pd.Series(base.index[base.invalid],name='invalid_open').to_csv(AUDIT/'invalid_5m.csv',index=False)
    qa=dict(first_open=str(base.index[0]),last_open=str(base.index[-1]),source_months=int(len(pd.read_csv(AUDIT/'sources_5m.csv'))),
            rows_5m=len(base),duplicates=int(base.index.duplicated().sum()),invalid=int(base.invalid.sum()),
            gaps_5m=int(gaps.sum()),n_4h_calendar=len(idx),rows_4h_official=len(other),complete_4h=int(full.sum()),
            positive_rv=int(mask.rv_valid.sum()),valid_4h=int(mask.observed.sum()),retained_including_state=len(out),
            mismatch_4h_close=int((full&~ok).sum()),mismatch_open=int((full&block.o.first().ne(same.o)).sum()),
            mismatch_high=int((full&block.h.max().ne(same.h)).sum()),mismatch_low=int((full&block.l.min().ne(same.l)).sum()),
            volume_difference_above_1e_5=int((full&((block.vol.sum()-same.vol).abs()>1e-5)).sum()),
            off_grid_5m=int(pd.read_csv(AUDIT/'quality_5m.csv').offgrid.sum()))
    print(qa)
    print(pd.DataFrame(counts).to_string(index=False))
    (AUDIT/'quality.json').write_text(json.dumps(qa,indent=2)+'\n')
    assert len(out) and out.r.notna().all() and out.rv.gt(0).all()
if __name__=='__main__':main()
