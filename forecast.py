"""Rebuild training estimates from their historical inputs. Enforce the frozen fit."""
from engine import ROOT,CFG,COMP,MODELS,TEST,C,fit_block,loss,read_panel,load_json,save_json
from freeze import F,validation,matrices,blend
from pathlib import Path
import numpy as np
import pandas as pd
P=ROOT/'forecasts'
def export(part,frame,preds,vol6):
    b=load_json(F/'blend.json')
    raw,q=matrices(preds)
    names=[f'E{i}' for i in range(15)]
    if part=='test':
        raw=np.concatenate([raw,blend(q,b['weights']['full'])[:,None,:]],axis=1)
        names.append('E15')
    n=len(frame)
    y=-frame.r.to_numpy()
    v=np.sort(raw,axis=2)
    crossed=raw[:,:,0]>raw[:,:,1]
    scores=loss(y,v)
    main=pd.DataFrame(dict(origin=frame.index.repeat(2*len(names)),target=(frame.index+pd.Timedelta(hours=4)).repeat(2*len(names)),
           model=np.tile(np.repeat(names,2),n),level=np.tile(C,n*len(names)),
           loss_bp=np.repeat(y,2*len(names)),var_raw_bp=raw.ravel(),var_bp=v.ravel(),
           pinball_bp=scores.ravel(),hit=(y[:,None,None]>v).ravel(),crossing=np.repeat(crossed.ravel(),2),
           split=part,status='ok'))
    # Wide auxiliary file with thresholds, intraday control, and ex ante volatility.
    aux=pd.DataFrame({'origin':frame.index,'prior_vol6':vol6.loc[frame.index].to_numpy()})
    for key in sorted(set(preds)-set(names)):
        for i,c in enumerate(['95','99']):
            aux[key+'_'+c]=preds[key][:,i]
    for base in (P/part,P/'aux'):base.mkdir(parents=True,exist_ok=True)
    for idx,start in enumerate(range(0,n,365)):
        main.iloc[start*len(names)*2:(start+365)*len(names)*2].to_parquet(
            P/part/f'bars_{idx:02}.parquet',compression='zstd',compression_level=9,index=False)
    aux.to_parquet(P/'aux'/f'{part}.parquet',index=False,compression='zstd')
    print(part,'observations',n,'rows',len(main),flush=True)
def main():
    dev=read_panel('development.csv')
    val,vp=validation()
    locked=load_json(F/'parameters.json')
    assert set(locked)==set(MODELS) and (F/'blend.json').exists()
    assert dev.index[-1]<TEST
    export('validation',val,vp,np.sqrt(dev.rv.rolling(6).mean()).shift())
    hold=read_panel('holdout.csv')
    assert hold.index[0]==TEST
    d=pd.concat([dev,hold])
    end=pd.Timestamp(CFG['training_stop_exclusive'][-1],tz='UTC')
    n=int((d.index<end).sum())
    assert n==3960 and d.index[n]==end
    # All optimizers use the exact same pre-2025 prefix used by the freeze step.
    pred,info=fit_block(d,n,'replay')
    for m in MODELS:
        if info[m]['params']!=locked[m]:
            raise RuntimeError('Frozen parameter mismatch '+m)
    save_json(ROOT/'fits/replay.json',info)
    keep=(d.scorable.to_numpy()&(d.index>=TEST))[n:]
    future=d.iloc[n:][keep]
    assert np.array_equal(future.index.year.value_counts().sort_index().values,[2148,1416])
    export('test',future,{m:q[keep] for m,q in pred.items()},np.sqrt(d.rv.rolling(6).mean()).shift())
    save_json(ROOT/'audit/replay.json',dict(n_fit=n,all_parameters_equal=True,scored_test=len(future),
        scored_validation=len(val),n_procedures=len(MODELS),test_first=str(future.index[0]),test_last=str(future.index[-1])))
if __name__=='__main__':main()
