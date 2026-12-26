from pathlib import Path
import pandas as pd, numpy as np, gzip, json, hashlib, re, argparse
from scipy.special import expit, logit
from scipy.stats import norm
# Run from a clean repository checkout: python paper5_manuscript/audit_frozen_20261226.py --repo . --output audit_numeric.json
parser = argparse.ArgumentParser(description='Read-only independent fixed-parameter checks; no re-estimation or simulation.')
parser.add_argument('--repo', type=Path, default=Path('.'))
parser.add_argument('--manuscript', type=Path, default=None)
parser.add_argument('--sensitivity', type=Path, default=None)
parser.add_argument('--pilot', type=Path, default=None)
parser.add_argument('--output', type=Path, default=Path('audit_numeric.json'))
args = parser.parse_args()
R = args.repo
S=pd.read_parquet(args.sensitivity or R/'e22_2/forecasts_sensitivity.parquet')
P=pd.read_parquet(args.pilot or R/'e22_validation/pilot_differences.parquet')
t=pd.DatetimeIndex(S.origin); y=S.loss_bp.to_numpy(); n=len(y); c=np.array([.95,.99]);
assert n==4254 and t.is_unique and t.is_monotonic_increasing and t.equals(pd.DatetimeIndex(P.origin)) and np.array_equal(y,P.loss_bp)
# independent fixed-parameter reconstruction from 4h observables. No fit.
dev=pd.read_parquet(R/'e19/development.parquet'); d=pd.concat([dev]+[pd.read_parquet(p) for p in sorted((R/'e19/inputs').glob('*.parquet'))]); hold=d.index>=pd.Timestamp('2024-12-25',tz='UTC'); hidx=d.index[hold]; ix=hidx.get_indexer(t)
assert len(dev)==3960 and len(hidx)==4380 and len(d)==8340 and hidx.equals(pd.date_range(hidx[0],periods=4380,freq='4h')) and (ix>=0).all()
assert np.array_equal(-d.loc[t,'r'],y)
par=json.load(gzip.open(R/'e22_1/final_development_parameters.json.gz','rt'))
metrics=pd.read_csv(R/'e22_2/metrics.csv'); cal=pd.read_csv(R/'e22_2/pot_calibration.csv'); effects=pd.read_csv(R/'e22_validation/historical_effects.csv')
# Preserve source hashes: bytes obtained directly from storage.
manifest={};
for l in (R/'e22_2/INPUT_SHA256SUMS').read_text().splitlines():
 h,p=l.split('  ',1);f=R/p
 if f.exists():manifest[p]={'expected':h,'actual':hashlib.sha256(f.read_bytes()).hexdigest(),'ok':hashlib.sha256(f.read_bytes()).hexdigest()==h}
assert all(v['ok'] for v in manifest.values())
print('Input manifest entries checked:',len(manifest))
def pb(q):return (y[:,None]-q)*(c-(y[:,None]<q))
def features(m):
 z=.5*np.log(np.maximum(d[['rv','rv12','rv6']].to_numpy(),1e-8)); cell=6*np.maximum(d.index.dayofweek-4,0)+d.index.hour//4; lam=m['spec'][1]; g=lam*np.array(m['profile'])[cell]; zz=z-g
 X=np.ones((len(d),9));X[:42,1:]=np.nan
 # direct sum, prior 42 contiguous observations only
 for k in range(42,len(d)):
  if d.index[k]-d.index[k-42]!=pd.Timedelta(hours=168):X[k,1:]=np.nan;continue
  X[k,1:4]=[zz[k-l:k,0].mean() for l in [1,6,42]];X[k,4:6]=zz[k-1,1:];row=d.iloc[k-1]; X[k,6:]=[row.neg/row.rv-.5,row.r/np.sqrt(row.rv),np.clip(1-row.bpv/row.rv,0,1)]
 s=np.exp(m['center']+m['spec'][2]*(X@np.asarray(m['beta'])-m['center'])+g[:,0]);return s,X,zz,g
