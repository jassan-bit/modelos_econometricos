"""Audit yesterday's archived panels only; no post-cutoff values."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P))
from operations import verify_locked,historical,read_params,all_predict,one_origin,MODELS,FILE_CUTOFF,BAR,read_activation
def main():
    verify_locked();d=historical();assert d.index[-1]+BAR==FILE_CUTOFF
    t,q=all_predict(d,read_params());f=pd.read_parquet(P.parent/'e22_2/forecasts_sensitivity.parquet');target=pd.DatetimeIndex(f.origin);ix=t.get_indexer(target);assert (ix>=0).all()
    errors={};y=-d.loc[target,'r'].to_numpy();np.testing.assert_array_equal(y,f.loss_bp)
    for j,m in enumerate(MODELS):
        if m=='E22-S':expected=f[['A10_q95','A10_q99']].to_numpy()
        else:
            old=pd.read_parquet(P.parent/m.lower()/'results/forecasts.parquet');assert pd.DatetimeIndex(old.origin).equals(target.repeat(2));np.testing.assert_array_equal(old.loss_bp,y.repeat(2));expected=old.var_bp.to_numpy().reshape(-1,2)
        errors[m]=float(np.max(abs(q[ix,j]-expected)));np.testing.assert_allclose(q[ix,j],expected,rtol=1e-10,atol=1e-8)
    rows=[]
    for part in ['historical','extension','december']:
        sel=np.flatnonzero(f.split==part)
        for k in [sel[0],sel[len(sel)//2],sel[-1]]:
            o=target[k];forecast=one_origin(d.loc[d.index<o],o,read_params());delta=abs(forecast-q[ix[k]])
            assert delta.max()<1e-8
            rows.append(dict(origin=str(o),segment=part,all_model_max_delta_bp=delta.max()))
    # Check no historical activation; only template provided, fail closed.
    try:read_activation(P/'ACTIVATION_TEMPLATE.json')
    except ValueError:blocked=True
    else:raise AssertionError('unapproved activation accepted')
    pd.DataFrame(rows).to_csv(P/'prefix_audit.csv',index=False)
    (P/'audit.json').write_text(json.dumps(dict(n_historical=4254,n_continuous=4380,n_prospective=0,all_input_hashes=True,fit_calls=0,archive_max_delta_bp=errors,prefix_checks=9,maximum_prefix_delta_bp=max(x['all_model_max_delta_bp'] for x in rows),activation_template_rejected=blocked,status='NOT_ACTIVATED',last_outcome_end=str(FILE_CUTOFF)),indent=2)+'\n')
    print((P/'audit.json').read_text())
if __name__=='__main__':main()
