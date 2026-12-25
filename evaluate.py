"""Scoring from the released forecast archive. Never estimates test parameters."""
from engine import ROOT,CFG,LABELS,C,COMP,loss,load_json
from freeze import F,T,blend,qr_forecast
from forecast import P
import numpy as np
import pandas as pd
import infer

def archive(part):
    frame=pd.concat([pd.read_parquet(p) for p in sorted((P/part).glob('bars_*.parquet'))],ignore_index=True)
    m=16 if part=='test' else 15
    times=pd.DatetimeIndex(frame.origin.iloc[::2*m])
    y=frame.loss_bp.to_numpy()[::2*m]
    raw=frame.var_raw_bp.to_numpy().reshape(-1,m,2)
    q=frame.var_bp.to_numpy().reshape(raw.shape)
    aux=pd.read_parquet(P/'aux'/(part+'.parquet')).set_index('origin')
    assert aux.index.equals(times)
    return frame,times,y,raw,q,aux

def inference(outdir):
    _,t,y,raw,q,_=archive('test')
    infer.evaluate(t,y,q,outdir)
    infer.gk(t,y,q,outdir)
    d=pd.read_csv(outdir/'T12_challenge.csv',float_precision='round_trip')
    d[d.family=='primary'].to_csv(outdir/'T12_primary20.csv',index=False)

def record(out,name,rows):
    pd.DataFrame(rows).to_csv(out/(name+'.csv'),index=False)

