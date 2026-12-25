"""Score the E20 rule, including unscored bars in the causal state recursion."""
from engine import ROOT, C, loss, save_json, load_json
from e20.lock import HOME, verify
from e20.model import predict
from e20.independent import RIVALS, MODELS, check
from e19.model import cell, quantiles
from e19.run import NAMES as OLD_NAMES, input_data
from e18.independent import WINDOWS, _calendar
from e18.run import means
from pathlib import Path
import argparse
from scipy.stats import norm
import numpy as np
import pandas as pd
import infer

OUT=HOME/'results'
NAMES=OLD_NAMES+['E19 con POT y calibración dinámica de la escala de los excesos']
CONTROLS=['static','hits_only','severity_only']


def archive(df,path):
    df.to_parquet(path,index=False,compression='zstd',compression_level=9)


def forecast(d,params,out):
    prefix=[]
    rows=[]
    controls=[]
    trace=predict(d,params)
    fields=['origin','level','scale_bp','z','state','beta_t','above_threshold','outside_support']
    archive(trace[fields],out/'states.parquet')
    f19=pd.read_parquet(ROOT/'e19/results/forecasts.parquet')
    for part in WINDOWS:
        t=_calendar(part)
        y=-d.loc[t,'r'].to_numpy()
        temp=trace.loc[trace.origin.isin(t)]
        assert t.repeat(2).equals(pd.DatetimeIndex(temp.origin))
        raw=temp.var_raw_bp.to_numpy().reshape(-1,2)
        v=np.sort(raw,axis=1)
        for k,m in enumerate(params['scale_models']):
            check19=temp.scale_bp.to_numpy()[k::2]*quantiles(m,m['spec'][3])[k]
            np.testing.assert_allclose(check19,f19.loc[f19.split==part].var_raw_bp.to_numpy()[k::2],rtol=1.e-12)
        for i in (0,len(t)//2,len(t)-1):
            cut=t[i]
            perturbed=d.loc[:cut].copy()
            perturbed.iloc[-1,:]=1.e8
            previous=predict(perturbed,params)
            err=float(abs(previous.var_raw_bp.to_numpy()-trace.var_raw_bp.to_numpy()[:len(previous)]).max())
            assert err<1.e-8
            prefix.append(dict(sample=part,origin=str(cut),max_change_bp=err))
        signal=np.sqrt(d.rv.rolling(6).mean()).shift().loc[t].to_numpy()
        regimes=np.array(['low','middle','high'])[np.digitize(signal,load_json(ROOT/'e17/freeze.json')['cuts'])]
        f=pd.DataFrame(dict(origin=t.repeat(2),target=(t+pd.Timedelta('4h')).repeat(2),
                model='E20',level=np.tile(C,len(t)),split=part,status='ok',
                loss_bp=y.repeat(2),var_raw_bp=raw.ravel(),var_bp=v.ravel(),
                pinball_bp=loss(y,v).ravel(),hit=(y[:,None]>v).ravel(),
                crossing=(raw[:,0]>raw[:,1]).repeat(2),regime=regimes.repeat(2),
                time_cell=cell(t).repeat(2)))
        rows.append(f)
        control=pd.DataFrame(dict(origin=t.repeat(2),level=f.level,split=part))
        for label in CONTROLS:
            unord=temp[label+'_raw_bp'].to_numpy().reshape(-1,2)
            control[label+'_raw_bp']=unord.ravel()
            control[label+'_bp']=np.sort(unord,axis=1).ravel()
        controls.append(control)
    archive(pd.concat(rows,ignore_index=True),out/'forecasts.parquet')
    archive(pd.concat(controls,ignore_index=True),out/'controls.parquet')
    pd.DataFrame(prefix).to_csv(out/'prefix.csv',index=False)


def compare(g,s,draws,part,c,rival):
    j=MODELS.index(rival)
    d=s[:,j]-s[:,-1]
    dm,p2,p,stat=infer._dm(g,d)
    assert stat=='ok'
    row=dict(sample=part,level=c,rival=rival,n=len(g),rival_bp=s[:,j].mean(),
             E20_bp=s[:,-1].mean(),gain_bp=d.mean(),gain_pct=100*d.mean()/s[:,j].mean(),
             dm=dm,p_one=p,p_two=p2,p_reverse=norm.cdf(dm))
    for block,boot in draws.items():
        suffix='' if block==42 else '_'+str(block)
        diff=boot[:,j]-boot[:,-1]
        for unit,arr in [('bp',diff),('pct',100*diff/boot[:,j])]:
            row['ci_low_'+unit+suffix],row['ci_high_'+unit+suffix]=np.quantile(arr,[.025,.975])
    return row


def test_family(rows):
    frame=pd.DataFrame(rows)
    assert len(frame)==8
    for dest,p in [('holm8','p_one'),('holm8_two','p_two'),('holm8_reverse','p_reverse')]:
        frame[dest]=infer._holm(frame[p])
    subset=frame[frame.rival!='E18']
    h6=dict(zip(zip(subset.level,subset.rival),infer._holm(subset.p_one)))
    source={.95:'E17',.99:'E16-EQ'}
    frame['holm6']=[h6[a.level,source[a.level] if a.rival=='E18' else a.rival] for a in frame.itertuples()]
    frame['favorable']=(frame.holm8<=.05)&(frame.gain_bp>0)
    frame['adverse']=(frame.holm8_reverse<=.05)&(frame.gain_bp<0)
    return frame


def evaluate(out):
    f20=pd.read_parquet(out/'forecasts.parquet')
    ctrl=pd.read_parquet(out/'controls.parquet')
    f19=pd.read_parquet(ROOT/'e19/results/forecasts.parquet')
    f18=pd.read_parquet(ROOT/'e18/results/forecasts.parquet')
    assert ctrl.origin.equals(f20.origin) and ctrl.level.equals(f20.level) and ctrl.split.equals(f20.split)
    ranks,tests,pairs,ablation,groups=[],[],[],[],[]
    for part in WINDOWS:
        t=_calendar(part)
        n=len(t)
        g=infer._grid(t)
        f17=pd.read_parquet(ROOT/'e17/results'/f'{part}_panel.parquet')
        q20=f20.loc[f20.split==part]
        q19=f19.loc[f19.split==part]
        q18=f18.loc[f18.split==part]
        control=ctrl.loc[ctrl.split==part]
        y=q20.loss_bp.to_numpy()[::2]
        assert pd.DatetimeIndex(q20.origin).equals(t.repeat(2))
        assert np.array_equal(y,f17.loss_bp.to_numpy()[::38])
        assert np.array_equal(y,q19.loss_bp.to_numpy()[::2])
        assert np.array_equal(y,q18.loss_bp.to_numpy()[::2])
        assert np.array_equal(q20.regime.to_numpy()[::2],f17.regime.to_numpy()[::38])
        def stack(key):
            return np.concatenate([a[key].to_numpy().reshape(n,-1,2) for a in [f17,q18,q19,q20]],axis=1)
        raw=stack('var_raw_bp')
        q=stack('var_bp')
        assert np.array_equal(np.sort(raw,axis=2),q)
        scores=loss(y,q)
        assert np.array_equal(scores,stack('pinball_bp'))
        tags=q20.regime.to_numpy()[::2]
        masks=[('regime',tag,tags==tag) for tag in ('low','middle','high')]
        masks.extend(('day',name,mask) for name,mask in [
            ('weekday', t.dayofweek<5),('saturday',t.dayofweek==5),('sunday',t.dayofweek==6)])
        masks.extend(('hour',str(hour),t.hour==hour) for hour in range(0,24,4))
        if part=='historical':masks.extend(('year',str(yr),t.year==yr) for yr in (2025,2026))
        for kind in set(row[0] for row in masks):
            assert (np.sum([mask for key,_,mask in masks if key==kind],axis=0)==1).all()
        family=[]
        for k,c in enumerate(C):
            s=scores[:,:,k]
            mu=means(s)
            draws={h:infer._bootstrap(g,s,h) for h in infer.BLOCKS}
            sets=infer._mcs(s,draws[42])
            assert len(sets)==22 and all(a['status']=='ok' for a in sets.values())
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
            for label in ['E20','E19']+CONTROLS:
                v=raw[:,MODELS.index(label)] if label in MODELS else control[label+'_raw_bp'].to_numpy().reshape(n,2)
                pred=np.sort(v,axis=1)
                if label in CONTROLS:assert np.array_equal(pred.ravel(),control[label+'_bp'])
                score=loss(y,pred)[:,k].mean()
                ablation.append(dict(sample=part,level=c,variant=label,n=n,pinball_bp=score,
                    penalty_vs_E20_bp=score-s[:,-1].mean(),gain_E20_over_variant_pct=100*(1-s[:,-1].mean()/score),
                    exceptions=(y>pred[:,k]).sum(),crossings=(v[:,0]>v[:,1]).sum()))
            for kind,label,mask in masks:
                if not mask.any():continue
                z=means(s[mask])
                groups.append(dict(sample=part,level=c,group=kind,segment=label,n=mask.sum(),
                   rank=int(1+(z<z[-1]).sum()),E20_bp=z[-1],E19_bp=z[-2],E18_bp=z[-3],gain_E19_pct=100*(1-z[-1]/z[-2]),
                   gain_E18_pct=100*(1-z[-1]/z[-3]),gain_E17_pct=100*(1-z[-1]/z[-4]),
                   gain_EQ_pct=100*(1-z[-1]/z[-5]),exceptions=(y[mask]>q[mask,-1,k]).sum()))
        pairs.append(test_family(family))
    for name,data in [('ranking',ranks),('coverage',tests),('ablation',ablation),('subgroups',groups)]:
        pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
    table=pd.concat(pairs,ignore_index=True)
    table.to_csv(out/'pairs.csv',index=False)
    audit=check(out)
    save_json(out/'verification.json',audit)
    print(table[['sample','level','rival','gain_pct','p_one','holm8','holm8_two','holm6','favorable']].to_string(index=False))


def compute(out,prices=False):
    params=verify()
    d=input_data(prices)
    out.mkdir(parents=True,exist_ok=True)
    forecast(d,params,out)
    evaluate(out)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'.local/e20')
    parser.add_argument('--from-prices',action='store_true')
    a=parser.parse_args()
    dest=a.out.resolve()
    assert dest!=OUT.resolve()
    compute(dest,a.from_prices)
    from e20.plot import render
    render(dest)
    for f in sorted(OUT.glob('*.csv')):
        pd.testing.assert_frame_equal(pd.read_csv(dest/f.name),pd.read_csv(f),rtol=1e-8,atol=1e-9)
    for f in sorted(OUT.glob('*.parquet')):
        pd.testing.assert_frame_equal(pd.read_parquet(dest/f.name),pd.read_parquet(f),rtol=1e-9,atol=1e-9)
    print('E20 verified.')


if __name__=='__main__':main()
