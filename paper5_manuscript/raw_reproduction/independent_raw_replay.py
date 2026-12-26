#!/usr/bin/env python3
"""Independent historical reproduction: hashed raw ZIP -> four-hour observables ->
unchanged frozen models -> comparison with sealed historical forecasts and metrics.
Does not import model implementations or optimizers; no fitting, tuning, bootstrap,
simulation, new origins, prospective forecasting, or writes to existing artifacts.
All calculations are transient verification of previously archived outputs.

Run from the repository root after retrieving all original ZIPs:
python paper5_manuscript/raw_reproduction/independent_raw_replay.py --repo . \
    --cache /path/to/raw --manifest paper5_manuscript/RAW_ARCHIVE_MANIFEST.csv \
    --output /tmp/paper5_raw_reproduction.json
"""
import argparse, csv, gzip, hashlib, json, math, platform, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from scipy.special import expit, logit
from scipy.stats import genpareto

C=np.array([.95,.99])
COLS=['r','rv','rv12','rv6','rv3','r12','r6','neg','bpv','maxsq','abs5']
ATOL_BAR=1e-9
RTOL_BAR=1e-12
ATOL_Q=1e-8
RTOL_Q=1e-11
ROOT_HASHES={
'e19/development.parquet':'9c525758caae7fd09c128b40b1aa7081af1b69ded0b2bd1c4b519dfc5dbc010a',
'e19/inputs/bars_0.parquet':'1cc42761edf51d04856a4568b5970825921647613c562e5e41271768c40421cc',
'e19/inputs/bars_1.parquet':'4f48b68fd8ea7aea2edeb7951cee17f3f5ffa6462c175637bc39048446298f72',
'e19/inputs/bars_2.parquet':'b13b48c2ae56422ba55c24a6d8fdc2f09d6737dc7b29f75755fe2dead98e9e57',
'e19/freeze.json':'b815d0cd4c27244c3b56b44ef1f4c92208f81dad543dea32a88859763ff9a6c9',
'e20/freeze.json':'d4b9a056998b62c3d447b2517efd8d38c0adc8734708a5a9d6d41c1e542ffb39',
'e17/freeze.json':'8639286e3d5cc28caee20baabd7601f20df08ccd99b84e8f097dc0086a51a70e',
'e22_1/final_development_parameters.json.gz':'80a23fbb8cd7a5f84e4b21eeedfa6b6361e8ae926c342a77bb92a6c288b22a67',
'e22_1/benchmark_factors.csv':'a35ca12208ccafa149a08ef20ebc33605a6a007300b39cc0189b4638863ba226',
'e19/results/forecasts.parquet':'343fb85cb2f78b523d33cfa898de56ba166fd1fd3ce1c45eb5c662bf42eba712',
'e20/results/forecasts.parquet':'1f820c870d64e56f6f437cd9570a686ccee25451bd26206bdf66f06e2e1eb98d',
'e21/results/forecasts.parquet':'bd4f180e9263ae050c5be8f1ef92f631105de101b4553bbdbd98e64d09d049bb',
'e22_2/forecasts_primary.parquet':'511804c3016a69b481460087b807c2e61ffb97c0070481436f6816cc77686772',
'e22_2/forecasts_sensitivity.parquet':'bc9e9fb05134f7c2d1ba8a4aa9dffae66f326ecfb6df02acb3fff81fd0438556',
'e22_validation/pilot_differences.parquet':'324699ace2e53b77194d6ce40638a3750e61e78e75af2543b9cdd4442c54ffa3',
'e22_2/metrics.csv':'e3e637fed1b2673231c7fb55ad6adf41ad5e6cc9677aba69aa6b1a603ba63bf1',
'e22_2/pot_calibration.csv':'039d9ec1bb4d97055c9c10fe881183cac24594c6aaf57e414744ba1b6ff0b429'}
EXPECTED_DATES=[f'{y}-{m:02d}' for y in range(2023,2027) for m in range(1,12 if y==2026 else 13)]+[f'2026-12-{i:02d}' for i in range(1,25)]

