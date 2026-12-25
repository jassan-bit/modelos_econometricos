"""Reconstruct E21 and evaluate the four primary retrospective contrasts."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from engine import ROOT, C, loss, load_json
def input_data(prices=False):
    if prices:
        from e19.run import input_data as original
        return original(True)
    return pd.concat([pd.read_parquet(ROOT/'e19/development.parquet')] +
                     [pd.read_parquet(p) for p in sorted((ROOT/'e19/inputs').glob('bars_*.parquet'))])
from e18.independent import WINDOWS, _calendar
from e21.model import predict, synthetic
import infer

def run(out, prices=False):
    assert synthetic()
    params=load_json(ROOT/'e20/freeze.json')
    d=input_data(prices)
    trace=predict(d,params)
    controls=pd.read_parquet(ROOT/'e20/results/controls.parquet')
    refs={m:pd.read_parquet(ROOT/f'{m.lower()}/results/forecasts.parquet') for m in ('E19','E20')}
    frames=[]; pairs=[]; audits=[]
    for part in WINDOWS:
        t=_calendar(part)
        n=len(t)
        assert n==dict(historical=3564,extension=546,december=144)[part]
        y=-d.loc[t,'r'].to_numpy()
        a=trace.loc[t]
        raw=a[['raw95','raw99']].to_numpy()
        q=a[['var95','var99']].to_numpy()
        ctrl=controls.loc[controls.split==part]
        assert pd.DatetimeIndex(ctrl.origin).equals(t.repeat(2))
        assert np.array_equal(ctrl.level.to_numpy(),np.tile(C,n))
        expected=np.column_stack([ctrl.static_raw_bp.to_numpy()[::2],ctrl.hits_only_raw_bp.to_numpy()[1::2]])
        err=float(np.max(np.abs(raw-expected)))
        assert err<1e-8
        for i in (0,n//2,n-1):
            cut=t[i]; z=d.loc[:cut].copy(); z.iloc[-1,:]=1e8
            prev=predict(z,params)
            change=float(np.max(np.abs(prev[['raw95','raw99']].to_numpy()-trace.loc[prev.index,['raw95','raw99']].to_numpy())))
            assert change<1e-8
            audits.append(dict(sample=part,origin=str(cut),control_error_bp=err,prefix_error_bp=change))
        s=loss(y,q)
        frames.append(pd.DataFrame(dict(origin=t.repeat(2),level=np.tile(C,n),split=part,model='E21',loss_bp=y.repeat(2),var_raw_bp=raw.ravel(),var_bp=q.ravel(),pinball_bp=s.ravel(),hit=(y[:,None]>q).ravel(),crossing=(raw[:,0]>raw[:,1]).repeat(2))))
        family=[]
        for m,ref in refs.items():
            f=ref.loc[ref.split==part]
            assert pd.DatetimeIndex(f.origin).equals(t.repeat(2))
            assert np.array_equal(f.level.to_numpy(),np.tile(C,n))
            np.testing.assert_array_equal(f.loss_bp.to_numpy(),y.repeat(2))
            rs=loss(y,f.var_bp.to_numpy().reshape(n,2))
            for k,c in enumerate(C):
                diff=rs[:,k]-s[:,k]
                dm,p2,p,status=infer._dm(infer._grid(t),diff)
                family.append(dict(sample=part,level=c,rival=m,n=n,pinball=s[:,k].mean(),rival_pinball=rs[:,k].mean(),gain_bp=diff.mean(),gain_pct=100*diff.mean()/rs[:,k].mean(),dm=dm,p_one=p if status=='ok' else 1.,status=status))
        f=pd.DataFrame(family)
        f['holm4']=infer._holm(f.p_one)
        f['favorable']=(f.holm4<=.05)&(f.gain_bp>0)&(f.status=='ok')
        pairs.append(f)
    out.mkdir(parents=True,exist_ok=True)
    pd.concat(frames,ignore_index=True).to_parquet(out/'forecasts.parquet',index=False)
    pd.concat(pairs,ignore_index=True).to_csv(out/'pairs.csv',index=False)
    pd.DataFrame(audits).to_csv(out/'audit.csv',index=False)
    print(pd.concat(pairs,ignore_index=True).to_string(index=False))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=ROOT/'e21/results')
    p.add_argument('--from-prices',action='store_true')
    a=p.parse_args()
    run(a.out,a.from_prices)
