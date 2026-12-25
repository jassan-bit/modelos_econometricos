from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'font.size':9,'axes.edgecolor':'#a8b4bf','text.color':'#2c4659','pdf.fonttype':42})
d=pd.read_csv(P/'fold_metrics.csv').query("scale=='primary'")
s=pd.read_csv(P/'conditional_intervals.csv').query("scale=='primary' and block==42")
fig,axs=plt.subplots(1,2,figsize=(10.6,4.2),gridspec_kw={'width_ratios':[1.16,1]})
ax=axs[0];x=np.arange(1,7)
for j,k in enumerate([.95,.99]):
 p=d[d.level==k].pivot(index='fold',columns='model',values='pinball_bp')
 vals=100*(p.E19-p.A10)/p.E19
 ax.bar(x+(j-.5)*.32,vals,.32,label=f'VaR {k:.0%}',color=['#a1c3dc','#d2b7da'][j])
ax.axhline(0,color='#6b8190',lw=.9);ax.set_xticks(x);ax.set_xlabel('Bloque de validación 2024');ax.set_ylabel('Mejora relativa vs E19 (%)');ax.set_title('A10: estabilidad entre bloques',loc='left',weight='bold');ax.legend(frameon=False);ax.grid(axis='y',color='#e8edf1',lw=.6)
ax=axs[1];keys=['F95','F99','A10_vs_E19_95','A10_vs_E19_99','A10_vs_B2_95','A10_vs_B2_99'];names=['Frecuencia 95','Frecuencia 99','E19 95','E19 99','E19 rec. 95','E19 rec. 99']
t=s.set_index('effect').loc[keys];ii=np.arange(len(t))
ax.errorbar(t.mean_relative_pct,ii,xerr=[t.mean_relative_pct-t.simultaneous_lower,t.simultaneous_upper-t.mean_relative_pct],fmt='o',color='#6e9d99',ecolor='#99bdb9',elinewidth=2,capsize=3)
ax.axvline(0,color='#6b8190',lw=.9);ax.set_yticks(ii,names);ax.invert_yaxis();ax.set_xlabel('Ganancia / pinball B0 (%)');ax.set_title('Bandas descriptivas simultáneas',loc='left',weight='bold');ax.grid(axis='x',color='#e8edf1',lw=.6)
fig.suptitle('E22.1 — Resultados de desarrollo, no confirmatorios',weight='bold',fontsize=13,y=.98);fig.tight_layout(rect=[0,0,1,.93])
for ext in ['pdf','png']:fig.savefig(P/f'figure_development.{ext}',dpi=180,bbox_inches='tight')