def sha(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def diff(a,b,atol=ATOL_Q,rtol=RTOL_Q):
    a,b=np.asarray(a),np.asarray(b)
    assert a.shape==b.shape
    np.testing.assert_allclose(a,b,atol=atol,rtol=rtol)
    return dict(n=int(a.size),bit_equal=int(np.equal(a,b).sum()),max_abs=float(np.max(np.abs(a-b))),max_rel=float(np.max(np.abs(a-b)/np.maximum(np.abs(b),1e-10))))

def read_originals(manifest,cache):
    with manifest.open(newline='',encoding='utf-8') as f: records=list(csv.DictReader(f))
    assert [r['date'] for r in records]==EXPECTED_DATES
    close=[]; raw_rows=0; bad_count=0; per_file=[]
    for r in records:
        key=r['date']; f=cache/f'BTCUSDT-5m-{key}.zip'
        assert f.stat().st_size==int(r['bytes']) and sha(f)==r['sha256'],f
        with zipfile.ZipFile(f) as z:
            names=z.namelist()
            assert len(names)==1 and names[0].endswith('.csv')
            with z.open(names[0]) as stream: a=pd.read_csv(stream,header=None)
        assert a.shape[1]==12 and len(a)>0
        assert pd.api.types.is_integer_dtype(a[0]) and pd.api.types.is_integer_dtype(a[6])
        unit='ms' if key<'2025-01' else 'us'
        tick=300_000 if unit=='ms' else 300_000_000
        idx=pd.DatetimeIndex(pd.to_datetime(a[0],unit=unit,utc=True),name='origin')
        assert idx.is_unique and idx.is_monotonic_increasing and idx.equals(idx.floor('5min'))
        assert (idx.strftime('%Y-%m' if len(key)==7 else '%Y-%m-%d')==key).all()
        op,hi,lo,cl,vol,tr=(a[k].to_numpy(float) for k in (1,2,3,4,5,8))
        bad=(~np.isfinite(np.column_stack([op,hi,lo,cl,vol,tr])).all(1)|(lo<=0)|(vol<0)|(tr<0)|(hi<np.maximum(op,cl))|(lo>np.minimum(op,cl))|(a[6].to_numpy()-a[0].to_numpy()!=tick-1))
        raw_rows+=len(a);bad_count+=int(bad.sum())
        per_file.append(dict(date=key,rows=len(a),timestamp_unit=unit,invalid=int(bad.sum()),sha256=r['sha256']))
        close.append(pd.Series(np.where(bad,np.nan,cl),index=idx))
    observed=pd.concat(close);assert observed.index.is_unique and observed.index.is_monotonic_increasing
    grid=pd.date_range('2023-01-01','2026-12-25',freq='5min',inclusive='left',tz='UTC',name='origin')
    missing=grid.difference(observed.index)
    x=observed.reindex(grid).to_numpy()
    # Compute the historical target and observable values with direct array operations.
    with np.errstate(invalid='ignore',divide='ignore'):
        rets=np.r_[np.nan,1e4*np.log(x[1:]/x[:-1])].reshape(-1,48)
        ends=x[47::48]; total=np.r_[np.nan,1e4*np.log(ends[1:]/ends[:-1])]
    sq=rets**2; absolute=np.abs(rets)
    # math.fsum is an independent compensated sum for realized variance.
    rv=np.array([math.fsum(row) if np.isfinite(row).all() else np.nan for row in sq])
    idx=grid[::48]
    data=pd.DataFrame(dict(r=total,rv=rv,rv12=sq[:,-12:].sum(1),rv6=sq[:,-6:].sum(1),rv3=sq[:,-3:].sum(1),
        r12=rets[:,-12:].sum(1),r6=rets[:,-6:].sum(1),neg=np.minimum(rets,0).__pow__(2).sum(1),
        bpv=(np.pi/2)*(48/47)*(absolute[:,1:]*absolute[:,:-1]).sum(1),maxsq=sq.max(1),abs5=absolute.sum(1)),index=idx)
    begin=pd.Timestamp('2023-01-29',tz='UTC'); lo=pd.Timestamp('2023-03-17',tz='UTC'); hi=pd.Timestamp('2023-04-22',tz='UTC')
    keep=(idx>=begin)&((idx<lo)|(idx>=hi))
    d=data.loc[keep].copy()
    assert len(d)==8340 and np.isfinite(d).all().all() and d.rv.gt(0).all()
    missing_days=missing.strftime('%Y-%m-%d').value_counts().sort_index()
    quality=dict(files=len(records),rows_in_archives=raw_rows,calendar_5m_slots=len(grid),missing_5m_slots=len(missing),
        missing_by_utc_day={k:int(v) for k,v in missing_days.items()},invalid_5m_rows=bad_count,
        raw_4h_calendar_bars=len(data),warmup_excluded=int((idx<begin).sum()),
        gap_excluded=int(((idx>=lo)&(idx<hi)).sum()),retained_bars=len(d),per_archive=per_file)
    return d,quality

def scales(d,m):
    cell=6*np.maximum(d.index.dayofweek.to_numpy()-4,0)+d.index.hour.to_numpy()//4
    v=.5*np.log(np.maximum(d[['rv','rv12','rv6']].to_numpy(),1e-8))
    season=m['spec'][1]*np.asarray(m['profile'])[cell]
    z=v-season
    n=len(d); A=np.full((n,len(m['beta'])),np.nan)
    for i in range(42,n):
        if d.index[i]-d.index[i-42]!=pd.Timedelta(hours=168): continue
        row=[1.,*(z[i-j:i,0].mean() for j in (1,6,42))]
        if m['spec'][0]=='HF':
            q=d.iloc[i-1]
            row.extend((z[i-1,1],z[i-1,2],q.neg/q.rv-.5,q.r/np.sqrt(q.rv),np.clip(1-q.bpv/q.rv,0,1)))
        A[i]=row
    return np.exp(m['center']+m['spec'][2]*(A@np.asarray(m['beta'])-m['center'])+season[:,0])

def pinball(y,q):
    return (y[:,None]-q)*(C-(y[:,None]<q))

def quantile_pot(s,p,tail,body):
    p=np.broadcast_to(p,s.shape)
    qq=np.empty((len(s),2)); flags=np.empty_like(qq,dtype=bool)
    for j,c in enumerate(C):
        select=c<=1-p; flags[:,j]=select
        q=np.empty(len(s))
        q[select]=np.quantile(body,c/(1-p[select]),method='linear')
        l=np.log(p[~select]/(1-c))
        q[~select]=tail['u']+tail['beta']*(l if tail['xi']==0 else np.expm1(tail['xi']*l)/tail['xi'])
        qq[:,j]=s*q
    return qq,flags

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--repo',type=Path,required=True);cli.add_argument('--cache',type=Path,required=True)
    cli.add_argument('--manifest',type=Path,required=True);cli.add_argument('--output',type=Path,required=True)
    cli.add_argument('--sensitivity',type=Path);cli.add_argument('--pilot',type=Path)
    a=cli.parse_args(); R=a.repo
    def path(key):
        if key=='e22_2/forecasts_sensitivity.parquet' and a.sensitivity: return a.sensitivity
        if key=='e22_validation/pilot_differences.parquet' and a.pilot: return a.pilot
        return R/key
    hashes={}
    for k,v in ROOT_HASHES.items():
        observed=sha(path(k)); assert observed==v,(k,observed,v); hashes[k]=observed
    d,quality=read_originals(a.manifest,a.cache)
    dev=pd.read_parquet(path('e19/development.parquet'))
    ref=pd.concat([dev]+[pd.read_parquet(path(f'e19/inputs/bars_{i}.parquet')) for i in range(3)])
    assert ref.index.equals(d.index) and list(ref)==list(d)==COLS
    bar_checks={col:diff(d[col],ref[col],ATOL_BAR,RTOL_BAR) for col in COLS}
    print('BARS',len(d),'ROWS=',quality['rows_in_archives'],'max error',max(x['max_abs'] for x in bar_checks.values()),flush=True)
    hold=d.index>=pd.Timestamp('2024-12-25',tz='UTC'); h=d.index[hold]
    assert len(dev)==3960 and len(h)==4380 and h.equals(pd.date_range(h[0],periods=4380,freq='4h'))
    S=pd.read_parquet(path('e22_2/forecasts_sensitivity.parquet'))
    P=pd.read_parquet(path('e22_validation/pilot_differences.parquet'))
    t=pd.DatetimeIndex(S.origin); ix=h.get_indexer(t)
    expected=t[(t>=pd.Timestamp('2025-01-01',tz='UTC'))]
    assert len(t)==4254 and len(expected)==4254 and (ix>=0).all() and t.is_unique and t.is_monotonic_increasing
    # Independently specify the historical score segments, including both omitted week-end buffers.
    target_index=pd.date_range('2025-01-01','2025-12-25',freq='4h',inclusive='left',tz='UTC').append([
        pd.date_range('2026-01-01','2026-08-25',freq='4h',inclusive='left',tz='UTC'),
        pd.date_range('2026-09-01','2026-12-01',freq='4h',inclusive='left',tz='UTC'),
        pd.date_range('2026-12-01','2026-12-25',freq='4h',inclusive='left',tz='UTC')])
    # Same calendar but 2026 Aug period actually ends at Aug 25; extension starts Sep 1.
    assert target_index.equals(t), (len(target_index),len(t),target_index.difference(t)[:5],t.difference(target_index)[:5])
    yfull=-d.r.to_numpy()[hold]; y=yfull[ix]
    loss_checks={"sensitivity":diff(y,S.loss_bp.to_numpy(),atol=1e-10,rtol=1e-12),"pilot":diff(y,P.loss_bp.to_numpy(),atol=1e-10,rtol=1e-12)}
    assert t.equals(pd.DatetimeIndex(P.origin))
    groups=np.repeat(['historical','extension','december'],[3564,546,144])
    assert np.array_equal(groups,S.split)
    cut=json.loads(path('e17/freeze.json').read_text())['cuts']
    # Prior six RVs only; no use of the target bar in regime assignment.
    sig=np.sqrt(np.array([d.rv.iloc[i-6:i].mean() for i in d.index.get_indexer(t)]))
    regime=np.array(['low','middle','high'])[np.digitize(sig,cut)]
    np.testing.assert_array_equal(regime,S.regime)
    e19=json.loads(path('e19/freeze.json').read_text())['models']
    e20=json.loads(path('e20/freeze.json').read_text())
    s19=np.column_stack([scales(d,m)[hold] for m in e19])
    fixed=np.array([m['tq'][j] if m['spec'][3]=='t' else m['empirical'][j] if m['spec'][3]=='empirical' else .5*(m['tq'][j]+m['empirical'][j]) for j,m in enumerate(e19)])
    raw19=s19*fixed
    s20=np.column_stack([scales(d,m)[hold] for m in e20['scale_models']])
    tails=e20['tails']
    raw20=np.zeros_like(s20);raw21=np.zeros_like(s20)
    for k,tail in enumerate(tails):
        u,xi,beta,dq,lev=(tail[j] for j in ('u','xi','beta','delta','level'))
        _,half,gain,w=tail['spec']; x=0.; state21=0.
        # Frozen formula for the tail quantile, not fitted.
        v=np.log(tail['p']/(1-lev)); dcalc=beta*(v if xi==0 else np.expm1(xi*v)/xi)
        assert abs(dcalc-dq)<1e-12
        for i,(l,s) in enumerate(zip(yfull,s20[:,k])):
            mult=math.exp(x); q=s*(u+dq*mult); raw20[i,k]=q
            excess=l/s-u; local_beta=beta*mult
            innovation=0. if excess<=0 else (1. if 1+xi*excess/local_beta<=0 else 2*genpareto.cdf(excess,xi,scale=local_beta)-1)
            x=float(np.clip(2**(-1/half)*x+gain*(float(l>q)-(1-lev)+w*innovation),-.70,.70))
            r=s*(u+dcalc*(math.exp(state21) if k==1 else 1.));raw21[i,k]=r
            if k==1:state21=float(np.clip(2**(-1/6)*state21+.30*(float(l>r)-.01),-.70,.70))
    replays={}; rivals={}
    for label,raw in zip(('E19','E20','E21'),(raw19,raw20,raw21)):
        f=pd.read_parquet(path(f'{label.lower()}/results/forecasts.parquet'))
        q=np.sort(raw[ix],axis=1);rivals[label]=q
        assert pd.DatetimeIndex(f.origin).equals(t.repeat(2)) and np.array_equal(f.level.to_numpy(),np.tile(C,len(t)))
        loss_checks[label]=diff(y.repeat(2),f.loss_bp.to_numpy(),atol=1e-10,rtol=1e-12)
        np.testing.assert_array_equal((y[:,None]>q).ravel(),f.hit.to_numpy())
        np.testing.assert_array_equal((raw[ix,0]>raw[ix,1]).repeat(2),f.crossing.to_numpy())
        replays[label]={'raw_var':diff(raw[ix].ravel(),f.var_raw_bp.to_numpy()),'ordered_var':diff(q.ravel(),f.var_bp.to_numpy()),'pinball':diff(pinball(y,q).ravel(),f.pinball_bp.to_numpy()),'hit_count':(y[:,None]>q).sum(0).tolist(),'pinball_mean_bp':pinball(y,q).mean(0).tolist()}
        print(label,replays[label]['ordered_var']['max_abs'],replays[label]['pinball_mean_bp'],flush=True)
    ratio=pd.read_csv(path('e22_1/benchmark_factors.csv')).query("fold=='final'").sort_values('level').multiplier.to_numpy()
    b2_raw=rivals['E19']*ratio; b2=np.sort(b2_raw,axis=1)
    frozen=json.load(gzip.open(path('e22_1/final_development_parameters.json.gz'),'rt'))
    metric=pd.read_csv(path('e22_2/metrics.csv'));cal=pd.read_csv(path('e22_2/pot_calibration.csv'))
    metric_errors=[];cal_errors=[]; all_scores={}; comparisons={}; replay_panels={}
    for label in ('primary','sensitivity'):
        params=frozen[label];tail=params['tail'];m=params['scale'];body=np.asarray(params['body'])
        scale=scales(d,m);sd=scale[:len(dev)]; ok=np.isfinite(sd)
        assert ok.sum()==tail['n']==3876
        z=-d.r.to_numpy()[:len(dev)][ok]/sd[ok]
        threshold=np.quantile(z,.9); assert abs(threshold-tail['u'])<1e-10 and int((z>threshold).sum())==tail['excess']
        empirical=np.sort(z[z<=threshold]); empirical=np.r_[empirical,threshold] if empirical[-1]!=threshold else empirical
        body_diff=diff(empirical,body,atol=1e-10,rtol=1e-12)
        sh=scale[hold]; zz=yfull/sh; hit=zz>tail['u']; state=0.;p=np.empty(len(sh))
        dyn=params['dynamics']; assert dyn['frequency_eta']==.30 and dyn['frequency_h']==6 and dyn['severity_eta']==0
        for i,ob in enumerate(hit):
            p[i]=tail['p0'] if state==0 else expit(logit(tail['p0'])+state)
            state=float(np.clip(2**(-1/6)*state+.30*(ob-p[i]),-1.5,1.5))
        q0,flag0=quantile_pot(sh,tail['p0'],tail,body);q1,flag1=quantile_pot(sh,p,tail,body)
        f=pd.read_parquet(path(f'e22_2/forecasts_{label}.parquet'))
        assert pd.DatetimeIndex(f.origin).equals(t);loss_checks[label]=diff(y,f.loss_bp.to_numpy(),atol=1e-10,rtol=1e-12)
        np.testing.assert_array_equal(regime,f.regime)
        Q={'A00':q0[ix],'A10':q1[ix],'B0':sh[ix,None]*np.asarray(m['empirical']),'B1':sh[ix,None]*np.asarray(m['tq']),'B2':b2,**rivals}
        checks={'scale':diff(sh[ix],f.scale_bp),'p_dynamic':diff(p[ix],f.p_dynamic,atol=1e-12,rtol=1e-12),'body':body_diff}
        for mod in ('A00','A10','B0','B1','B2'):
            checks[mod]=diff(Q[mod],f[[f'{mod}_q95',f'{mod}_q99']].to_numpy())
        np.testing.assert_array_equal(flag1[ix],f[['A10_body95','A10_body99']].to_numpy());np.testing.assert_array_equal(hit[ix],f.threshold_hit)
        np.testing.assert_array_equal(groups,f.split)
        all_scores[label]={m0:pinball(y,q) for m0,q in Q.items()}
        sc=all_scores[label]
        # Recompute deterministic archived metrics; no confidence interval bootstrap or power simulation.
        masks={('all','pooled'):np.ones(len(y),bool),**{('split',g):groups==g for g in ('historical','extension','december')},**{('year',str(g)):t.year.to_numpy()==g for g in (2025,2026)},**{('regime',g):regime==g for g in ('low','middle','high')}}
        for row in metric.loc[metric.scale==label].itertuples(index=False):
            sel=masks[(row.group,str(row.segment))];j=0 if row.level==.95 else 1
            q=Q[row.model][:,j]; scores=sc[row.model][sel,j]; n=int(sel.sum())
            hits=int((y[sel]>q[sel]).sum()); assert n==row.n and hits==row.exceptions
            if row.model in ('A00','A10'):
                flag=flag0 if row.model=='A00' else flag1
                assert int(flag[ix,j][sel].sum())==row.body_count
            if row.model=='B2': assert int((b2_raw[sel,0]>b2_raw[sel,1]).sum())==row.B2_raw_crossings
            v=[scores.mean(),100*(scores.mean()-sc['A10'][sel,j].mean())/scores.mean(),n*(1-row.level),100*abs(hits/n-(1-row.level)),q[sel].mean()]
            w=[row.pinball_bp,row.A10_gain_pct,row.expected,row.abs_calibration_error_pp,row.mean_var_bp]
            metric_errors.append(diff(v,w)['max_abs'])
        for row in cal.loc[cal.scale==label].itertuples(index=False):
            sel=masks[(row.group,str(row.segment))];evt=hit[ix][sel]; pp=np.full(len(y),tail['p0'])[sel] if row.state=='static' else p[ix][sel]
            assert row.n==sel.sum() and row.hits==evt.sum()
            pit=genpareto.cdf(zz[ix][sel][evt]-tail['u'],tail['xi'],scale=tail['beta']).mean()
            v=[pp.sum(),np.mean((evt-pp)**2),-np.mean(np.log(np.where(evt,pp,1-pp))),pp.min(),pp.max(),pit]
            w=[row.expected,row.brier,row.logscore,row.p_min,row.p_max,row.pit_mean]
            cal_errors.append(diff(v,w)['max_abs'])
        pooled={k:{'pinball_mean_bp':val.mean(0).tolist(),'hits':(y[:,None]>Q[k]).sum(0).tolist()} for k,val in sc.items()}
        replay_panels[label]={'checks':checks,'pooled':pooled,'threshold_hits':int(hit[ix].sum())}
        print(label,'dynamic',pooled['A10'],'max error',max(x['max_abs'] for x in checks.values()),flush=True)
        if label=='sensitivity':
            for k in (95,99):
                j=0 if k==95 else 1
                diff(sc['A10'][:,j],P[f'A10_pinball{k}'].to_numpy())
                for rival in ('E19','E20','E21'):
                    dloss=sc[rival][:,j]-sc['A10'][:,j]
                    comparisons[f'{rival}_{k}']=dict(**diff(dloss,P[f'{rival}_{k}']),mean_gain_bp=float(dloss.mean()),relative_gain_pct=float(100*dloss.mean()/sc[rival][:,j].mean()))
    result=dict(status='PASS',scope='historical deterministic audit from original raw ZIPs; no fit, simulation, new origins, or overwrite',
        software=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scipy=scipy.__version__),
        manifest_sha256=sha(a.manifest),verified_input_sha256=hashes,quality=quality,bar_checks=bar_checks,
        development_bars=len(dev),continuous_replay_bars=len(h),scored_origins=len(t),unscored_bars=len(h)-len(t),
        target_loss_checks=loss_checks,exact_target_losses=all(x["bit_equal"]==x["n"] for x in loss_checks.values()),calendar_match=True,regime_match=True,
        rivals=replays,candidate_panels=replay_panels,metrics_rows=len(metric_errors),metrics_max_error=float(max(metric_errors)),
        threshold_calibration_rows=len(cal_errors),threshold_calibration_max_error=float(max(cal_errors)),differentials=comparisons,
        fitting_calls=0,simulation_calls=0,new_forecast_origins=0)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print('PASS deterministic independent reproduction:',len(metric_errors),'metrics rows;',len(cal_errors),'calibration rows; 6 paired differences',flush=True)

if __name__=='__main__':main()
