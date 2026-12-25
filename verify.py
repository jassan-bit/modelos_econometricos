"""Archive verification and independent checks. Run after evaluate.py."""
from evaluate import ROOT,T,F,CFG,COMP,C,archive,results,load_json
from engine import read_panel,fit_block,save_json,MODELS
from freeze import recalibrate,simplex
from download import CACHE
import check_stats
from pathlib import Path
import tempfile,hashlib
import pandas as pd
import numpy as np
from numpy.testing import assert_allclose as close
A=ROOT/'audit'

def data_check():
    # Independent label and intraday variance calculation on all retained dates.
    d=pd.concat([read_panel(x) for x in ['development.csv','holdout.csv']])
    series=[]
    for row in pd.read_csv(A/'sources_5m.csv').itertuples():
        a=pd.read_csv(CACHE/row.url.split('/')[-1],header=None,usecols=[0,4],compression='zip')
        times=pd.to_datetime(a[0],unit='ms' if row.month<'2025-01' else 'us',utc=True)
        series.append(pd.Series(np.log(a[4].to_numpy()),index=times))
    p=pd.concat(series)
    dates=(d.index.asi8[:,None]+pd.Timedelta('5min').value*np.arange(-1,48)).ravel()
    logprices=p.reindex(pd.to_datetime(dates,utc=True)).to_numpy().reshape(-1,49)
    r=10000*(logprices[:,-1]-logprices[:,0])
    rv=np.sum((10000*np.diff(logprices,axis=1))**2,axis=1)
    close(r,d.r,atol=1e-9,rtol=0)
    close(rv,d.rv,atol=1e-7,rtol=1e-11)
    return d,dict(verified_bars=len(d),r_max_abs_bp=abs(r-d.r).max(),rv_max_abs_bp2=abs(rv-d.rv).max())

def causality(d,t,raw,aux):
    n=int((d.index<pd.Timestamp(CFG['training_stop_exclusive'][-1],tz='UTC')).sum())
    out={}
    for i in (0,2148,3210):
        part=d.loc[:t[i]].copy()
        part.iloc[-1,0:2]=[3210.,7654321.]
        preds,log=fit_block(part,n,'prefix_check')
        locked=load_json(F/'parameters.json')
        assert all(log[m]['params']==locked[m] for m in MODELS)
        diffs={}
        for m,pred in preds.items():
            truth=raw[:i+1,int(m[1:]),:] if m in MODELS[:-1] else aux[[m+'_95',m+'_99']].to_numpy()[:i+1]
            delta=pred[part.index[n:].get_indexer(t[:i+1])]-truth
            diffs[m]=np.abs(delta).max()
        assert max(diffs.values())<=1e-7
        out[str(t[i])]=dict(n_compared=i+1,max_abs_bp=max(diffs.values()),series=len(diffs))
    return out

def validate_weights(t,y,q):
    b=load_json(F/'blend.json')
    wtab=pd.read_csv(T/'T10_weights.csv',float_precision='round_trip')
    fit=load_json(ROOT/'fits/E15.json')
    assert len(wtab)==110
    gaps=[]
    for variant,weights in b['weights'].items():
        n=int((t<pd.Timestamp(CFG['validation_blocks'][int(variant[1])],tz='UTC')).sum()) if variant.startswith('B') else len(y)
        idx=[ix for ix,j in enumerate(COMP) if variant!=f'omit_E{j}']
        for k,c in enumerate(C):
            w=np.zeros(5)
            w[idx],info=simplex(q[:n,np.array(COMP)[idx],k],y[:n],c)
            rows=wtab[(wtab.variant==variant)&(wtab.level==c)]
            assert (rows.n==n).all() and rows.component.tolist()==[f'E{j}' for j in COMP]
            close(w,rows.weight,rtol=1e-9,atol=1e-9)
            close(w,weights[k],rtol=1e-9,atol=1e-9)
            close(info['pinball_bp'],fit[variant][k]['pinball_bp'],atol=1e-10)
            gaps.append(info['gap_bp'])
    qr=recalibrate(y,q)
    for key,co in qr.items():
        close(b['qr'][key],co,rtol=1e-9,atol=1e-9)
    return dict(simplex_solutions=len(gaps),max_duality_gap_bp=max(gaps),qr_solutions=2*len(qr))

