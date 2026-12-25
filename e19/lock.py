"""Six expanding windows, the E19 choice and its checksum. No test inputs."""
from engine import load_json, save_json, ROOT, C, CFG, loss
from e19.model import GRID, synthetic, fit, quantiles, scale, predict
from download import sha
import numpy as np
import pandas as pd

HOME=ROOT/'e19'
DEV=HOME/'development.parquet'
END=pd.Timestamp('2024-12-25',tz='UTC')


def derive(d):
    assert d.index[0]==pd.Timestamp('2023-01-29',tz='UTC') and d.index[-1]==END-pd.Timedelta('4h')
    assert len(d)==3960 and d.index.is_monotonic_increasing and d.index.is_unique
    dates=pd.to_datetime(CFG['validation_blocks'],utc=True)
    valid=d.loc[dates[0]:]
    dates_oos=pd.date_range(dates[0], END, freq='4h', inclusive='left')
    assert len(valid)==2154 and valid.index.equals(dates_oos)
    losses=-valid.r.to_numpy()
    folds=[]
    outputs=np.full((len(valid),len(GRID),2),np.nan)
    diagnostics=[]
    for i,(a,b) in enumerate(zip(dates[:-1],dates[1:])):
        n=CFG['training_days'][i]*6
        train=d.iloc[:n]
        assert train.index[-1]+pd.Timedelta('4h')==pd.Timestamp(CFG['training_stop_exclusive'][i],tz='UTC')<=a
        mask=(valid.index>=a)&(valid.index<b)
        t=valid.index[mask]
        assert len(t)==CFG['validation_days'][i]*6
        cache={}
        for j,spec in enumerate(GRID):
            key=spec[:3]
            if key not in cache:
                m=fit(train,spec)
                diagnostics.append(dict(block=i+1,mode=spec[0],strength=spec[1],elasticity=spec[2],
                    n=m['observations'],condition=m['condition'],df=m['student']['df'],
                    scale=m['student']['scale'],nll=m['student']['nll'],
                    valid_starts=sum(r['ok'] for r in m['student']['starts']),
                    iterations=sum(r['iterations'] for r in m['student']['starts'])))
                cache[key]=(m,scale(d.loc[:t[-1]],t,m))
            m,vol=cache[key]
            q=vol[:,None]*quantiles(m,spec[3])
            outputs[mask,j]=q
            for k,c in enumerate(C):
                folds.append(dict(fold=i+1,train_until=m['end'],start=str(a),stop_exclusive=str(b),
                                  n=len(t),candidate=j,level=c,loss_bp=loss(losses[mask],q)[:,k].mean(),
                                  exceptions=(losses[mask]>q[:,k]).sum()))
    assert np.isfinite(outputs).all()
    scores=loss(losses,outputs).mean(axis=0)
    best=scores.argmin(axis=0)
    grid=[]
    for j,spec in enumerate(GRID):
        for k,c in enumerate(C):
            grid.append(dict(candidate=j,mode=spec[0],strength=spec[1],elasticity=spec[2],
                innovation=spec[3],level=c,mean_loss_bp=scores[j,k],
                exceptions=(losses>outputs[:,j,k]).sum(),selected=j==best[k]))
    models=[fit(d,GRID[j]) for j in best]
    controls={}
    for label in ['no_season','HAR_only','no_damping']:
        controls[label]=[]
        for j in best:
            s=list(GRID[j])
            if label=='no_season':s[1]=0.
            if label=='HAR_only':s[0]='HAR'
            if label=='no_damping':s[2]=1.
            controls[label].append(fit(d,s))
    q=np.column_stack([outputs[:,j,k] for k,j in enumerate(best)])
    selected=pd.DataFrame(dict(origin=valid.index.repeat(2),level=np.tile(C,len(valid)),
        loss_bp=losses.repeat(2),var_raw_bp=q.ravel(),var_bp=np.sort(q,axis=1).ravel(),
        pinball_bp=loss(losses,np.sort(q,axis=1)).ravel()))
    obj=dict(previous='366884419a630a20c49afc625d9ee60ca51eab28',
             instruments=['BTCUSDT spot'],seed=42,selected=best.tolist(),models=models,controls=controls,
             validation_n=len(valid),validation_crossings=int((q[:,0]>q[:,1]).sum()),
             inputs={str(p.relative_to(ROOT)):sha(p) for p in [DEV,ROOT/'config/design.json',
                     HOME/'plan.md', HOME/'model.py',HOME/'data.py',HOME/'lock.py']})
    tables=dict(grid=pd.DataFrame(grid),folds=pd.DataFrame(folds),diagnostics=pd.DataFrame(diagnostics))
    return obj,tables,selected


def verify():
    assert synthetic()
    locked=load_json(HOME/'freeze.json')
    for p,h in locked['inputs'].items():
        if sha(ROOT/p)!=h:raise ValueError('Input changed: '+p)
    obj,tables,oos=derive(pd.read_parquet(DEV))
    def match(x,y):
        if isinstance(x,dict):
            assert set(x)==set(y)
            for k in x:match(x[k],y[k])
        elif isinstance(x,list):
            assert len(x)==len(y)
            for a,b in zip(x,y): match(a,b)
        elif isinstance(x,(float,np.floating)):
            np.testing.assert_allclose(x,y,rtol=1.e-7,atol=1.e-8)
        else:assert x==y,(x,y)
    match(obj,locked)
    pd.testing.assert_frame_equal(oos,pd.read_parquet(HOME/'validation.parquet'),rtol=1e-7,atol=1e-8)
    for name,tab in tables.items():
        pd.testing.assert_frame_equal(tab,pd.read_csv(HOME/(name+'.csv')),rtol=1e-7,atol=1e-8)
    return locked


if __name__=='__main__':
    if (HOME/'freeze.json').exists():
        print('Verified',verify()['selected'])
    else:
        assert synthetic()
        from e19.data import build
        d=build(True).loc[:END-pd.Timedelta('4h')].copy()
        d.to_parquet(DEV,compression='zstd',compression_level=9)
        obj,tables,oos=derive(pd.read_parquet(DEV))
        for name,tab in tables.items():tab.to_csv(HOME/(name+'.csv'),index=False)
        oos.to_parquet(HOME/'validation.parquet',index=False,compression='zstd',compression_level=9)
        save_json(HOME/'freeze.json',obj)
        print(tables['grid'].query('selected').to_string(index=False))
