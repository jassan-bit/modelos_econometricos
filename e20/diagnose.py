"""Post-evaluation, descriptive decomposition of losses and exception rates.

Run python -m e20.diagnose to compare with the released CSV. The eight primary
hypotheses, their scores and the locked predictor are not changed here.
"""
from engine import ROOT
from infer import _grid, _bootstrap
from e18.independent import WINDOWS, _calendar
import numpy as np
import pandas as pd

HOME=ROOT/'e20'
SOURCE=HOME/'results'


def decompose(source=SOURCE):
    data=pd.read_parquet(source/'forecasts.parquet')
    control=pd.read_parquet(source/'controls.parquet')
    base=pd.read_parquet(ROOT/'e19/results/forecasts.parquet')
    for tab in (base,control):
        for col in ('origin','level','split'):
            assert data[col].equals(tab[col])
    assert np.array_equal(base.loss_bp,data.loss_bp)
    results=[]
    for sample in WINDOWS:
        t=_calendar(sample)
        g=_grid(t)
        for c in (.95,.99):
            mask=(data.split==sample)&(data.level==c)
            assert pd.DatetimeIndex(data.origin[mask]).equals(t)
            y=data.loss_bp[mask].to_numpy()
            q={'E19':base.var_bp[mask].to_numpy(),'E20':data.var_bp[mask].to_numpy()}
            for col in ('static','hits_only','severity_only'):
                q[col]=control[col+'_bp'][mask].to_numpy()
            def pin(v):
                return np.where(y>v,c*(y-v),(1.-c)*(v-y))
            for cand,ref in [('E20','E19'),('static','E19'),('hits_only','E19'),
                             ('severity_only','E19'),('E20','static'),('E20','hits_only'),
                             ('E20','severity_only')]:
                a,b=q[cand],q[ref]
                ha,hb=y>a,y>b
                grid=np.column_stack([ha,hb,pin(a),pin(b),a,b])
                draws=_bootstrap(g,grid,42)
                result=dict(sample=sample,level=c,candidate=cand,reference=ref,n=len(t),
                     candidate_exceptions=ha.sum(),reference_exceptions=hb.sum(),
                     only_candidate=(ha&~hb).sum(),only_reference=(~ha&hb).sum(),both=(ha&hb).sum())
                assert result['only_candidate']-result['only_reference']==ha.sum()-hb.sum()
                for key,fn in [('change_rate_pp',lambda m:100*(m[...,0]-m[...,1])),
                        ('gain_pct',lambda m:100*(1.-m[...,2]/m[...,3])),
                        ('change_mean_var_bp',lambda m:m[...,4]-m[...,5])]:
                    result[key]=fn(grid.mean(0))
                    result[key+'_lo'],result[key+'_hi']=np.quantile(fn(draws),[.025,.975])
                results.append(result)
    details=pd.DataFrame(results)
    pairs=pd.read_csv(source/'pairs.csv').query("rival=='E19'")
    check=details.query("candidate=='E20' and reference=='E19'")
    for a,b in [('gain_pct','gain_pct'),('gain_pct_lo','ci_low_pct'),('gain_pct_hi','ci_high_pct')]:
        np.testing.assert_allclose(check[a],pairs[b],atol=1e-10,rtol=0)
    return details


if __name__=='__main__':
    result=decompose()
    pd.testing.assert_frame_equal(result,pd.read_csv(HOME/'change.csv'),rtol=1e-9,atol=1e-10)
    print(result.to_string(index=False))
