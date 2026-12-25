"""Pastel figures from the verified retrospective tables."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
O=ROOT/'figures'; O.mkdir(exist_ok=True)
R=ROOT/'results'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'figure.facecolor':'white'})
colors=['#9dbfd4','#98cbb7','#d5b2cd']
def save(fig,name):
    fig.tight_layout()
    fig.savefig(O/(name+'.pdf'),bbox_inches='tight')
    fig.savefig(O/(name+'.png'),dpi=180,bbox_inches='tight')
    plt.close(fig)
def main():
    r=pd.read_csv(R/'ranking.csv')
    f,axs=plt.subplots(1,2,figsize=(12,7))
    for ax,c in zip(axs,[.95,.99]):
        q=r.query('sample=="historical" and level==@c').sort_values('pinball_bp',ascending=False)
        ax.barh(q.model,q.pinball_bp,color=['#78bfa4' if m=='E21' else '#9dbfd4' for m in q.model])
        ax.set_title(f'VaR {c:.0%}');ax.set_xlabel('Mean pinball loss (bp)')
    save(f,'F1_historical_ranking')
    p=pd.read_csv(R/'inference.csv').query('family=="primary"')
    f,axs=plt.subplots(1,2,figsize=(11,6))
    for ax,c in zip(axs,[.95,.99]):
        a=p[p.level==c].reset_index(drop=True)
        for i,row in a.iterrows():
            ax.errorbar(row.gain_bp,i,xerr=[[row.gain_bp-row.ci_low_bp_42],[row.ci_high_bp_42-row.gain_bp]],fmt='o',color=colors[i//2],ecolor=colors[i//2],capsize=3)
        ax.set_yticks(range(len(a)),[f'{x.sample} · {x.rival}' for x in a.itertuples()]);ax.axvline(0,color='#555',ls='--',lw=.8);ax.set_title(f'VaR {c:.0%}');ax.set_xlabel('E21 gain (bp), pointwise 95% CI')
    save(f,'F2_primary_contrasts')
    p=pd.read_csv(R/'power.csv').query('block==42')
    f,axs=plt.subplots(1,2,figsize=(11,4))
    for name,style in [('half_historical','-'),('full_historical','--'),('reduction_0.25pct','-'),('reduction_0.5pct','-'),('reduction_1pct','-')]:
        a=p[p.scenario==name];axs[0].plot(a.weeks,100*a.joint_power,marker='o',ls=style,label=name.replace('_',' '))
    axs[0].axhline(80,color='grey',ls=':');axs[0].set(xlabel='Weeks',ylabel='Joint power (%)',ylim=(-2,102));axs[0].legend(fontsize=8)
    a=p[p.scenario=='half_historical'];axs[1].plot(a.weeks,a.mde_joint_pct,marker='o',color='#78bfa4');axs[1].set(xlabel='Weeks',ylabel='Minimum common reduction (%) at 80% joint power')
    save(f,'F3_power')
    a=pd.read_parquet(R/'forecasts.parquet');a=a[a.level==.99]
    s=pd.read_parquet(R/'states.parquet')
    f,axs=plt.subplots(2,1,figsize=(11,5),sharex=True)
    axs[0].plot(a.origin,a.loss_bp,color='#b9c5d0',lw=.35,label='Loss');axs[0].plot(a.origin,a.var_bp,color='#78bfa4',lw=.6,label='VaR 99%');axs[0].legend();axs[0].set_ylabel('bp')
    axs[1].plot(s.index,s.state99,color='#9dbfd4',lw=.65);axs[1].set_ylabel('Dynamic state');axs[1].set_xlabel('UTC origin')
    save(f,'F4_dynamic_state')
if __name__=='__main__': main()
