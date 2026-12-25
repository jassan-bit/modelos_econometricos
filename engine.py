"""One-step predictive engine for expanding validation and a single frozen test."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[key]='1'
import json, time, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import vol, tails
from prepare import ROOT, LOCAL, CFG, TEST, VAL, END
C=np.array(CFG['levels'])
COMP=CFG['components']
MODELS=[f'E{i}' for i in range(15)]+['E14C']
LABELS=['GARCH-t','HS','AEWMA-t','GJR-GARCH-t','EGARCH-t','FIAPARCH-t','MS-GARCH-t','GAS-t','CAViaR-SAV','CAViaR-AS','GARCH-EVT','Dynamic POT','CAViaR-EVT','Realized GARCH','HAR-QREG','Combinación E15']
def read_panel(filename):
    d=pd.read_csv(LOCAL/filename,parse_dates=['origin'],index_col='origin',float_precision='round_trip')
    assert d.index.is_unique and d.index.is_monotonic_increasing
    return d
def save_json(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(obj,indent=1,allow_nan=False,ensure_ascii=False,default=lambda v:v.item())+'\n')
def load_json(p): return json.loads(p.read_text())
def loss(y,q):
    z=y.reshape((-1,)+(1,)*(q.ndim-1))-q
    return z*(C-(z<0))
def fit_block(d,n,phase):
    r=d.r.to_numpy().copy()
    rv=d.rv.to_numpy().copy()
    assert d.index[n-1]+pd.Timedelta(hours=4)<=d.index[n]
    sigma=None
    predictions={}
    logs={}
    for model in MODELS:
        start=time.perf_counter()
        try:
            if model in vol.MODELS:
                pred,info,aux=vol.fit_predict(model,r,rv,n)
            else:
                pred,info,aux=tails.fit_predict(model,r,rv,n,sigma)
            assert pred.shape==(len(d)-n,2) and np.isfinite(pred).all() and info['converged']
        except Exception as err:
            save_json(ROOT/'audit'/('failure_'+phase+'_'+model+'.json'),{'model':model,'error':str(err)})
            raise
        info['wall_s']=time.perf_counter()-start
        if model=='E0':sigma=aux['sigma']
        logs[model]=info
        predictions[model]=pred
        for th,arr in aux.get('sensitivity',{}).items():
            predictions[model+'_'+th]=arr
        print(phase,model,n,round(info['wall_s'],2),flush=True)
    return predictions,logs
def cutoff(k):
    dates=pd.to_datetime(CFG['validation_blocks'],utc=True)
    d=read_panel('development.csv')
    assert d.index[-1]<TEST
    if k<6:
        limit,stop=dates[k:k+2]
        d=d.loc[d.index<stop]
        phase=f'V{k+1}'
    else:
        # Only for confirming the fit, no real observation after validation.
        limit=TEST
        phase='freeze'
        d.loc[TEST]=[0.,1.,False]
    end=pd.Timestamp(CFG['training_stop_exclusive'][k],tz='UTC')
    n=int((d.index<end).sum())
    assert n==6*CFG['training_days'][k] and d.index[n]==end
    pred,logs=fit_block(d,n,phase)
    if k<6:
        good=(d.scorable.to_numpy() & (d.index>=limit))[n:]
        np.savez(LOCAL/f'{phase}.npz',origin=d.index[n:][good].asi8,
                 **{name:a[good] for name,a in pred.items()})
    else:
        save_json(ROOT/'frozen'/'parameters.json',{m:logs[m]['params'] for m in MODELS})
        # Remove artificial one-step post-fit diagnostics from the freeze log.
        for info in logs.values():
            for row in info.get('thresholds',{}).values():
                for key in list(row):
                    if 'post' in key:del row[key]
    save_json(ROOT/'fits'/f'{phase}.json',logs)
    if k==0:
        # A real validation prefix, with the last label and its RV perturbed.
        plen=int((d.index<limit).sum())-n+101
        prefix=d.iloc[:n+plen].copy()
        prefix.iloc[-1,0:2]=[-8888.,1.e7]
        p,_=fit_block(prefix,n,'prefix')
        diffs={m:float(np.max(np.abs(p[m]-pred[m][:plen]))) for m in p}
        save_json(ROOT/'audit'/'prefix.json',diffs)
        assert max(diffs.values())<1e-7
def development():
    import multiprocessing as mp
    assert (ROOT/'audit'/'quality.json').exists()
    with mp.get_context('spawn').Pool(int(os.environ.get('P5_PROCESSES',4))) as pool:
        pool.map(cutoff,range(6))
    cutoff(6)
if __name__=='__main__':development()