variants={};scores={};qdict={};errors={};
for label,pr in par.items():
 m=pr['scale'];ta=pr['tail'];s,X,zz,g=features(m); # OLS residual normal equation diagnostic, no regression refitting
 valid=np.isfinite(s[:len(dev)]); assert valid.sum()==ta['n']==3876
 fitted=X[:len(dev)][valid]@np.asarray(m['beta']); residual=zz[:len(dev),0][valid]-fitted
 print(label,'normal equation max',np.max(np.abs(X[:len(dev)][valid].T@residual)))
 zz0=-dev.r.to_numpy()[valid]/s[:len(dev)][valid];u=np.quantile(zz0,.9); assert abs(u-ta['u'])<1e-12 and (zz0>u).sum()==ta['excess']; body=np.sort(zz0[zz0<=u]);body=np.r_[body,u] if body[-1]!=u else body;assert np.max(abs(body-np.array(pr['body'])))<1e-11
 sh=s[hold];yh=-d.r.to_numpy()[hold];state=0.;probs=[];I=yh/sh>ta['u'];
 for event in I:
  p=float(expit(logit(ta['p0'])+state));probs.append(p); state=float(np.clip(2**(-1/6)*state+.30*(event-p),-1.5,1.5))
 p=np.asarray(probs)
 def q(p):
  p=np.broadcast_to(p,sh.shape);result=[]
  for a in c:
   bodymask=a<=1-p; v=np.empty(len(p));v[bodymask]=np.quantile(pr['body'],a/(1-p[bodymask]),method='linear');v[~bodymask]=ta['u']+ta['beta']*np.expm1(ta['xi']*np.log(p[~bodymask]/(1-a)))/ta['xi'];result.append(sh*v)
  return np.stack(result,axis=1)[ix]
 q0=q(ta['p0']);q1=q(p); variants[label]=(q0,q1);qdict[label]=(sh,p,ta);scores[label]={}
 assert (q1[:,0]<=q1[:,1]).all() and (q0[:,0]<=q0[:,1]).all()
 for name,qq in [('A00',q0),('A10',q1)]:
  sc=pb(qq); scores[label][name]=sc;g0=metrics.query('scale==@label and group=="all" and model==@name').sort_values('level');assert np.max(np.abs(sc.mean(0)-g0.pinball_bp))<1e-10 and np.array_equal((y[:,None]>qq).sum(0),g0.exceptions)
 for name,pp in [('static',np.full(n,ta['p0'])),('dynamic',p[ix])]:
  events=I[ix]; vals=np.array([events.sum(),pp.sum(),np.mean((events-pp)**2),-np.mean(np.log(np.where(events,pp,1-pp)))]);g0=cal.query('scale==@label and group=="all" and state==@name').iloc[0]; assert np.allclose(vals,g0[['hits','expected','brier','logscore']].astype(float),atol=1e-10,rtol=1e-10)
 if label=='sensitivity':
  errors={'scale':float(np.max(abs(sh[ix]-S.scale_bp))), 'p':float(np.max(abs(p[ix]-S.p_dynamic))), 'static_q':float(np.max(abs(q0-S[['A00_q95','A00_q99']].to_numpy()))),'dynamic_q':float(np.max(abs(q1-S[['A10_q95','A10_q99']].to_numpy())))}
  assert max(errors.values())<1e-8
  assert np.array_equal(I[ix],S.threshold_hit)
 print(label,'static score',pb(q0).mean(0),'dynamic score',pb(q1).mean(0),'hits', (y[:,None]>q1).sum(0),'p min/max',p.min(),p.max())
q=variants['sensitivity'][1];ss=pb(q);rows=[];ds=[];rivals={}
for e in [19,20,21]:
 f=pd.read_parquet(R/f'e{e}/results/forecasts.parquet');assert pd.DatetimeIndex(f.origin).equals(t.repeat(2)) and np.array_equal(f.level,np.tile(c,n)) and np.array_equal(f.loss_bp,y.repeat(2));rq=f.var_bp.to_numpy().reshape(-1,2);rivals[e]=rq;rs=pb(rq);assert np.max(abs(rs.ravel()-f.pinball_bp))<1e-10 and np.array_equal((y[:,None]>rq).ravel(),f.hit); delta=rs-ss;ds.append(delta)
 for k,L in enumerate([95,99]):
  assert np.max(abs(delta[:,k]-P[f'E{e}_{L}']))<1e-10
  rows.append(dict(model=f'E{e}',VaR=L,n=n,pinball=float(rs[:,k].mean()),candidate=float(ss[:,k].mean()),delta=float(delta[:,k].mean()),relgain=float(100*delta[:,k].mean()/rs[:,k].mean()),hits=int((y>rq[:,k]).sum())))
