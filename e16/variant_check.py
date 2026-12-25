"""Descriptive secondary comparison of the two frozen variants. No new forecasts."""
from engine import C
from e16.lock import HOME
import numpy as np
import pandas as pd
import infer
def compare(out):
    rows=[]
    for part in ('historical','extension'):
        primary=pd.read_parquet(out/f'{part}_E16.parquet')
        equal=pd.read_parquet(out/f'{part}_equal_E16.parquet')
        index=['origin','target','level','loss_bp']
        assert primary[index].equals(equal[index])
        for c in C:
            mask=primary.level==c
            g=infer._grid(primary.origin[mask])
            scores=np.column_stack([frame.pinball_bp[mask] for frame in (primary,equal)])
            d=scores[:,0]-scores[:,1]
            dm,p,_,status=infer._dm(g,d)
            boot=infer._bootstrap(g,scores,42)
            lo,hi=np.quantile(boot[:,0]-boot[:,1],[.025,.975])
            rows.append(dict(sample=part,level=c,n=len(d),E16_bp=scores[:,0].mean(),EQ_bp=scores[:,1].mean(),
                     advantage_EQ_bp=d.mean(),advantage_EQ_pct=100*d.mean()/scores[:,0].mean(),
                     ci_low_bp=lo,ci_high_bp=hi,dm=dm,p_two=p,status=status))
    tab=pd.DataFrame(rows)
    tab['p_holm_4']=infer._holm(tab.p_two)
    return tab
if __name__=='__main__':
    print(compare(HOME/'results').to_csv(index=False),end='')
