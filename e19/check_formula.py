"""Independent direct reconstruction of every selected quantile, and check of the 2024 selection."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t as student

HOME=Path(__file__).resolve().parent


def verify():
    params=json.loads((HOME/'freeze.json').read_text())
    assert params['selected']==[30,25]
    history=pd.concat([pd.read_parquet(HOME/'development.parquet')] +
                      [pd.read_parquet(f) for f in sorted((HOME/'inputs').glob('bars_*.parquet'))])
    frame=pd.read_parquet(HOME/'results/forecasts.parquet')
    t=pd.DatetimeIndex(frame.origin.iloc[::2])
    end=pd.Timestamp('2024-12-25',tz='UTC')
    train=history.index<end
    cells=np.array([stamp.hour//4+(6 if stamp.weekday()==5 else 12 if stamp.weekday()==6 else 0)
                    for stamp in history.index])
    x=np.log(np.maximum(history[['rv','rv12','rv6']].values,1.e-8))/2
    profile=np.array([x[train & (cells==j)].mean(0)-x[train].mean(0) for j in range(18)])
    slots=history.index.get_indexer(t)
    assert slots.min()>42 and np.array_equal(np.repeat(cells[slots],2),frame.time_cell)
    assert np.array_equal(-history.r.values[slots].repeat(2),frame.loss_bp)
    center=x[train,0].mean()
    lag=history.iloc[slots-1]
    out=[]
    for k,b in enumerate(params['models']):
        assert b['spec']==[['HF',1.25,.8,'t'],['HF',1.,.8,'empirical']][k]
        np.testing.assert_allclose(b['profile'],profile,rtol=0,atol=1e-12)
        a=profile[cells]*b['spec'][1]
        z=x-a
        u=np.column_stack([np.ones(len(slots)),
                 *[np.array([z[s-j:s,0].mean() for s in slots]) for j in (1,6,42)],
                 z[slots-1,1],z[slots-1,2],lag.neg/lag.rv-.5,lag.r/np.sqrt(lag.rv),
                 np.maximum(0,1-lag.bpv/lag.rv)])
        for days in (1,7):
            assert np.all(history.index[slots-6*days]+pd.Timedelta(days=days)==t)
        q=student.ppf(.95,df=b['student']['df'])*b['student']['scale'] if k==0 else b['empirical'][1]
        out.append(q*np.exp(.2*center+.8*(u@np.array(b['beta']))+a[slots,0]))
    delta=np.abs(np.column_stack(out).ravel()-frame.var_raw_bp.values)
    assert delta.max()<1e-8 and len(delta)==8508
    grid=pd.read_csv(HOME/'grid.csv')
    folds=pd.read_csv(HOME/'folds.csv')
    diffs=[]
    for j,row in grid.iterrows():
        f=folds[(folds.candidate==row.candidate)&(folds.level==row.level)]
        assert len(f)==6 and f.n.sum()==2154
        diffs.append(abs(np.average(f.loss_bp,weights=f.n)-row.mean_loss_bp))
    assert max(diffs)<1.e-10
    for k,c in enumerate([.95,.99]):
        g=grid[grid.level==c]
        assert int(g.loc[g.mean_loss_bp.idxmin(),'candidate'])==params['selected'][k]
    result=dict(forecasts_reconstructed=int(len(delta)),max_abs_difference_bp=float(delta.max()),
                cv_cells_checked=len(diffs),cv_max_abs_difference_bp=float(max(diffs)),
                lags_checked_utc=True, selection_replicated=True)
    return result


if __name__=='__main__':print(json.dumps(verify(),indent=2))