def main():
    if not __debug__:raise ValueError('Run without -O')
    d,info=data_check()
    check={'raw':info}
    b=load_json(F/'blend.json')
    for part,count,m in [('validation',2154,15),('test',3564,16)]:
        f,t,y,raw,q,x=archive(part)
        dates=(['2024-01-01','2024-12-25'],) if m==15 else CFG['scored_periods']
        expected=pd.DatetimeIndex([z for a,h in dates for z in pd.date_range(a,h,freq='4h',tz='UTC',inclusive='left')])
        assert t.equals(expected) and len(t)==count and len(f)==len(t)*2*m
        assert (f.status=='ok').all() and (f.split==part).all() and d.loc[t].scorable.all()
        assert pd.DatetimeIndex(f.origin).equals(t.repeat(2*m))
        assert (f.target-f.origin==pd.Timedelta('4h')).all()
        assert np.array_equal(f.model,np.tile(np.repeat([f'E{j}' for j in range(m)],2),len(t)))
        assert np.array_equal(f.level,np.tile(C,len(t)*m))
        assert np.array_equal(f.loss_bp,-d.r.loc[t].values.repeat(2*m))
        assert np.isfinite(q).all() and np.array_equal(q,np.sort(raw,axis=2))
        assert np.array_equal(f.crossing,np.repeat((raw[:,:,0]>raw[:,:,1]).ravel(),2))
        diff=f.loss_bp.values-f.var_bp.values
        hits=diff>0
        assert np.array_equal(hits,f.hit)
        scores=np.where(hits,f.level.values*diff,(f.level.values-1)*diff)
        close(scores,f.pinball_bp.values,atol=1e-12,rtol=0)
        close(x.prior_vol6,np.sqrt(d.rv.rolling(6).mean().shift().loc[t]),atol=1e-10)
        v=scores.reshape(-1,m,2).mean(0)
        for k,c in enumerate(C):
            ix=v[:,k].argsort(kind='stable')
            name='validation' if m==15 else ['T05_rank95','T06_rank99'][k]
            tab=pd.read_csv(T/(name+'.csv')).query('level==@c')
            assert list(tab.model)==[f'E{i}' for i in ix] and (tab.n==len(t)).all()
            close(tab.pinball_bp,v[ix,k],atol=1e-10,rtol=0)
            close(tab.rate,(y[:,None]>q[:,ix,k]).mean(0),atol=1e-12,rtol=0)
            if m==15:
                assert b['validation_winners'][k]==ix[0]
            else:
                close(raw[:,15,k],q[:,COMP,k]@b['weights']['full'][k],atol=1e-9,rtol=0)
                close(tab.QSS,1-v[ix,k]/v[0,k],atol=1e-10,rtol=0)
        check[part]=dict(records=len(f),origins=len(t),days=len(t)//6,
            max_pinball_error_bp=abs(scores-f.pinball_bp.values).max(),crossings=int((raw[:,:,0]>raw[:,:,1]).sum()))
        if m==15:
            check['refit_validation']=validate_weights(t,y,q)
        else:
            check['prefix_test']=causality(d,t,raw,x)
    check['independent']=check_stats.check()
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        results(out)
        names=sorted(p.name for p in out.glob('*.csv'))
        assert set(names)|{'validation.csv','T10_weights.csv'}=={p.name for p in T.glob('*.csv')}
        for name in names:
            orig,new=[pd.read_csv(p/name,float_precision='round_trip') for p in (T,out)]
            pd.testing.assert_frame_equal(orig,new,rtol=1e-10,atol=1e-10,check_exact=False)
        check['recomputed_tables']=names+['T10_weights.csv','validation.csv']
    primary=pd.read_csv(T/'T12_primary20.csv')
    assert len(primary)==20 and set(primary.rival)=={f'E{j}' for j in CFG['principals']}
    check['positive_primary']=int((primary.gain_bp>0).sum())
    check['favorable_primary']=int((primary.decision=='favorable').sum())
    check['joint_superiority']=check['positive_primary']==check['favorable_primary']==20
    check['frozen_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(F.glob('*.json'))}
    check['status']='verified'
    save_json(A/'verification.json',check)
    print('Archive, calendar, causality, estimates and tables verified',check['test'])
if __name__=='__main__': main()
