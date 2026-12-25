"""Score the frozen E19 on the E18 calendars. Refit on development only for verification."""
from engine import ROOT, C, loss, save_json, load_json
from e19.lock import HOME, DEV, verify
from e19.model import predict, cell
from e19.independent import RIVALS, MODELS, check
from e18.independent import WINDOWS, _calendar
from e18.run import means, LABELS
from e19.data import build, _sources
from download import CACHE, sha
from pathlib import Path
import argparse
import time
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from scipy.stats import norm
import numpy as np
import pandas as pd
import infer

OUT = HOME/'results'
POST = HOME/'inputs'
NAMES = LABELS+['HAR logarítmico estacional con datos intradía']


def fetch_zip(pair):
    key, digest=pair
    interval='daily' if len(key)>7 else 'monthly'
    name=f'BTCUSDT-5m-{key}.zip'
    path=CACHE/name
    if not path.exists():
        for k in range(4):
            try:
                with urlopen('https://data.binance.vision/data/spot/'+interval+'/klines/BTCUSDT/5m/'+name,
                             timeout=50) as src:
                    data=src.read()
                import hashlib
                if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
                path.write_bytes(data)
                break
            except OSError:
                if k==3:raise
                time.sleep(2**k)
    if sha(path)!=digest:raise ValueError('Revised or damaged input: '+name)


def input_data(prices=False, publish=False):
    d=pd.read_parquet(DEV)
    if prices:
        CACHE.mkdir(exist_ok=True,parents=True)
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(fetch_zip, _sources(False)))
        raw=build(False)
        pd.testing.assert_frame_equal(d,raw.iloc[:len(d)],check_exact=True)
        if publish:
            POST.mkdir(parents=True,exist_ok=True)
            for i,start in enumerate(range(len(d),len(raw),2000)):
                raw.iloc[start:start+2000].to_parquet(POST/f'bars_{i}.parquet',compression='zstd',compression_level=9)
    result=pd.concat([d]+[pd.read_parquet(f) for f in sorted(POST.glob('bars_*.parquet'))])
    assert len(result)==len(d)+42+365*6+358*6
    if prices:pd.testing.assert_frame_equal(raw,result,check_exact=True)
    assert result.index.is_monotonic_increasing and result.index.is_unique
    return result


