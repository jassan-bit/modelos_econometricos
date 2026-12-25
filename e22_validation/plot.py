from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
p=pd.read_csv(P/'calibrated_power.csv');m=pd.read_csv(P/'calibrated_mde.csv');h=pd.read_csv(P/'historical_effects.csv');s=pd.read_csv(P/'size.csv');sc=pd.read_csv(P/'calibrated_size.csv')
plt.rcParams.update({'font.size':10,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans'})
fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained');c=['#76a9b7','#c891ac','#8cad82','#d0a470']
a=ax[0,0]
for j,(model,g) in enumerate(h.groupby(h.contrast.str.split('_').str[0])):
 a.bar(np.arange(2)+(j-1)*.22,g.gain_pct,width=.22,color=c[j],label=model)
a.set_xticks([0,1],['VaR 95%','VaR 99%']);a.set_ylabel('E22-S pinball gain (%)');a.set_title('(a) Historical, selected candidate');a.legend(frameon=False,loc='upper left');a.grid(axis='y',alpha=.15)
a=ax[0,1]
for j,(key,label) in enumerate([('observed','Observed effects'),('reduction_0.5pct','0.5% over best'),('reduction_1pct','1% over best'),('reduction_2pct','2% over best')]):
 b=p.query('block==42 and stress==1 and scenario==@key');a.plot(b.years,100*b.joint_power,'o-',label=label,color=c[j],lw=2)
a.axhline(80,ls='--',color='#555',label='80% target');a.set_xlabel('Years (52 weeks/year)');a.set_ylabel('Joint power (%)');a.set_ylim(-3,103);a.set_title('(b) Conditional six-contrast power');a.legend(frameon=False,fontsize=8,loc='center right');a.grid(alpha=.15)
a=ax[1,0]
for j,(key,label) in enumerate([(1.,'Base dispersion'),(1.5,'1.5× dispersion'),(2.,'2× dispersion')]):
 b=m.query('block==42 and stress==@key');a.plot(b.years,b.mde_pct_best_each_level,'o-',color=c[j],label=label,lw=2)
a.axhline(h.query('contrast=="E21_99"').gain_pct.iloc[0],color='#555',ls='--',label='Observed E21 VaR99 gain')
a.set_xlabel('Years (52 weeks/year)');a.set_ylabel('MDE (% over best rival)');a.set_title('(c) Gain required for 80% joint power');a.legend(fontsize=8,frameon=False);a.grid(alpha=.15)
a=ax[1,1]
for j,(z,l) in enumerate([(s,'Initial'),(sc,'Calibrated')]):
 b=z.groupby('years').worst_partial_fwer.max();a.plot(b.index,100*b,'o-',color=c[j],label=l,lw=2)
a.axhline(5,color='#555',ls='--',label='5% target');a.set_ylim(0,8);a.set_xlabel('Years');a.set_ylabel('Worst partial-null rejection (%)');a.set_title('(d) Size diagnostic, not validation');a.legend(frameon=False,loc='lower right');a.grid(alpha=.15)
fig.suptitle('E22-S independent-validation feasibility — historical planning only',fontsize=15,fontweight='bold')
fig.savefig(P/'power_feasibility.pdf',bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None})
fig.savefig(P/'power_feasibility.png',dpi=190,bbox_inches='tight')
