"""P3 diagnostic only; run from repository root. No fitting of forecasting models."""
import numpy as np
import pandas as pd
from pathlib import Path
import hashlib, json
P=Path(__file__).resolve().parent
R=P.parent
files=['e22_validation/pilot_differences.parquet','e22_2/forecasts_sensitivity.parquet','e22_2/forecasts_primary.parquet']+[f'e{i}/results/forecasts.parquet' for i in (19,20,21)]
def pin(y,q,c):
    u=y-q
    return u*(c-(u<0))
def main():
    hashes={p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in files}
    f=pd.read_parquet(R/files[0]); s=pd.read_parquet(R/files[1])
    t=pd.DatetimeIndex(f.origin); y=f.loss_bp.to_numpy()
    assert len(f)==4254 and t.is_unique and t.is_monotonic_increasing
    assert t.equals(pd.DatetimeIndex(s.origin)) and np.array_equal(y,s.loss_bp)
    a=pd.read_parquet(R/files[2])
    assert t.equals(pd.DatetimeIndex(a.origin)) and np.array_equal(y,a.loss_bp)
    for i,p in zip((19,20,21),files[3:]):
        g=pd.read_parquet(R/p)
        assert pd.DatetimeIndex(g.origin).equals(t.repeat(2))
        assert np.array_equal(g.loss_bp,y.repeat(2))
        assert np.array_equal(g.level,np.tile([.95,.99],len(y)))
        for j,c in enumerate((.95,.99)):
            q=g.var_bp.to_numpy()[j::2]
            d=pin(y,q,c)-pin(y,s[f'A10_q{int(c*100)}'].to_numpy(),c)
            np.testing.assert_allclose(d,f[f'E{i}_{int(c*100)}'],atol=1e-10,rtol=1e-10)
    d=f.E21_99.to_numpy(); n=len(d); delta=d.mean(); x=d-delta
    # Calendar-aware Bartlett HAC; missing origins are not treated as adjacent.
    slots=(t.asi8-t.asi8[0])//(4*3600*10**9)
    assert np.all((t.asi8-t.asi8[0])%(4*3600*10**9)==0)
    v=np.zeros(int(slots[-1])+1); v[slots]=x
    rows=[]
    for lag in (17,41,83,167):
        omega=np.dot(v,v)/n
        for k in range(1,lag+1):
            omega+=2*(1-k/(lag+1))*np.dot(v[k:],v[:-k])/n
        assert omega>0
        for N in (1092,2184,4368,6552,10920):
            target=N*(delta/(1.6448536269514722+.8416212335729143))**2
            rows.append(dict(lag=lag,n=n,mean=delta,marginal_variance=np.var(d),long_run_variance=omega,se=np.sqrt(omega/n),future_n=N,target_variance=target,required_reduction_pct=100*max(0,1-target/omega)))
    pd.DataFrame(rows).to_csv(P/'P3_VARIANCE_DIAGNOSTICS.csv',index=False)
    (P/'P3_DATA_INTEGRITY.json').write_text(json.dumps(dict(n=n,computed_sha256=hashes,alignment=True,archive_differentials_match=True,hash_manifest_comparison='not performed by this script',status='historical diagnostic only'),indent=2))
    print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