print('Replayed error',errors);print(pd.DataFrame(rows).to_string(index=False))
sp=[];reg=[]
for g in ['historical','extension','december']:
 m=S.split==g; r=pb(rivals[21])[m].mean(0); a=ss[m].mean(0);sp.append(dict(segment=g,n=int(m.sum()),proposed95=a[0],rival95=r[0],proposed99=a[1],rival99=r[1],gain95=100*(r[0]-a[0])/r[0],gain99=100*(r[1]-a[1])/r[1]))
for g in ['low','middle','high']:
 m=S.regime==g; r=pb(rivals[21])[m].mean(0);a=ss[m].mean(0);reg.append(dict(regime=g,n=int(m.sum()),gain95=100*(r[0]-a[0])/r[0],gain99=100*(r[1]-a[1])/r[1]))
print(pd.DataFrame(sp).to_string(index=False));print(pd.DataFrame(reg).to_string(index=False))
# calendar-aware LRV and auxiliary projection
D=np.concatenate(ds,axis=1); slots=(t.asi8-t.asi8[0])//(4*3600*10**9);x=D[:,5];cov=np.column_stack([x,S.scale_bp,S.p_dynamic,S.A10_q99-S.A00_q99]); cov=(cov-cov.mean(0));cov[:,1:]/=cov[:,1:].std(0);v=np.zeros((int(slots[-1])+1,4));v[slots]=cov
out=[]
for L in [17,41,83,167]:
 C=v.T@v/n
 for l in range(1,L+1):
  g=v[l:].T@v[:-l]/n;C+=(1-l/(L+1))*(g+g.T)
 o=C[0,0];res=o-C[0,1:]@np.linalg.pinv(C[1:,1:])@C[1:,0];out.append(dict(lag=L,original=o,oracle=res,reduction=100*(1-res/o)))
print(pd.DataFrame(out).to_string(index=False));print('SE',np.sqrt(out[1]['original']/n),'delta',x.mean(),'marginal variance',x.var());new=[]
for N in [1092,2184,4368,6552,10920]:
 target=N*(x.mean()/(norm.ppf(.95)+norm.ppf(.8)))**2;new.append(dict(n=N,target=target,reduction=100*(1-target/out[1]['original'])))
print(pd.DataFrame(new).to_string(index=False))
# Check exact archived scores / hypothetical power tables, no simulation.
power=pd.read_csv(R/'e22_validation/calibrated_power.csv');mde=pd.read_csv(R/'e22_validation/calibrated_mde.csv');print(power.query("block==42 and stress==1 and scenario=='observed'")[['years','n','VaR95_joint','VaR99_joint','joint_power','E21_99']].to_string(index=False));print(power.query("block==42 and stress==1 and years in [1,3,5,10]").pivot(index='scenario',columns='years',values='joint_power').to_string());print(mde.query('block==42').pivot(index='years',columns='stress',values='mde_pct_best_each_level').to_string());
# cite/label lint and highlight lengths
tex=(args.manuscript or R/'paper5_manuscript/MANUSCRIPT.tex').read_text();refs=re.findall(r'\\bibitem\{([^}]+)\}',tex);cites=set(j for s in re.findall(r'\\cite\{([^}]+)\}',tex) for j in s.split(','));labels=re.findall(r'\\label\{([^}]+)\}',tex);use=set(re.findall(r'\\(?:eqref|ref)\{([^}]+)\}',tex));print('Bibliography',len(refs),'cited',len(cites),'uncited',set(refs)-cites,'missing',cites-set(refs),'label missing',use-set(labels),'duplicate labels',len(labels)-len(set(labels)));high=re.findall(r'^\\item (.*)$',tex,re.M)[:5];print('Highlights lengths',[(len(s.replace('\\%','%')),s) for s in high]); print('tables',len(re.findall(r'\\begin\{table\}',tex)),'figures',len(re.findall(r'\\begin\{figure\}',tex)),'equation environments',len(re.findall(r'\\begin\{equation\}',tex)),'aligns',len(re.findall(r'\\begin\{align\}',tex)))
json.dump(dict(hashes=manifest,replay_max_error=errors,comparisons=rows,segments=sp,regimes=reg,lrv=out,precision=new),args.output.open('w'),indent=2)
