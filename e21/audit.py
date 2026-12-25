"""Audit archived 4h inputs, frozen E19/E20 parameters, and independent E21 replay."""
import hashlib, json, platform
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from e19.model import scale, design
from e20.model import estimate
from e21.model import predict, delta, synthetic
from e21.run import input_data, ROOT
import infer
OUT=ROOT/'e21/results'

def main():
    d=input_data(); dev=pd.read_parquet(ROOT/'e19/development.parquet')
    f19=json.loads((ROOT/'e19/freeze.json').read_text())
    f20=json.loads((ROOT/'e20/freeze.json').read_text())
    assert f19['models']==f20['scale_models']
    assert len(dev)==3960 and len(d)==8340 and d.index.is_unique and d.index.is_monotonic_increasing
    assert np.isfinite(d).all().all() and (d.rv>0).all()
    assert d.index.equals(d.index.floor('4h'))
    frozen=pd.Timestamp(f20['end'])
    post=d.loc[frozen:]
    assert post.index.equals(pd.date_range(frozen,post.index[-1],freq='4h'))
    hashes={}
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split(maxsplit=1)
        path=ROOT/name
        if path.is_file():
            actual=hashlib.sha256(path.read_bytes()).hexdigest()
            assert actual==sha,(name,actual,sha)
            hashes[name]=actual
    # Use the source/input hashes pinned by E20, including its own code.
    for name,digest in f20['inputs'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    checks=[]
    for k,(m,a) in enumerate(zip(f20['scale_models'],f20['tails'])):
        X,_=design(dev,m['spec'],m['profile'])
        eligible=X.notna().all(axis=1)
        assert eligible.sum()==3876
        t=dev.index[eligible]
        z=-dev.loc[t,'r'].to_numpy()/scale(dev,t,m)
        u=np.quantile(z,a['threshold'],method='linear')
        y=z[z>u]-u
        assert len(y)==a['excess']
        np.testing.assert_allclose([u,len(y)/len(z),delta(a)],[a['u'],a['p'],a['delta']],rtol=0,atol=1.e-12)
        refit=estimate(dev,m,k,a['threshold'])
        np.testing.assert_allclose([refit['xi'],refit['beta']],[a['xi'],a['beta']],rtol=1.e-6,atol=1e-8)
        checks.append(dict(level=a['level'],training_rows=len(dev),residuals=len(z),excesses=len(y),u=float(u),gpd_shape_refit=refit['xi'],gpd_scale_refit=refit['beta'],min_support=float((1+a['xi']*y/a['beta']).min())))
    assert synthetic()
    result=predict(d,f20)
    prior=pd.read_parquet(OUT/'forecasts.parquet')
    assert len(prior)==8508
    expected=result.loc[pd.DatetimeIndex(prior.origin.iloc[::2]),['var95','var99']].to_numpy().ravel()
    np.testing.assert_allclose(expected,prior.var_bp,rtol=0,atol=1.e-10)
    result.to_parquet(OUT/'states.parquet')
    info=dict(reference_commit='54e594b8853f35bacf3b9b811ffe30dc50a90942',input_commit='cc61834e9ae4f56a59f213c8cb4738940c689b1e',python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__,sha256_verified=hashes,rows=len(d),development=len(dev),post_freeze=len(post),checks=checks,synthetic=True,source='Archived 4h features from original repository; raw exchange ZIP replay unavailable in current network',limitations=['E17 full panel blobs unavailable; benchmark ranks use archived means; full MCS not recomputed','December E16-EQ 95% individual forecasts unavailable','No new or prospective observations accessed'])
    (OUT/'verification.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Audit passed:',len(hashes),'hashes,',len(prior),'quantiles')
if __name__=='__main__':main()
