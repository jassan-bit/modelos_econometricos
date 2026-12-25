"""Recreate the common E0–E17 panel including the December daily archive."""
from engine import ROOT,C,CFG,TEST,loss,save_json,load_json
from e17.lock import HOME,IDS,REGIMES,mix,verify
from e17.independent import MODELS
from e17.daily import panel as daily
from e16.extend_data import panel as autumn
from e16.replay import original_frames,reestimate
from e16.lock import mix as opt16
from e16.run import sample as previous,SAVED as E16DIR
from evaluate import archive
import numpy as np
import pandas as pd
from pathlib import Path

PARTS=('historical','extension','december')
SIZES=(3564,546,144)
def vol(d):
    return np.sqrt(d.rv.rolling(6).mean()).shift()

def extend(base,signal,b):
    ordered=np.sort(base,axis=-1)
    opt=opt16(ordered,load_json(ROOT/'e16/freeze.json')['weights'])
    eq=ordered[:,IDS,:].mean(axis=1)
    state=np.digitize(signal,b['cuts'])
    adaptive=mix(ordered,state,b['weights'])
    return np.concatenate([base,opt[:,None,:],eq[:,None,:],adaptive[:,None,:]],axis=1),state

def export(out,part,t,y,raw,signal,state,b):
    n=len(t);m=len(MODELS)
    assert raw.shape==(n,m,2) and np.isfinite(raw).all()
    v=np.sort(raw,axis=2)
    frame=pd.DataFrame(dict(origin=t.repeat(2*m),target=(t+pd.Timedelta(hours=4)).repeat(2*m),
        model=np.tile(np.repeat(MODELS,2),n),level=np.tile(C,n*m),loss_bp=y.repeat(2*m),
        var_raw_bp=raw.ravel(),var_bp=v.ravel(),pinball_bp=loss(y,v).ravel(),
        hit=(y[:,None,None]>v).ravel(),crossing=(raw[:,:,0]>raw[:,:,1]).ravel().repeat(2),
        split=part,status='ok',prior_vol6=np.repeat(signal,2*m),
        regime=np.asarray(REGIMES)[state].repeat(2*m)))
    # Parquet datasets with deterministic chronological pieces.
    path=out/f'{part}_panel.parquet'
    path.mkdir(exist_ok=True)
    for start in range(0,n,300):
        frame.iloc[start*2*m:(start+300)*2*m].to_parquet(path/f'part_{start//300:02}.parquet',
                        index=False,compression='zstd',compression_level=9)
    w=np.array(b['weights'])[state]
    decisions=frame[frame.model=='E17'].copy()
    for i,j in enumerate(IDS):decisions[f'w_E{j}']=w[:,:,i].ravel()
    return decisions

def build(out,b):
    out.mkdir(exist_ok=True,parents=True)
    old=original_frames()
    extra=autumn(out)
    for root in [E16DIR,HOME/'results']:
        path=root/'extension_sources.csv'
        if path.is_file():
            cols=['month','interval','sha256']
            pd.testing.assert_frame_equal(pd.read_csv(path)[cols],pd.read_csv(out/'extension_sources.csv')[cols])
    dec=daily(out,b['last_december_day'])
    d=pd.concat([old,extra,dec])
    assert d.index.is_monotonic_increasing and d.index.is_unique
    n=int((d.index<pd.Timestamp('2024-12-25',tz='UTC')).sum())
    assert n==3960
    signal=vol(d)
    q0=signal.loc[:'2023-12-04'].quantile([.5,.9]).values
    np.testing.assert_allclose(q0,b['cuts'],atol=1e-10,rtol=0)
    for s in ['validation','test']:
        _,t,_,_,_,aux=archive(s)
        np.testing.assert_allclose(signal.loc[t],aux.prior_vol6,rtol=0,atol=1e-9)
    block=d.iloc[n:]
    indicator=signal.loc[block.index].to_numpy()
    # Equivalent direct calculation over strictly previous RV, including unscored margins.
    windows=np.lib.stride_tricks.sliding_window_view(d.rv.to_numpy(),6)[n-6:-1]
    direct=np.sqrt(windows.mean(1))
    np.testing.assert_allclose(indicator,direct,atol=1e-9,rtol=0)
    assert np.array_equal(np.digitize(indicator,b['cuts']),np.digitize(direct,b['cuts']))
    base=reestimate(d,n,'E17_replay')
    raw,reg=extend(base,indicator,b)
    results=dict(training_bars=n,all_fit_parameters_identical=True,cutpoints_recreated=True,
                 max_signal_delta_bp=float(abs(indicator-direct).max()),samples={})
    keep=block.scorable.to_numpy()
    sets=[keep&(block.index>=TEST)&(block.index<extra.index[0]),
          keep&block.index.isin(extra.index),keep&block.index.isin(dec.index)]
    decisions=[]
    for name,size,mask in zip(PARTS,SIZES,sets):
        t=block.index[mask]
        assert len(t)==size
        y=-block.r.values[mask]
        r=raw[mask]
        if name!='december':
            tt,yy,r0,_=previous(name,E16DIR)
            assert t.equals(tt) and np.array_equal(y,yy)
            error=abs(r[:,:16]-r0).max()
            for j,extra_name in enumerate(['','_equal']):
                f=pd.read_parquet(E16DIR/(name+extra_name+'_E16.parquet'))
                assert pd.DatetimeIndex(f.origin).equals(t.repeat(2))
                error=max(error,abs(f.var_raw_bp.values-r[:,16+j].ravel()).max())
            assert error<1e-8
        else:error=None
        results['samples'][name]=dict(n=len(t),first_origin=str(t[0]),last_origin=str(t[-1]),
                          previous_forecasts_max_error_bp=error)
        decisions.append(export(out,name,t,y,r,indicator[mask],reg[mask],b))
    # Replace the contemporaneous label and RV at a cut inside December and remove its future.
    cut=dec.index[83]
    prefix=d.loc[:cut].copy()
    prefix.iloc[-1,:2]=[7777.,5e7]
    sharp=vol(prefix).iloc[n:].values
    replay,state=extend(reestimate(prefix,n,'E17_prefix'),sharp,b)
    err=abs(replay-raw[:len(replay)]).max()
    assert err<1e-8 and np.array_equal(state,reg[:len(state)])
    results['perturbation']=dict(origin=str(cut),all_regimes_identical=True,all_model_max_error_bp=err)
    save_json(out/'replay.json',results)
    pd.concat(decisions,ignore_index=True).to_parquet(out/'decisions.parquet',index=False,compression='zstd',compression_level=9)
    print(results)

if __name__=='__main__':build(ROOT/'.local/e17',verify())