def forecast(d,params,out):
    prefix=[]
    rows=[]
    controls=[]
    for part in WINDOWS:
        t=_calendar(part)
        y=-d.loc[t,'r'].to_numpy()
        raw,v=predict(d,t,params['models'])
        for i in (0,len(t)//2,len(t)-1):
            cut=t[i]
            perturbed=d.loc[:cut].copy()
            perturbed.iloc[-1,:]=1.e8
            previous,_=predict(perturbed,t[:i+1],params['models'])
            err=float(abs(previous-raw[:i+1]).max())
            assert err<1.e-8
            prefix.append(dict(sample=part,origin=str(cut),max_change_bp=err))
        signal=np.sqrt(d.rv.rolling(6).mean()).shift().loc[t].to_numpy()
        regimes=np.array(['low','middle','high'])[np.digitize(signal,load_json(ROOT/'e17/freeze.json')['cuts'])]
        f=pd.DataFrame(dict(origin=t.repeat(2),target=(t+pd.Timedelta('4h')).repeat(2),
                model='E19',level=np.tile(C,len(t)),split=part,status='ok',
                loss_bp=y.repeat(2),var_raw_bp=raw.ravel(),var_bp=v.ravel(),
                pinball_bp=loss(y,v).ravel(),hit=(y[:,None]>v).ravel(),
                crossing=(raw[:,0]>raw[:,1]).repeat(2),regime=regimes.repeat(2),
                time_cell=cell(t).repeat(2)))
        rows.append(f)
        control=pd.DataFrame(dict(origin=t.repeat(2),level=f.level,split=part))
        for label,models in params['controls'].items():
            unord,ctrl=predict(d,t,models)
            control[label+'_raw_bp']=unord.ravel()
            control[label+'_bp']=ctrl.ravel()
        controls.append(control)
    pd.concat(rows,ignore_index=True).to_parquet(out/'forecasts.parquet',index=False,
        compression='zstd',compression_level=9)
    pd.concat(controls,ignore_index=True).to_parquet(out/'controls.parquet',index=False,
        compression='zstd',compression_level=9)
    pd.DataFrame(prefix).to_csv(out/'prefix.csv',index=False)


def compare(g,s,draws,part,c,rival):
    j=MODELS.index(rival)
    d=s[:,j]-s[:,-1]
    dm,p2,p,stat=infer._dm(g,d)
    assert stat=='ok'
    row=dict(sample=part,level=c,rival=rival,n=len(g),rival_bp=s[:,j].mean(),
             E19_bp=s[:,-1].mean(),gain_bp=d.mean(),gain_pct=100*d.mean()/s[:,j].mean(),
             dm=dm,p_one=p,p_two=p2,p_reverse=norm.cdf(dm))
    for block,boot in draws.items():
        suffix='' if block==42 else '_'+str(block)
        diff=boot[:,j]-boot[:,-1]
        for unit,arr in [('bp',diff),('pct',100*diff/boot[:,j])]:
            row['ci_low_'+unit+suffix],row['ci_high_'+unit+suffix]=np.quantile(arr,[.025,.975])
    return row


def test_family(rows):
    frame=pd.DataFrame(rows)
    assert len(frame)==6
    for dest,p in [('holm6','p_one'),('holm6_two','p_two'),('holm6_reverse','p_reverse')]:
        frame[dest]=infer._holm(frame[p])
    subset=frame[frame.rival!='E18']
    h4=dict(zip(zip(subset.level,subset.rival),infer._holm(subset.p_one)))
    source={.95:'E17',.99:'E16-EQ'}
    frame['holm4']=[h4[a.level,source[a.level] if a.rival=='E18' else a.rival] for a in frame.itertuples()]
    frame['favorable']=(frame.holm6<=.05)&(frame.gain_bp>0)
    frame['adverse']=(frame.holm6_reverse<=.05)&(frame.gain_bp<0)
    return frame


def evaluate(out):
    f19=pd.read_parquet(out/'forecasts.parquet')
    ctrl=pd.read_parquet(out/'controls.parquet')
    f18=pd.read_parquet(ROOT/'e18/results/forecasts.parquet')
    assert ctrl.origin.equals(f19.origin) and ctrl.level.equals(f19.level) and ctrl.split.equals(f19.split)
    ranks,tests,pairs,ablation,groups=[],[],[],[],[]
    for part in WINDOWS:
        t=_calendar(part)
        n=len(t)
        g=infer._grid(t)
        f17=pd.read_parquet(ROOT/'e17/results'/f'{part}_panel.parquet')
        q19=f19.loc[f19.split==part]
        q18=f18.loc[f18.split==part]
        control=ctrl.loc[ctrl.split==part]
        y=q19.loss_bp.to_numpy()[::2]
        assert pd.DatetimeIndex(q19.origin).equals(t.repeat(2))
        assert np.array_equal(y,f17.loss_bp.to_numpy()[::38])
        assert np.array_equal(y,q18.loss_bp.to_numpy()[::2])
        assert np.array_equal(q19.regime.to_numpy()[::2],f17.regime.to_numpy()[::38])
        def stack(key):
            return np.concatenate([a[key].to_numpy().reshape(n,-1,2) for a in [f17,q18,q19]],axis=1)
        raw=stack('var_raw_bp')
        q=stack('var_bp')
        assert np.array_equal(np.sort(raw,axis=2),q)
        scores=loss(y,q)
        assert np.array_equal(scores,stack('pinball_bp'))
        tags=q19.regime.to_numpy()[::2]
        masks=[('regime',tag,tags==tag) for tag in ('low','middle','high')]
        masks.extend(('day',name,mask) for name,mask in [
            ('weekday', t.dayofweek<5),('saturday',t.dayofweek==5),('sunday',t.dayofweek==6)])
        masks.extend(('hour',str(hour),t.hour==hour) for hour in range(0,24,4))
        if part=='historical':masks.extend(('year',str(yr),t.year==yr) for yr in (2025,2026))
        family=[]
        for k,c in enumerate(C):
            s=scores[:,:,k]
            mu=means(s)
            draws={h:infer._bootstrap(g,s,h) for h in infer.BLOCKS}
            sets=infer._mcs(s,draws[42])
            assert len(sets)==21 and all(a['status']=='ok' for a in sets.values())
            for j in np.argsort(mu,kind='stable'):
                info=dict(sample=part,level=c,model=MODELS[j],n=n)
                cal=infer._coverage(g,y,q[:,j,k],c)
                tests.append(dict(**info,**cal))
                ranks.append(dict(**info,name=NAMES[j],rank=int(1+(mu<mu[j]).sum()),pinball_bp=mu[j],
                    exceptions=cal['exceptions'],rate=cal['rate'],expected=cal['expected'],
                    mean_var_bp=cal['mean_var_bp'],QSS=1-mu[j]/mu[0],gain_E0_pct=100*(1-mu[j]/mu[0]),
                    error_pp=100*(cal['rate']-(1-c)),crossings=(raw[:,j,0]>raw[:,j,1]).sum(),**sets[j]))
            for rival in RIVALS:
                family.append(compare(g,s,draws,part,c,rival))
            for label in ['E19','no_season','HAR_only','no_damping']:
                v=raw[:,-1] if label=='E19' else control[label+'_raw_bp'].to_numpy().reshape(n,2)
                pred=np.sort(v,axis=1)
                if label!='E19':assert np.array_equal(pred.ravel(),control[label+'_bp'])
                score=loss(y,pred)[:,k].mean()
                ablation.append(dict(sample=part,level=c,variant=label,n=n,pinball_bp=score,
                    penalty_vs_E19_bp=score-s[:,-1].mean(),gain_E19_over_variant_pct=100*(1-s[:,-1].mean()/score),
                    exceptions=(y>pred[:,k]).sum(),crossings=(v[:,0]>v[:,1]).sum()))
            for kind,label,mask in masks:
                if not mask.any():continue
                z=means(s[mask])
                groups.append(dict(sample=part,level=c,group=kind,segment=label,n=mask.sum(),
                   rank=int(1+(z<z[-1]).sum()),E19_bp=z[-1],E18_bp=z[-2],
                   gain_E18_pct=100*(1-z[-1]/z[-2]),gain_E17_pct=100*(1-z[-1]/z[-3]),
                   gain_EQ_pct=100*(1-z[-1]/z[-4]),exceptions=(y[mask]>q[mask,-1,k]).sum()))
        pairs.append(test_family(family))
    for name,data in [('ranking',ranks),('coverage',tests),('ablation',ablation),('subgroups',groups)]:
        pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
    table=pd.concat(pairs,ignore_index=True)
    table.to_csv(out/'pairs.csv',index=False)
    audit=check(out)
    save_json(out/'verification.json',audit)
    print(table[['sample','level','rival','gain_pct','p_one','holm6','holm6_two','holm4','favorable']].to_string(index=False))


def compute(out,prices=False,publish=False):
    params=verify()
    d=input_data(prices,publish)
    out.mkdir(parents=True,exist_ok=True)
    forecast(d,params,out)
    evaluate(out)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'.local/e19')
    parser.add_argument('--from-prices',action='store_true')
    a=parser.parse_args()
    dest=a.out.resolve()
    assert dest!=OUT.resolve()
    compute(dest,a.from_prices)
    from e19.plot import render
    render(dest)
    for f in sorted(OUT.glob('*.csv')):
        pd.testing.assert_frame_equal(pd.read_csv(dest/f.name),pd.read_csv(f),rtol=1e-8,atol=1e-9)
    for f in sorted(OUT.glob('*.parquet')):
        pd.testing.assert_frame_equal(pd.read_parquet(dest/f.name),pd.read_parquet(f),rtol=1e-9,atol=1e-9)
    print('E19 verified.')


if __name__=='__main__':main()
