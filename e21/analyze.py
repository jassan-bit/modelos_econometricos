"""E21 retrospective inference and mechanism checks on archived inputs."""
from pathlib import Path
import numpy as np
import pandas as pd
import json
import infer
from engine import C, ROOT
from e21.run import input_data
from e19.model import quantiles, scale
from e21.model import predict

OUT=ROOT/'e21/results'
def score(y,q,c):
    z=y-q
    return z*(c-(z<0))

def compare(t,y,q,r,c):
    g=infer._grid(t)
    a,b=score(y,q,c),score(y,r,c)
    d=b-a
    dm,p2,p,status=infer._dm(g,d)
    row=dict(n=len(t),pinball=a.mean(),rival_pinball=b.mean(),gain_bp=d.mean(),
             gain_pct=100*d.mean()/b.mean(),dm=dm if status=='ok' else np.nan,
             p_one=p if status=='ok' else np.nan,p_two=p2 if status=='ok' else np.nan,status=status)
    for h in infer.BLOCKS:
        boot=infer._bootstrap(g,np.column_stack([a,b]),h)
        diff=boot[:,1]-boot[:,0]
        row[f'ci_low_bp_{h}'],row[f'ci_high_bp_{h}']=np.quantile(diff,[.025,.975])
        row[f'ci_low_pct_{h}'],row[f'ci_high_pct_{h}']=np.quantile(100*diff/boot[:,1],[.025,.975])
    return row

def adjust(rows):
    f=pd.DataFrame(rows)
    for key in ['p_one','p_two']:
        f['holm_'+key]=infer._holm(f[key].fillna(1.))
    f['favorable']=(f.holm_p_one<=.05)&(f.gain_bp>0)&(f.status=='ok')
    return f

