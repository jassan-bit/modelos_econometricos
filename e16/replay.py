"""Reproduce the original forecasts first, then continue causal states through November."""
from engine import ROOT,CFG,MODELS,TEST,C,fit_block,load_json,save_json,loss
from freeze import F,matrices,blend
from evaluate import archive
from download import CACHE
from e16.lock import HOME, verify_lock
from e16.extend_data import panel, EVAL
import os, sys, shutil, subprocess, tempfile
import numpy as np
import pandas as pd
from pathlib import Path

def original_frames():
    # Run preparation in a separate folder, keeping the main study unchanged.
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        for f in ['config/design.json','download.py','prepare.py','audit/sources_5m.csv','audit/sources_4h.csv']:
            (tmp/f).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/f,tmp/f)
        for script in ['download.py','prepare.py']:
            subprocess.run([sys.executable,script],cwd=tmp,check=True,
                           env={**os.environ,'P5_CACHE':str(CACHE.resolve())})
        for f in ['quality.json','T02_partitions.csv']:
            assert (ROOT/'audit'/f).read_bytes()==(tmp/'audit'/f).read_bytes()
        return pd.concat([pd.read_csv(tmp/'.local'/name,parse_dates=['origin'],index_col='origin',
                               float_precision='round_trip') for name in ['development.csv','holdout.csv']])

def export(file,part,t,y,raw,models):
    assert raw.shape==(len(t),len(models),2) and np.isfinite(raw).all()
    m=len(models)
    q=np.sort(raw,axis=2)
    df=pd.DataFrame(dict(origin=t.repeat(2*m),target=(t+pd.Timedelta(hours=4)).repeat(2*m),
        model=np.tile(np.repeat(models,2),len(t)),level=np.tile(C,m*len(t)),loss_bp=y.repeat(2*m),
        var_raw_bp=raw.ravel(),var_bp=q.ravel(),pinball_bp=loss(y,q).ravel(),
        hit=(y[:,None,None]>q).ravel(),crossing=(raw[:,:,0]>raw[:,:,1]).ravel().repeat(2),
        split=part,status='ok'))
    df.to_parquet(file,index=False,compression='zstd',compression_level=9)

def reestimate(d,n,phase):
    pred,info=fit_block(d,n,phase)
    assert {m:info[m]['params'] for m in MODELS}==load_json(F/'parameters.json')
    raw,ordered=matrices(pred)
    e15=blend(ordered,load_json(F/'blend.json')['weights']['full'])
    return np.concatenate((raw,e15[:,None,:]),axis=1)

def build(out):
    out.mkdir(exist_ok=True,parents=True)
    old=original_frames()
    assert len(old)==7608 and old.index[-1]==pd.Timestamp('2026-08-24 20:00',tz='UTC')
    extra=panel(out)
    manifest=HOME/'results/extension_sources.csv'
    if manifest.is_file():
        cols=['interval','month','sha256']
        pd.testing.assert_frame_equal(pd.read_csv(manifest)[cols],pd.read_csv(out/'extension_sources.csv')[cols])
    d=pd.concat([old,extra])
    assert d.index.is_monotonic_increasing and d.index.is_unique
    n=(d.index<pd.Timestamp(CFG['training_stop_exclusive'][-1],tz='UTC')).sum()
    assert n==3960
    raw=reestimate(d,n,'E16_replay')
    block=d.iloc[n:]
    hist=block.scorable&(block.index>=TEST)&(block.index<EVAL)
    add=block.scorable&(block.index>=EVAL)
    _,t,y,raw0,q0,_=archive('test')
    assert t.equals(block.index[hist]) and np.array_equal(y,-block.r[hist].values)
    error=np.abs(raw0-raw[hist]).max()
    assert error<1e-8,error
    assert add.sum()==546
    # Perturb the last label at a truncation inside the extension.
    cut=block.index[add][237]
    prefix=d.loc[:cut].copy()
    prefix.iloc[-1,:2]=[-8712.,3e7]
    check=reestimate(prefix,n,'E16_prefix')
    check_err=np.abs(raw[:len(check)]-check).max()
    assert check_err<1e-8
    export(out/'extension_base.parquet','extension',block.index[add],-block.r[add].to_numpy(),
           raw[add],[f'E{j}' for j in range(16)])
    save_json(out/'replay.json',dict(fit_bars=n,parameters_identical=True,refit_after_2024=False,
        historical_origins=len(t),historical_max_abs_error_bp=error,extension_origins=int(add.sum()),
        prefix_perturbation_origin=str(cut),prefix_max_abs_error_bp=check_err))
    print('Replay verified',error,check_err)

if __name__=='__main__':
    verify_lock()
    build(ROOT/'.local'/'e16')