def comparison(out):
    _,t,y,raw,q,aux=archive('test')
    b=load_json(F/'blend.json')
    base=q[:,:15]
    n=len(t)
    assert np.array_equal(raw[:,15],blend(base,b['weights']['full']))
    S=loss(y,q)
    rawS=loss(y,raw)
    cross=(raw[:,:,0]>raw[:,:,1]).sum(axis=0)
    for k,c in enumerate(C):
        s=S[:,:,k].mean(axis=0)
        rows=[]
        for rank,j in enumerate(np.argsort(s,kind='stable'),1):
            count=int((y>q[:,j,k]).sum())
            err=100*(count/n-(1-c))
            rows.append(dict(rank=rank,model='E'+str(j),name=LABELS[j],level=c,n=n,
                pinball_bp=s[j],QSS=1-s[j]/s[0],gain_pct=100*(1-s[j]/s[0]),
                gain_bp=s[0]-s[j],mean_VaR_bp=q[:,j,k].mean(),exceptions=count,
                expected=n*(1-c),rate=count/n,coverage_error_pp=err,abs_error_pp=abs(err),
                crossings=cross[j],pinball_before_sort_bp=rawS[:,j,k].mean()))
        record(out,['T05_rank95','T06_rank99'][k],rows)

    rec=qr_forecast(base,b['qr'])
    qr=loss(y,np.sort(rec,axis=2))
    incr=[]
    for k,c in enumerate(C):
        for j in range(1,15):
            d=qr[:,0,k]-qr[:,j,k]
            dm,_,p,status=infer._dm(infer._grid(t),d)
            inc=base[:,j,k]
            r=np.corrcoef(inc,base[:,0,k])[0,1]
            incr.append(dict(level=c,added=f'E{j}',n=n,base_E0_QR_bp=qr[:,0,k].mean(),
                  augmented_bp=qr[:,j,k].mean(),gain_bp=d.mean(),gain_pct=100*d.mean()/qr[:,0,k].mean(),
                  dm=dm,p_one=p,status=status,crossed_base=(rec[:,0,0]>rec[:,0,1]).sum(),
                  crossed_extended=(rec[:,j,0]>rec[:,j,1]).sum(),corr_with_E0=r,
                  collinear_test=abs(r)>1-1e-12))
    tab=pd.DataFrame(incr)
    tab['p_holm']=infer._holm(tab.p_one)
    tab['evidence']=(tab.gain_bp>0)&(tab.p_holm<=.05)&~tab.collinear_test
    record(out,'T09_incremental',tab)
    variants={key:blend(base,w) for key,w in b['weights'].items() if key=='full' or key.startswith('omit_')}
    variants['equal']=base[:,COMP,:].mean(axis=1)
    variants['validation_winner']=np.column_stack([q[:,j,k] for k,j in enumerate(b['validation_winners'])])
    abl=[]
    for key,a in variants.items():
        s=loss(y,np.sort(a,axis=1))
        for k,c in enumerate(C):
            d=s[:,k]-S[:,15,k]
            abl.append(dict(level=c,variant=key,n=n,pinball_bp=s[:,k].mean(),penalty_vs_full_bp=d.mean(),
                 penalty_pct=100*d.mean()/S[:,15,k].mean(),rate=(y>np.sort(a,axis=1)[:,k]).mean(),
                 crossings=(a[:,0]>a[:,1]).sum(),pinball_before_sort_bp=loss(y,a)[:,k].mean()))
    record(out,'T11_ablation',abl)

    cuts=b['vol6_cuts']
    reg=np.digitize(aux.prior_vol6.to_numpy(),cuts)
    periods={'2025':t.year==2025,'2026':t.year==2026,**{name:reg==i for i,name in enumerate(['low','middle','high'])}}
    robust=[]
    for name,mask in periods.items():
        for k,c in enumerate(C):
            sub=S[mask,:,k].mean(0)
            for rank,j in enumerate(np.argsort(sub,kind='stable'),1):
                robust.append(dict(period=name,level=c,rank=rank,model=f'E{j}',n=mask.sum(),pinball_bp=sub[j],
                          gain_pct=100*(1-sub[j]/sub[0]),rate=(y[mask]>q[mask,j,k]).mean()))
    record(out,'T13_regimes',robust)
    sens=[];ctrl=[];crossed=[];profiles=[]
    for part in ['validation','test']:
        _,times,z,a,v,x=archive(part)
        s=loss(z,v)
        for j in range(v.shape[1]):
            for k,c in enumerate(C):
                crossed.append(dict(split=part,level=c,model=f'E{j}',n=len(z),crossings=(a[:,j,0]>a[:,j,1]).sum(),crossing_rate=(a[:,j,0]>a[:,j,1]).mean(),
                             score_raw=loss(z,a)[:,j,k].mean(),score_ordered=s[:,j,k].mean()))
        for j in [10,11,12]:
            for p in CFG['POT']:
                pred=v[:,j,:] if p==.90 else np.sort(x[[f'E{j}_{p}_{int(c*100)}' for c in C]].values,axis=1)
                for k,c in enumerate(C):
                    sens.append(dict(split=part,model=f'E{j}',threshold=p,level=c,n=len(z),
                             pinball_bp=loss(z,pred)[:,k].mean(),rate=(z>pred[:,k]).mean()))
        vc=np.sort(x[['E14C_95','E14C_99']].values,axis=1)
        sc=loss(z,vc)
        for k,c in enumerate(C):
            d=sc[:,k]-s[:,14,k]
            dm,p=infer.compare(times,d)
            ctrl.append(dict(split=part,level=c,n=len(z),E14C_bp=sc[:,k].mean(),E14_bp=s[:,14,k].mean(),
                         gain_bp=d.mean(),gain_pct=100*d.mean()/sc[:,k].mean(),dm=dm,p_two=p))
        if part=='validation':
            # Correlations of score differences by horizon support block sensitivity reporting.
            tmp=loss(z,np.sort(blend(v,b['weights']['full']),axis=1))
            for k,c in enumerate(C):
                for j in range(15):
                    delta=s[:,j,k]-tmp[:,k]
                    profiles.append(dict(level=c,model=f'E{j}',**{f'acf_{h}':np.corrcoef(delta[:-h],delta[h:])[0,1]
                                  for h in (1,6,18,42,84)}))
    control=pd.DataFrame(ctrl)
    control['p_holm_test']=np.nan
    idx=control.split=='test'
    control.loc[idx,'p_holm_test']=infer._holm(control.loc[idx,'p_two'])
    for name,rows in [('HAR_control',control),('POT_sensitivity',sens),('ordering',crossed),('validation_acf',profiles)]:
        record(out,name,rows)

def results(out,graphics=False):
    comparison(out)
    inference(out)
    import summary_fits
    summary_fits.generate(out)
    if graphics:
        from figures import render
        _,t,y,_,q,_=archive('test')
        render(t,y,q,T,ROOT/'figures')
if __name__=='__main__':
    results(T,True)