def main():
    f=pd.read_parquet(OUT/'forecasts.parquet')
    a19=pd.read_parquet(ROOT/'e19/results/forecasts.parquet')
    a20=pd.read_parquet(ROOT/'e20/results/forecasts.parquet')
    a18=pd.read_parquet(ROOT/'e18/results/forecasts.parquet')
    a17=pd.read_parquet(ROOT/'e17/results/decisions.parquet')
    ctrl=pd.read_parquet(ROOT/'e20/results/controls.parquet')
    val=pd.read_parquet(ROOT/'e19/validation.parquet')
    factors={}
    for c in C:
        v=val[val.level==c]; assert len(v)==2154
        q=v.var_raw_bp.to_numpy(); z=v.loss_bp.to_numpy()/q
        assert (q>0).all()
        order=np.argsort(z); z,q=z[order],q[order]
        a=float(z[np.searchsorted(np.cumsum(q),c*q.sum(),side='left')])
        assert a>0
        factors[str(c)]=a
    (OUT/'recalibration.json').write_text(json.dumps(factors,indent=2)+'\n')
    groups=[]; ablations=[]; pairs=[]; coverage=[]; rankings=[]; differ=[]; ratios=[]; coverage_comparisons=[]
    old=pd.read_csv(ROOT/'e20/results/ranking.csv')
    for part,n in [('historical',3564),('extension',546),('december',144)]:
        frames={}
        for name,df in [('E21',f),('E19',a19),('E20',a20),('E18',a18),('E17',a17),('controls',ctrl)]:
            frames[name]=df[df.split==part].sort_values(['origin','level']).reset_index(drop=True)
        if part!='december':
            frames['E16-EQ']=pd.read_parquet(ROOT/'e16/results'/f'{part}_equal_E16.parquet').sort_values(['origin','level']).reset_index(drop=True)
        base=frames['E21']; t=pd.DatetimeIndex(base.origin.iloc[::2]); g=infer._grid(t)
        y=base.loss_bp.to_numpy()[::2]; assert len(t)==n
        for name,z in frames.items():
            assert z.origin.equals(base.origin) and z.level.equals(base.level)
            if name!='controls': np.testing.assert_array_equal(z.loss_bp,base.loss_bp)
        raw={m:frames[m].var_raw_bp.to_numpy().reshape(n,2) for m in frames if m!='controls'}
        for name in ('static','hits_only','severity_only'):
            raw[name]=frames['controls'][name+'_raw_bp'].to_numpy().reshape(n,2)
        raw['E19_recalibrated']=raw['E19']*np.array(list(factors.values()))
        ordered={m:np.sort(q,axis=1) for m,q in raw.items()}
        for m in raw:
            if m not in frames: continue
            np.testing.assert_array_equal(ordered[m].ravel(),frames[m].var_bp)
        dframe=pd.DataFrame({'origin':t})
        ratio=raw['E21']/raw['E19']
        assert np.max(np.abs(ratio[:,0]-0.9943505752))<1e-9
        for k,c in enumerate(C):
            ratios.append(dict(sample=part,level=c,ratio_min=ratio[:,k].min(),ratio_median=np.median(ratio[:,k]),ratio_max=ratio[:,k].max(),ratio_std=ratio[:,k].std()))
        family=[]; mechanism=[]; secondary=[]
        for k,c in enumerate(C):
            q=ordered['E21'][:,k]; sc=score(y,q,c)
            for m in ('E19','E20'):
                q0=ordered[m][:,k]
                family.append(dict(sample=part,level=c,rival=m,family='primary',**compare(t,y,q,q0,c)))
                dframe[f'{m}_{c}']=score(y,q0,c)-sc
            # E18 is identical to E17 at 95%, and E16-EQ at 99%.
            for rival in ('E18','E17','E16-EQ'):
                if rival in ordered:
                    secondary.append(dict(sample=part,level=c,rival=rival,family='secondary',**compare(t,y,q,ordered[rival][:,k],c)))
                elif c==.99:
                    secondary.append(dict(sample=part,level=c,rival=rival,family='secondary',**compare(t,y,q,ordered['E18'][:,k],c)))
            for m in raw:
                for order,vals in [('raw',raw),('ordered',ordered)]:
                    z=vals[m][:,k]
                    ablations.append(dict(sample=part,level=c,variant=m,ordering=order,n=n,pinball_bp=score(y,z,c).mean(),exceptions=int((y>z).sum()),crossings=int((raw[m][:,0]>raw[m][:,1]).sum())))
            for m in ('E19','E20','E21'):
                v=ordered[m][:,k]
                coverage.append(dict(sample=part,level=c,model=m,**infer._coverage(g,y,v,c)))
            if k==1:
                for m in ('static','E19_recalibrated'):
                    for order,vals in [('raw',raw),('ordered',ordered)]:
                        mechanism.append(dict(sample=part,level=c,rival=m,family='mechanism_'+order,**compare(t,y,vals['E21'][:,k],vals[m][:,k],c)))
            z=old[(old['sample']==part)&(old.level==c)].copy()
            # Old aggregate ranks are archived; no claim of recomputed MCS.
            z=z[['sample','level','model','n','pinball_bp','exceptions','rate','mean_var_bp']]
            for m in ('E19','E20','E18'):
                assert np.isclose(z.loc[z.model==m,'pinball_bp'].iloc[0],score(y,ordered[m][:,k],c).mean(),atol=1e-10,rtol=0)
            z=pd.concat([z,pd.DataFrame([dict(sample=part,level=c,model='E21',n=n,pinball_bp=sc.mean(),exceptions=int((y>q).sum()),rate=(y>q).mean(),mean_var_bp=q.mean())])],ignore_index=True)
            z['rank']=z.pinball_bp.rank(method='min').astype(int)
            z['QSS']=1-z.pinball_bp/z.loc[z.model=='E0','pinball_bp'].iloc[0]
            z['gain_E21_pct']=100*(1-sc.mean()/z.pinball_bp)
            rankings.append(z.sort_values('rank'))
            tags=frames['E19'].regime.to_numpy()[::2]
            for kind,values in [('regime',tags),('year',t.year)]:
                for tag in np.unique(values):
                    sel=values==tag
                    for m in ('E19','E20','E21'):
                        v=ordered[m][sel,k]
                        groups.append(dict(sample=part,level=c,group=kind,segment=tag,model=m,n=sel.sum(),pinball_bp=score(y[sel],v,c).mean(),exceptions=int((y[sel]>v).sum())))
        pairs.append(adjust(family))
        for order in ('raw','ordered'):
            pairs.append(adjust([x for x in mechanism if x['family']=='mechanism_'+order]))
        # Incomplete secondary family: no adjusted p or winner claims.
        sf=pd.DataFrame(secondary)
        sf['family']='secondary' if len(sf)==6 else 'secondary_incomplete'
        if len(sf)==6:
            sf=adjust(sf.to_dict('records'))
            unique=sf[sf.rival!='E18'].copy(); unique['holm4_sensitivity']=infer._holm(unique.p_one.fillna(1.))
            sf['holm4_sensitivity']=[unique.loc[(unique.level==row.level)&(unique.rival==({'0.95':'E17','0.99':'E16-EQ'}[str(row.level)] if row.rival=='E18' else row.rival)),'holm4_sensitivity'].iloc[0] for row in sf.itertuples()]
        pairs.append(sf)
        differ.append(dframe.assign(sample=part))
        # Simultaneous bands for the six model-level rates; Bonferroni-style
        # comparisons via projection of the joint region, 4999 aligned bootstrap replicates.
        models=('E19','E20','E21')
        hits=np.column_stack([(y>ordered[m][:,k]).astype(float) for k in range(2) for m in models])
        rates=hits.mean(0); boot=infer._bootstrap(g,hits,42); std=boot.std(0,ddof=1)
        if (std>0).all():
            crit=np.quantile(np.max(np.abs((boot-rates)/std),axis=1),.95)
            lo=np.maximum(0,rates-crit*std); hi=np.minimum(1,rates+crit*std)
            for k,c in enumerate(C):
                target=1-c; j=3*k+2
                def absbounds(i):
                    return (max(lo[i]-target,target-hi[i],0),max(abs(lo[i]-target),abs(hi[i]-target)))
                l21,h21=absbounds(j)
                for i,m in enumerate(models[:2],3*k):
                    l,h=absbounds(i); gain=abs(rates[i]-target)-abs(rates[j]-target)
                    dif=boot[:,j]-boot[:,i]
                    coverage_comparisons.append(dict(sample=part,level=c,rival=m,rate_rival=rates[i],rate_e21=rates[j],common_hits=int((hits[:,i]*hits[:,j]).sum()),rival_only=int(((hits[:,i]==1)&(hits[:,j]==0)).sum()),e21_only=int(((hits[:,j]==1)&(hits[:,i]==0)).sum()),rate_diff_ci_low=np.quantile(dif,.025),rate_diff_ci_high=np.quantile(dif,.975),coverage_gain=gain,simultaneous_gain_low=l-h21,simultaneous_gain_high=h-l21,improved=l-h21>0))
    for name,data in [('ranking',rankings),('inference',pairs),('differentials',differ)]:
        pd.concat(data,ignore_index=True).to_csv(OUT/(name+'.csv'),index=False)
    for name,data in [('coverage',coverage),('ablation',ablations),('subgroups',groups),('ratios',ratios),('coverage_comparisons',coverage_comparisons)]:
        pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False)
    print(pd.concat(pairs,ignore_index=True)[['sample','level','rival','family','gain_pct','p_one','holm_p_one']].to_string(index=False))
    print('E21 ranks:',pd.concat(rankings).query("model=='E21'")[['sample','level','rank','pinball_bp']].to_string(index=False))
if __name__=='__main__': main()
