"""Select the tail specification using only the E19 development calendar."""
from engine import ROOT, C, CFG, loss, save_json, load_json
from e19.lock import verify as verify19, DEV, END
from e19.model import fit, scale, quantiles
from e20.model import GRID, BAR, estimate, trace, synthetic
from download import sha
import numpy as np
import pandas as pd

HOME=ROOT/'e20'


def derive():
    assert synthetic()
    previous=verify19()
    d=pd.read_parquet(DEV)
    assert d.index[-1]+BAR==END and len(d)==3960
    v19=pd.read_parquet(ROOT/'e19/validation.parquet')
    t=pd.date_range(pd.Timestamp('2024-01-01',tz='UTC'),END,freq=BAR,inclusive='left')
    assert len(t)==2154 and t.repeat(2).equals(pd.DatetimeIndex(v19.origin))
    y=-d.loc[t,'r'].to_numpy()
    dates=pd.to_datetime(CFG['validation_blocks'],utc=True)
    assert dates[0]==t[0] and dates[-1]==END
    preds=np.full((len(t),len(GRID),2),np.nan)
    stat=preds.copy()
    diagnostics,folds,trialrows=[],[],[]
    estimates={}
    for i in range(7):
        n=CFG['training_days'][i]*6
        train=d.iloc[:n]
        end=train.index[-1]+BAR
        assert end==pd.Timestamp(CFG['training_stop_exclusive'][i],tz='UTC')
        if i<6:
            a,b=dates[i:i+2]
            mask=(t>=a)&(t<b)
            assert mask.sum()==6*CFG['validation_days'][i] and end<=a
            times=pd.date_range(end,b,freq=BAR,inclusive='left')
            valid=times>=a
            assert times[valid].equals(t[mask])
            future=d.loc[:times[-1]]
            actual=-future.loc[times,'r'].to_numpy()
        for k,c in enumerate(C):
            ref=previous['models'][k]
            m=fit(train,ref['spec']) if i<6 else ref
            if i<6:
                s=scale(future,times,m)
                raw_e19=s[valid]*quantiles(m,m['spec'][3])[k]
                np.testing.assert_allclose(raw_e19,v19.var_raw_bp.to_numpy()[k::2][mask],rtol=1.e-10)
            for tau in CFG['POT']:
                e=estimate(train,m,k,tau)
                opt=e['optimizer']
                counts={} if i==6 else dict(validation_n=int(mask.sum()),
                        validation_excess=int((actual[valid]/s[valid]>e['u']).sum()))
                tag=dict(fit=i+1,train_end=str(end),level=c,threshold=tau)
                diagnostics.append(dict(**tag,**{f:e[f] for f in ('n','excess','p','u','xi','beta','delta','min_support')},
                    **counts,valid_starts=sum(t['success'] for t in opt['trials']),
                    boundary=opt['boundary'],nll=opt['objective']))
                for j,row in enumerate(opt['trials']):
                    trialrows.append(dict(**tag,start_id=j,chosen=opt['selected_start']==j,
                                          **{f:row[f] for f in row if f!='start'},
                                          xi_start=row['start'][0],log_scale_start=row['start'][1]))
                if i==6:estimates[k,tau]=e
                else:
                    for j,spec in enumerate(GRID):
                        if tau!=spec[0]:continue
                        path=trace(actual,s,e,spec)
                        q=path[valid,0]
                        baseline=s[valid]*(e['u']+e['delta'])
                        preds[mask,j,k]=q
                        stat[mask,j,k]=baseline
                        def score(v):
                            err=y[mask]-v
                            return float((err*(c-(err<0))).mean())
                        folds.append(dict(fold=i+1,train_end=str(end),start=str(a),stop_exclusive=str(b),
                            margin=len(times)-int(mask.sum()),n=int(mask.sum()),candidate=j,level=c,
                            loss_bp=score(q),static_bp=score(baseline),exceptions=int((y[mask]>q).sum())))
    assert np.isfinite(preds).all() and np.isfinite(stat).all()
    scores=loss(y,preds).mean(axis=0)
    static=loss(y,stat).mean(axis=0)
    best=scores.argmin(axis=0)
    grid=[]
    for j,(tau,h,eta,w) in enumerate(GRID):
        for k,c in enumerate(C):
            grid.append(dict(candidate=j,level=c,threshold=tau,half_life_bars=h,eta=eta,severity_weight=w,
                    mean_loss_bp=scores[j,k],static_bp=static[j,k],exceptions=int((y>preds[:,j,k]).sum()),
                    selected=j==best[k]))
    q=np.column_stack([preds[:,j,k] for k,j in enumerate(best)])
    q0=np.column_stack([stat[:,j,k] for k,j in enumerate(best)])
    selected=v19[['origin','level','loss_bp','var_bp']].copy().rename(columns={'var_bp':'e19_bp'})
    selected['static_raw_bp']=q0.ravel()
    selected['var_raw_bp']=q.ravel()
    selected['var_bp']=np.sort(q,axis=1).ravel()
    selected['pinball_bp']=loss(y,np.sort(q,axis=1)).ravel()
    tails=[dict(**estimates[k,GRID[j][0]],spec=list(GRID[j])) for k,j in enumerate(best)]
    files=[DEV,ROOT/'config/design.json',ROOT/'e19/freeze.json',ROOT/'e19/validation.parquet',
           ROOT/'e19/model.py',ROOT/'tails.py',ROOT/'engine.py',ROOT/'infer.py',
           HOME/'plan.md',HOME/'model.py',HOME/'lock.py',HOME/'run.py',HOME/'independent.py']
    obj=dict(previous='86b4e7737960c1f4ca263a729e33a571121389e4',end=str(END),seed=42,
         scale_models=previous['models'],tails=tails,selected=best.tolist(),validation_n=len(t),
         validation_crossings=int((q[:,0]>q[:,1]).sum()),inputs={str(f.relative_to(ROOT)):sha(f) for f in files})
    return obj,dict(grid=pd.DataFrame(grid),folds=pd.DataFrame(folds),
                    diagnostics=pd.DataFrame(diagnostics),starts=pd.DataFrame(trialrows)),selected


def verify():
    expected=load_json(HOME/'freeze.json')
    for name,digest in expected['inputs'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Changed input '+name)
    obj,tables,selected=derive()
    def match(x,y):
        if isinstance(x,dict):
            assert set(x)==set(y)
            for k in x:match(x[k],y[k])
        elif isinstance(x,list):
            assert len(x)==len(y)
            for a,b in zip(x,y): match(a,b)
        elif isinstance(x,(float,np.floating)):
            np.testing.assert_allclose(x,y,rtol=1.e-7,atol=1.e-8)
        else:assert x==y,(x,y)
    match(obj,expected)
    for name,frame in tables.items():
        pd.testing.assert_frame_equal(frame,pd.read_csv(HOME/(name+'.csv')),rtol=1.e-7,atol=1.e-8)
    pd.testing.assert_frame_equal(selected,pd.read_parquet(HOME/'validation.parquet'),rtol=1.e-8,atol=1.e-8)
    return expected


if __name__=='__main__':
    if (HOME/'freeze.json').exists():
        print('Verified',verify()['selected'])
    else:
        obj,tables,selected=derive()
        for name,frame in tables.items():frame.to_csv(HOME/(name+'.csv'),index=False)
        selected.to_parquet(HOME/'validation.parquet',index=False,compression='zstd',compression_level=9)
        save_json(HOME/'freeze.json',obj)
        print(tables['grid'].query('selected').to_string(index=False))
