"""Deterministic reporting only: immutable forecast and loss-difference inputs.
No model prediction, fitting, bootstrap, simulation, selection, or data download.
Run from root: python paper5_manuscript/editorial_diagnostics_20261226.py --repo . --out editorial_diagnostics.json
"""
from pathlib import Path
import argparse, json, hashlib
import numpy as np
import pandas as pd
from scipy.stats import norm, chi2
from scipy.special import xlogy
pa=argparse.ArgumentParser()
pa.add_argument('--repo',type=Path,default=Path('.'))
pa.add_argument('--sensitivity',type=Path)
pa.add_argument('--pilot',type=Path)
pa.add_argument('--ranking',type=Path)
pa.add_argument('--out',type=Path,default=Path('editorial_diagnostics.json'))
a=pa.parse_args()
R=a.repo
S=a.sensitivity or R/'e22_2/forecasts_sensitivity.parquet'
D=a.pilot or R/'e22_validation/pilot_differences.parquet'
RK=a.ranking or R/'e22_2/ranking.csv'
f=pd.read_parquet(S)
d=pd.read_parquet(D)
origin=pd.DatetimeIndex(f.origin)
n=len(f)
assert n==4254 and origin.is_unique and origin.is_monotonic_increasing
assert origin.equals(pd.DatetimeIndex(d.origin))
y=f.loss_bp.to_numpy()
assert np.array_equal(y,d.loss_bp)
pos=((origin.asi8-origin.asi8[0])//(4*3600*10**9)).astype(int)
adj=np.diff(pos)==1
q=f[['A10_q95','A10_q99']].to_numpy()
c=np.array([.95,.99])
assert (q[:,0]<=q[:,1]).all()
def score(x):return (y[:,None]-x)*(c-(y[:,None]<x))
base=score(q)
assert np.max(abs(base-d[['A10_pinball95','A10_pinball99']]))<1e-10

def lrv(x,L=41):
    z=np.zeros(pos[-1]+1); z[pos]=x-np.mean(x)
    return (z@z+sum(2*(1-h/(L+1))*(z[h:]@z[:-h]) for h in range(1,L+1)))/n

def ll(s,k,p):
    return float(xlogy(k,p)+xlogy(s-k,1-p))

def coverage(q,lev):
    h=y>q; k=int(h.sum()); alpha=1-lev
    counts=np.bincount(h[:-1][adj].astype(int)*2+h[1:][adj].astype(int),minlength=4)
    n00,n01,n10,n11=map(int,counts)
    tot=int(counts.sum()); nprev0=n00+n01;nprev1=n10+n11
    p=(n01+n11)/tot
    p01=n01/nprev0;p11=n11/nprev1
    luc=max(0.,2*(ll(n,k,k/n)-ll(n,k,alpha)))
    lind=max(0.,2*(ll(nprev0,n01,p01)+ll(nprev1,n11,p11)-ll(tot,n01+n11,p)))
    # Marginal LR uses all scored targets, first-order diagnostic uses only real adjacent transitions.
    # Joint conditional-coverage LR uses common transition-conditioned sample, excluding segment starts.
    lucc=max(0.,2*(ll(tot,n01+n11,p)-ll(tot,n01+n11,alpha)))
    lcc=lucc+lind
    return dict(n=n,hits=k,rate=k/n,expected=n*alpha,adjacent_pairs=tot,n00=n00,n01=n01,n10=n10,n11=n11,
                p01=p01,p11=p11,LRuc=luc,p_uc=float(chi2.sf(luc,1)),LRind=lind,p_ind=float(chi2.sf(lind,1)),LRcc_pairs=lcc,p_cc_pairs=float(chi2.sf(lcc,2)))

coverage_rows=[]; ci=[]; riv_names=['E19','E20','E21']
for label,qq in [('Proposed',q),('Matched static POT',f[['A00_q95','A00_q99']].to_numpy())]:
    for j,lev in enumerate(c):coverage_rows.append(dict(model=label,level=lev,**coverage(qq[:,j],lev)))
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (S,D,RK)}
for label in riv_names:
    fn=R/label.lower()/'results/forecasts.parquet'
    x=pd.read_parquet(fn)
    assert pd.DatetimeIndex(x.origin).equals(origin.repeat(2)) and np.array_equal(x.loss_bp,y.repeat(2)) and np.array_equal(x.level,np.tile(c,n))
    qq=x.var_bp.to_numpy().reshape(n,2)
    hashes[str(fn)]=hashlib.sha256(fn.read_bytes()).hexdigest()
    delta=score(qq)-base
    for j,lev in enumerate(c):
        coverage_rows.append(dict(model=label,level=lev,**coverage(qq[:,j],lev)))
        z=delta[:,j]
        assert np.max(abs(z-d[f'{label}_{int(lev*100)}']))<1e-10
        m=float(z.mean());se=float(np.sqrt(lrv(z)/n))
        # Bonferroni normal interval across six only as unadjusted-for-selection descriptive precision.
        # Pointwise 95% normal interval and Bonferroni simultaneous nominal level included.
        a95=norm.ppf(.975);aB=norm.ppf(1-.05/12)
        denom=float(score(qq)[:,j].mean())
        ci.append(dict(model=label,level=lev,delta_bp=m,relative_pct=100*m/denom,se_bp=se,
                       low95_bp=m-a95*se,high95_bp=m+a95*se,
                       low_bonf_bp=m-aB*se,high_bonf_bp=m+aB*se,comparator_score_bp=denom))
r=pd.read_csv(RK); r=r[r['sample']=='pooled'].copy()
assert len(r)==48 and (r.n==n).all()
p=pd.DataFrame([dict(sample='pooled',level=lev,model='Proposed',n=n,pinball_bp=base[:,j].mean(),source='recalculated frozen forecasts') for j,lev in enumerate(c)])
r=pd.concat([r,p],ignore_index=True)
r['rank']=r.groupby('level').pinball_bp.rank(method='min').astype(int)
assert (r[r.model=='Proposed']['rank']==1).all()
r=r.sort_values(['level','rank','model'])
result=dict(n=n,adjacent_pairs=int(adj.sum()),segments=int(n-adj.sum()),calibration=coverage_rows,intervals=ci,
            ranking=r[['level','model','n','pinball_bp','rank','source']].to_dict('records'),hashes=hashes)
a.out.write_text(json.dumps(result,indent=2))
print(pd.DataFrame(coverage_rows)[['model','level','hits','adjacent_pairs','p_uc','p_ind','p_cc_pairs','n11']].to_string(index=False))
print(pd.DataFrame(ci)[['model','level','delta_bp','se_bp','low95_bp','high95_bp','low_bonf_bp','high_bonf_bp']].to_string(index=False))
