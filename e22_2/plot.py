from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
m=pd.read_csv(P/'metrics.csv');i=pd.read_csv(P/'intervals.csv');p=pd.read_csv(P/'power.csv')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'font.family':'DejaVu Sans'})
fig,axs=plt.subplots(2,2,figsize=(12,8),layout='constrained')
colors=['#76a9b7','#c891ac'];segs=['historical','extension','december','pooled'];labels=['Historical','Extension','December','Pooled']
a=axs[0,0]
for j,c in enumerate([.95,.99]):
    vals=[m.query("scale=='primary' and segment==@s and model=='E19' and level==@c").iloc[0].A10_gain_pct for s in segs]
    a.bar(np.arange(4)+(j-.5)*.34,vals,width=.34,label=f'VaR {c:.0%}',color=colors[j],edgecolor='#444',linewidth=.4)
a.axhline(0,color='#555',linewidth=.8);a.set_xticks(range(4),labels,rotation=12);a.set_ylabel('A10 vs E19 pinball gain (%)');a.set_title('(a) Temporal stability');a.legend(frameon=False);a.grid(axis='y',alpha=.15)
a=axs[0,1];b=i.query("scale=='primary' and block==42").reset_index(drop=True)
a.axvspan(-.5,.5,color='#e9e9e9',label='Proposed ±0.5% band');a.axvline(0,color='#444',linewidth=.8)
for j,r in b.iterrows():
    a.errorbar(r.mean_pct_K,j,xerr=[[r.mean_pct_K-r.simul_lo],[r.simul_hi-r.mean_pct_K]],fmt='o',color=colors[j%2],capsize=3,linewidth=2)
a.set_yticks(range(len(b)),[f'{r.rival} {r.level:.0%}' for r in b.itertuples()]);a.invert_yaxis();a.set_xlabel('Gain (% of fixed development B0)');a.set_title('(b) Simultaneous descriptive 95% intervals');a.set_title('(b) Simultaneous 95% intervals (shading: ±0.5%)',fontsize=11)
a=axs[1,0];b=m.query("scale=='primary' and group=='regime' and model=='E19'")
for j,c in enumerate([.95,.99]):
    vals=[b.query("segment==@s and level==@c").iloc[0].A10_gain_pct for s in ['low','middle','high']]
    a.bar(np.arange(3)+(j-.5)*.34,vals,width=.34,color=colors[j],edgecolor='#444',linewidth=.4,label=f'VaR {c:.0%}')
a.axhline(0,color='#555',linewidth=.8);a.set_xticks(range(3),['Low (1699)','Middle (1839)','High (716)']);a.set_ylabel('A10 vs E19 pinball gain (%)');a.set_title('(c) Frozen volatility regimes');a.legend(frameon=False);a.grid(axis='y',alpha=.15)
a=axs[1,1];b=p.query("block==42 and stress==1 and margin_pct==.5")
for key,col,lab in [('common_1pct','#76a9b7','1% true gain'),('common_2pct','#c891ac','2% true gain'),('common_3pct','#8cad82','3% true gain'),('development_mean','#d0a470','Development mean')]:
    v=b[b.scenario==key];a.plot(v.years,100*v.six_joint,'o-',color=col,label=lab,linewidth=2)
a.axhline(80,color='#555',linestyle='--',linewidth=1,label='80% target');a.set_ylim(-3,103);a.set_xlabel('Years (52 weeks/year)');a.set_ylabel('Joint power (%)');a.set_title('(d) Conditional power, six contrasts');a.legend(fontsize=8,frameon=False,loc='center right');a.grid(alpha=.15)
fig.suptitle('E22-A10: retrospective stability and development-only feasibility',fontweight='bold',fontsize=15)
fig.savefig(P/'stability_power.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None})
fig.savefig(P/'stability_power.png',dpi=220,bbox_inches='tight')
