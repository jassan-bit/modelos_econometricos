"""E22.1, development only. Run from the repository root.
No E19 forecast results, post-2024 files, or E20/E21 panels are read.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit,logit
from scipy.stats import genpareto,t as student
P=Path(__file__).resolve().parent
ROOT=P.parent
sys.path.insert(0,str(ROOT))
from e19.model import fit,scale,quantiles
from e22_design.math_reference import trace as reference_trace
C=np.array([.95,.99])
GRID=[(h,e) for e in [0.,.04,.12,.30] for h in [6,42,168]]
MOD=['A00','A10','A01','A11','B0','B1','B2','E19']
END=pd.Timestamp('2024-12-25',tz='UTC')
BAR=pd.Timedelta('4h')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def verify_inputs():
    for line in (P/'PREFIT_SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1);assert sha(ROOT/name)==h,(name,'checksum')
    # Validation archive explicitly limited to development
    a=pd.read_parquet(ROOT/'e19/validation.parquet')
    assert pd.to_datetime(a.origin,utc=True).max()<END
    return a

def loss(y,q):
    return (y-q)*(C-(y<q))

def gpd_fit(z,tau):
    u=float(np.quantile(z,tau,method='linear')); y=z[z>u]-u
    assert u>0 and len(y)>=100
    p0=len(y)/len(z); body=np.sort(z[z<=u]);body=np.r_[body,u] if body[-1]!=u else body
    mean=float(y.mean())
    def nll(par):
        b=mean*np.exp(par[0]); xi=par[1];w=y/b
        v=w if xi==0 else np.log1p(xi*w)/xi
        return np.log(b)+(1+xi)*v.mean()
    fits=[minimize(nll,[0.,xi],method='L-BFGS-B',bounds=[(-6,6),(0,.999999)],options={'ftol':1e-13,'gtol':1e-8,'maxiter':500}) for xi in [0,.1,.3,.7]]
    valid=[r for r in fits if r.success and np.isfinite(r.fun)]
    if not valid:raise ArithmeticError('GPD MLE failed')
    r=min(valid,key=lambda v:v.fun)
    beta=mean*np.exp(r.x[0]);xi=r.x[1]
    return dict(tau=tau,n=len(z),excess=len(y),u=u,p0=p0,beta=float(beta),xi=float(xi),nll=float(r.fun),boundary=bool(xi<1e-6 or xi>.999998 or abs(r.x[0])>5.999999),valid_starts=len(valid),iterations=int(r.nit),body=body)

def gpd_log(x,b,xi):
    w=x/b
    v=w if xi==0 else np.log1p(xi*w)/xi
    return -np.log(b)-(1+xi)*v

def paths(y,s,tail):
    z=y/s;u=tail['u'];p0=tail['p0'];b0=tail['beta'];xi=tail['xi']
    h,e=np.array(GRID).T;rho=2**(-1/h);a=np.zeros(len(h));b=a.copy()
    P=np.zeros((len(y),len(h)));B=P.copy();lp=P.copy();lb=P.copy()
    for i,zi in enumerate(z):
        p=np.where(a==0,p0,expit(logit(p0)+a));beta=b0*np.exp(b)
        I=zi>u
        P[i]=p;B[i]=beta
        lp[i]=-np.log(p if I else 1-p)
        if I:
            ex=zi-u;lb[i]=-gpd_log(ex,beta,xi)
            w=ex/beta;v=w if xi==0 else np.log1p(xi*w)/xi
            signal=-np.expm1(-v)*2-1
        else:signal=0
        a=np.clip(rho*a+e*(float(I)-p),-1.5,1.5);b=np.clip(rho*b+e*signal,-1.5,1.5)
    assert np.isfinite(P).all() and np.isfinite(B).all() and np.isfinite(lp).all() and np.isfinite(lb).all()
    return P,B,lp,lb

def q_cell(s,p,b,tail):
    p,b=np.broadcast_arrays(p,b);p=np.broadcast_to(p,s.shape);b=np.broadcast_to(b,s.shape)
    out=np.empty((len(s),2));used=np.zeros_like(out,dtype=bool);u=tail['u'];xi=tail['xi'];body=tail['body']
    for k,c in enumerate(C):
        sel=c<=1-p;used[:,k]=sel
        if np.any(sel):out[sel,k]=s[sel]*np.quantile(body,c/(1-p[sel]),method='linear')
        r=np.log(p[~sel]/(1-c));v=r if xi==0 else np.expm1(xi*r)/xi
        out[~sel,k]=s[~sel]*(u+b[~sel]*v)
    assert np.isfinite(out).all() and (out[:,0]<=out[:,1]).all()
    return out,used

def weighted_q(x,w,c):
    i=np.argsort(x,kind='stable');a=np.cumsum(w[i])
    return max(1e-6,float(x[i[np.searchsorted(a,c*a[-1],side='left')]]))

def replay(d,a,b,i,cfg,specs):
    n=cfg['training_days'][i]*6; train=d.iloc[:n]
    stop=pd.Timestamp(cfg['training_stop_exclusive'][i],tz='UTC')
    assert train.index[-1]+BAR==stop<=a
    eligible=train.index[train.index.to_series().diff(42)==42*BAR]
    window=d.loc[(d.index>=stop)&(d.index<b)]
    assert window.index.equals(pd.date_range(stop,b,freq='4h',inclusive='left'))
    mask=window.index>=a
    assert mask.sum()==cfg['validation_days'][i]*6
    y=-window.r.to_numpy();ty=-train.loc[eligible,'r'].to_numpy()
    m=[fit(train,s) for s in specs]
    qtr=np.sort(np.column_stack([scale(train,eligible,m[k])*quantiles(m[k],specs[k][3])[k] for k in range(2)]),axis=1)
    ratio=[weighted_q(ty/qtr[:,k],qtr[:,k],c) for k,c in enumerate(C)]
    vol=[scale(d.loc[:window.index[-1]],window.index,bj) for bj in m]
    raw=np.column_stack([vol[k]*quantiles(m[k],specs[k][3])[k] for k in range(2)])
    orig=np.sort(raw,axis=1);b2raw=orig*np.array(ratio);b2=np.sort(b2raw,axis=1)
    out=[]
    for j in range(2):
        s=vol[j];trvol=scale(train,eligible,m[j]);z=ty/trvol
        tails=[gpd_fit(z,tau) for tau in [.90,.875,.925]]
        tail=tails[0];assert len(z)==m[j]['observations']
        p,beta,lp,lb=paths(y,s,tail)
        emp=s[:,None]*np.quantile(z,C);ts=s[:,None]*student.ppf(C,df=m[j]['student']['df'],scale=m[j]['student']['scale'])
        out.append(dict(fold=i+1,name=['primary','sensitivity'][j],model=m[j],other_model=m[1-j],ratio=ratio,window=window,mask=mask,y=y,s=s,tail=tail,tails=tails,P=p,B=beta,lp=lp,lb=lb,q0=emp,q1=ts,q2=b2,q2raw=b2raw,orig=orig,orig_raw=raw,stop=stop,from_=a,to=b))
    return out

def select(folds,name):
    v=[f for f in folds if f['name']==name]
    sc=np.concatenate([f['lp'][f['mask']] for f in v]);sm=np.concatenate([f['lb'][f['mask']] for f in v])
    means=np.array([sc.mean(0),sm.mean(0)])
    sel=means.argmin(1).tolist()
    return means,sel

def get_cells(f,sel):
    t=f['tail'];s=f['s'];p=f['P'][:,sel[0]];b=f['B'][:,sel[1]]
    cells=[q_cell(s,pp,bb,t) for pp,bb in [(t['p0'],t['beta']),(p,t['beta']),(t['p0'],b),(p,b)]]
    q=np.stack([z[0] for z in cells],axis=1);used=np.stack([z[1] for z in cells],axis=1)
    q_all=np.concatenate([q,np.stack([f['q0'],f['q1'],f['q2'],f['orig']],axis=1)],axis=1)
    assert np.isfinite(q_all).all() and (q_all[:,:,0]<=q_all[:,:,1]).all()
    return q_all,used

def audit_fold(d,f,sel,spec):
    # reference trace includes unscored warmup, compare independent implementation on whole fold.
    hp,ap=GRID[sel[0]];hb,ab=GRID[sel[1]];t=f['tail'];w=f['window'];y=f['y'];s=f['s']
    expected,used=get_cells(f,sel)
    ref,params,scores=reference_trace(y,s,t['u'],t['p0'],t['beta'],t['xi'],t['body'],hp,hb,ap,ab)
    np.testing.assert_allclose(expected[:,:4],ref,rtol=2e-12,atol=2e-10)
    np.testing.assert_allclose(params[:,0],f['P'][:,sel[0]],rtol=2e-12,atol=1e-13)
    np.testing.assert_allclose(params[:,1],f['B'][:,sel[1]],rtol=2e-12,atol=1e-13)
    np.testing.assert_allclose(scores[:,1,0],f['lp'][:,sel[0]],rtol=1e-11,atol=1e-11)
    np.testing.assert_allclose(scores[:,2,1],f['lb'][:,sel[1]],rtol=1e-11,atol=1e-11)
    tests=[]
    for k in [np.where(f['mask'])[0][0],len(w)//2,len(w)-1]:
        idx=w.index[k];sub=d.loc[:idx].copy();sub.iloc[-1,:]=1e6
        v=scale(sub,w.index[:k+1],f['model'])
        yn=-sub.loc[w.index[:k+1],'r'].to_numpy()
        p,b,_,_=paths(yn,v,t)
        check=np.stack([q_cell(v,pp,bb,t)[0] for pp,bb in [(t['p0'],t['beta']),(p[:,sel[0]],t['beta']),(t['p0'],b[:,sel[1]]),(p[:,sel[0]],b[:,sel[1]])]],axis=1)
        err=np.max(abs(check-expected[:k+1,:4]));assert err<1e-8
        tests.append(dict(scale=f['name'],fold=f['fold'],origin=str(idx),prefix_max_delta_bp=err,reference_max_delta_bp=float(np.max(abs(expected[:,:4]-ref)))))
    return tests

def serialize_tail(t):
    return {k:v for k,v in t.items() if k!='body'}

def main():
    archive=verify_inputs()
    cfg=json.loads((ROOT/'config/design.json').read_text());frozen=json.loads((ROOT/'e19/freeze.json').read_text());specs=[tuple(x['spec']) for x in frozen['models']]
    d=pd.read_parquet(ROOT/'e19/development.parquet')
    assert len(d)==3960 and d.index[-1]+BAR==END and d.index.is_unique and d.index.is_monotonic_increasing
    dates=pd.to_datetime(cfg['validation_blocks'],utc=True)
    folds=[]
    for i,(a,b) in enumerate(zip(dates[:-1],dates[1:])):
        folds.extend(replay(d,a,b,i,cfg,specs));print('fit fold',i+1,flush=True)
    all_grid=[];fold_grid=[];panels=[];audits=[];params=[];fold_info=[];choices={};final={};rank=[];factors=[];diagnostics=[];benchmark_factors=[];fold_params=[]
    for name in ['primary','sensitivity']:
        j=0 if name=='primary' else 1
        means,sel=select(folds,name)
        choices[name]={'frequency_h':GRID[sel[0]][0],'frequency_eta':GRID[sel[0]][1],'severity_h':GRID[sel[1]][0],'severity_eta':GRID[sel[1]][1]}
        for k,(h,e) in enumerate(GRID):
            for l,component in enumerate(['frequency','severity']):all_grid.append(dict(scale=name,component=component,h=h,eta=e,mean_log_score=means[l,k],n=2154,selected=k==sel[l]))
        frames=[];relative=[]
        for f in [g for g in folds if g['name']==name]:
            m=f['mask'];w=f['window'];t=f['tail'];s=f['s'];y=f['y'];q,body=get_cells(f,sel)
            audit= audit_fold(d,f,sel,specs[j]);audits.extend(audit)
            assert np.isfinite(q).all()
            for k,(h,e) in enumerate(GRID):
                for l,comp in enumerate(['frequency','severity']):
                    tab=f['lp'] if l==0 else f['lb']
                    fold_grid.append(dict(scale=name,fold=f['fold'],component=comp,h=h,eta=e,n=int(m.sum()),mean_log_score=tab[m,k].mean()))
            for tt in f['tails']:params.append(dict(scale=name,fold=f['fold'],train_until=f['stop'],**serialize_tail(tt)))
            fold_params.append(dict(scale=name,fold=f['fold'],scale_model=f['model'],tail=serialize_tail(f['tail'])))
            if j==0:
                benchmark_factors.extend(dict(fold=f['fold'],level=c,multiplier=f['ratio'][k]) for k,c in enumerate(C))
            scores=loss(y[:,None,None],q);hits=y[:,None,None]>q
            mask=m;z=y/s;exc=z>t['u'];I=exc.astype(int)
            frame=pd.DataFrame(dict(scale=name,fold=f['fold'],origin=w.index[m],loss_bp=y[m],scale_bp=s[m],z=z[m],u=t['u'],threshold_exceedance=exc[m],p0=t['p0'],p_dynamic=f['P'][m,sel[0]],beta0=t['beta'],beta_dynamic=f['B'][m,sel[1]],xi=t['xi'],occ_static_score=f['lp'][m,0],occ_dynamic_score=f['lp'][m,sel[0]],mag_static_score=f['lb'][m,0],mag_dynamic_score=f['lb'][m,sel[1]]))
            excess=z[m]-t['u'];pit0=np.full(m.sum(),np.nan);pit1=pit0.copy();me=exc[m];pit0[me]=genpareto.cdf(excess[me],t['xi'],scale=t['beta']);pit1[me]=genpareto.cdf(excess[me],t['xi'],scale=f['B'][m,sel[1]][me]);frame['pit_static']=pit0;frame['pit_dynamic']=pit1
            b0=scores[m,MOD.index('B0'),:].mean(0)
            for k,c in enumerate(C):
                suf=str(int(c*100))
                for l,mod in enumerate(MOD):
                    frame[f'{mod}_q{suf}']=q[m,l,k];frame[f'{mod}_loss{suf}']=scores[m,l,k];frame[f'{mod}_hit{suf}']=hits[m,l,k]
                    if l<4:frame[f'{mod}_body{suf}']=body[m,l,k]
                    fold_info.append(dict(scale=name,fold=f['fold'],model=mod,level=c,n=int(m.sum()),pinball_bp=scores[m,l,k].mean(),hits=int(hits[m,l,k].sum()),expected=int(m.sum())*(1-c),mean_var_bp=q[m,l,k].mean(),body_count=int(body[m,l,k].sum()) if l<4 else None,crossings_raw=int((f['q2raw'][m,0]>f['q2raw'][m,1]).sum()) if mod=='B2' else (int((f['orig_raw'][m,0]>f['orig_raw'][m,1]).sum()) if mod=='E19' else 0)))
                f_=(scores[m,0,k]-scores[m,1,k]+scores[m,2,k]-scores[m,3,k])/2
                M=(scores[m,0,k]-scores[m,2,k]+scores[m,1,k]-scores[m,3,k])/2
                J=(scores[m,2,k]-scores[m,3,k])-(scores[m,0,k]-scores[m,1,k])
                np.testing.assert_allclose(f_+M,scores[m,0,k]-scores[m,3,k],rtol=1e-10,atol=1e-10)
                frame[f'F{suf}']=f_;frame[f'M{suf}']=M;frame[f'J{suf}']=J
            for st,pp,bb in [('static',np.full(m.sum(),t['p0']),pit0),('dynamic',f['P'][m,sel[0]],pit1)]:
                diagnostics.append(dict(scale=name,fold=f['fold'],state=st,n=int(m.sum()),excesses=int(exc[m].sum()),expected_excesses=float(pp.sum()),brier=np.mean((I[m]-pp)**2),pit_mean=np.nanmean(bb),pit_std=np.nanstd(bb),p_min=float(pp.min()),p_max=float(pp.max()),beta_min=t['beta'] if st=='static' else f['B'][m,sel[1]].min(),beta_max=t['beta'] if st=='static' else f['B'][m,sel[1]].max()))
            relative.append(scores[m,:4,:]/b0)
            frames.append(frame)
        panel=pd.concat(frames,ignore_index=True);assert len(panel)==2154 and pd.DatetimeIndex(panel.origin).equals(pd.date_range(dates[0],END,freq='4h',inclusive='left'))
        for k,c in enumerate(C):
            su=str(int(c*100));original=archive[archive.level==c].sort_values('origin')
            np.testing.assert_array_equal(pd.to_datetime(original.origin,utc=True).to_numpy(),panel.origin.to_numpy())
            np.testing.assert_allclose(panel[f'E19_q{su}'],original.var_bp,rtol=1e-8,atol=1e-8)
            np.testing.assert_allclose(panel.loss_bp,original.loss_bp,rtol=0,atol=0)
            b0=panel[f'B0_loss{su}'].mean()
            pin=[panel[f'{v}_loss{su}'].mean() for v in MOD]
            for mod,mu in zip(MOD,pin):
                rank.append(dict(scale=name,level=c,model=mod,n=len(panel),pinball_bp=mu,rank=1+sum(p<mu for p in pin),gain_vs_A00_pct=100*(pin[0]-mu)/pin[0],gain_vs_B2_pct=100*(pin[6]-mu)/pin[6],gain_vs_E19_pct=100*(pin[7]-mu)/pin[7],exceptions=int(panel[f'{mod}_hit{su}'].sum()),expected=len(panel)*(1-c),crossings=int(sum(x['crossings_raw'] for x in fold_info if x['scale']==name and x['model']==mod and x['level']==c)),body_count=int(panel[f'{mod}_body{su}'].sum()) if mod in MOD[:4] else None))
            for effect in ['F','M','J']:
                v=panel[f'{effect}{su}'];factors.append(dict(scale=name,level=c,effect=effect,n=len(v),mean_bp=v.mean(),relative_pct=100*v.mean()/b0,sd_bp=v.std(ddof=1),identically_zero=bool((v==0).all()),normalizer_B0_bp=b0))
        values=np.concatenate(relative).mean(axis=(0,2));winner=int(values.argmin());choices[name].update(candidate=MOD[winner],selection_relative_scores=dict(zip(MOD[:4],map(float,values))))
        panels.append(panel)
        # full development static estimation, no forecast after END
        eligible=d.index[d.index.to_series().diff(42)==42*BAR]
        mm=fit(d,specs[j]);zz=-d.loc[eligible,'r'].to_numpy()/scale(d,eligible,mm)
        tf=[gpd_fit(zz,tau) for tau in [.90,.875,.925]]
        for tt in tf:params.append(dict(scale=name,fold='final',train_until=END,**serialize_tail(tt)))
        final[name]={'scale':mm,'tail':serialize_tail(tf[0]),'body':tf[0]['body'].tolist(),'dynamics':choices[name],'status':'development candidate only; no prospective freeze'}
        print(name,choices[name],flush=True)
    eligible=d.index[d.index.to_series().diff(42)==42*BAR]
    y=-d.loc[eligible,'r'].to_numpy()
    e19_models=[final[x]['scale'] for x in ['primary','sensitivity']]
    q=np.sort(np.column_stack([scale(d,eligible,m)*quantiles(m,specs[k][3])[k] for k,m in enumerate(e19_models)]),axis=1)
    benchmark_factors.extend(dict(fold='final',level=c,multiplier=weighted_q(y/q[:,k],q[:,k],c)) for k,c in enumerate(C))
    (P/'fold_scale_parameters.json').write_text(json.dumps(fold_params,indent=2)+'\n')
    for name,tab in [('benchmark_factors',benchmark_factors),('grid',all_grid),('fold_grid',fold_grid),('tail_parameters',params),('fold_metrics',fold_info),('summary',rank),('factorial',factors),('calibration',diagnostics),('prefix_audit',audits)]:
        pd.DataFrame(tab).to_csv(P/(name+'.csv'),index=False)
    panel=pd.concat(panels,ignore_index=True);panel.to_parquet(P/'development_forecasts.parquet',index=False,compression='zstd',compression_level=9)
    (P/'selection.json').write_text(json.dumps(choices,indent=2)+'\n')
    (P/'final_development_parameters.json').write_text(json.dumps(final,indent=2)+'\n')
    (P/'audit.json').write_text(json.dumps(dict(development_n=len(d),validation_n_each_scale=2154,first=str(d.index.min()),last=str(d.index.max()),target_end=str(END),folds=6,scale_variants=2,prefix_checks=len(audits),max_prefix_delta_bp=max(x['prefix_max_delta_bp'] for x in audits),max_reference_delta_bp=max(x['reference_max_delta_bp'] for x in audits),archive_E19_reproduced=True,test_accessed=False,pre_fit_commit='7416272d9bda8c7139c5c1270da212ff13684830',versions={'numpy':np.__version__,'pandas':pd.__version__}),indent=2)+'\n')
    print(pd.DataFrame(rank).query("scale=='primary'")[['level','model','pinball_bp','rank','exceptions']].to_string(index=False))
if __name__=='__main__':main()
