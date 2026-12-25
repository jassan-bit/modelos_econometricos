from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.labelcolor':'#34495e','text.color':'#34495e','axes.edgecolor':'#a8b7c3'})
d=pd.read_csv(P/'pilot_factorial.csv').query("split=='historical'")
f,ax=plt.subplots(figsize=(7.1,4.1));x=np.arange(3);w=.32
series=['frequency_relative_pct','severity_relative_pct','combined_relative_pct']
for i,(level,col) in enumerate([(.95,'#94b9d5'),(.99,'#c7abd8')]):
 row=d[d.level==level].iloc[0]
 v=row[series].astype(float).values
 bars=ax.bar(x+(i-.5)*w,v,w,label=f'VaR {level:.0%}',color=col)
 for b,val in zip(bars,v):ax.text(b.get_x()+b.get_width()/2,val+(.045 if val>=0 else -.045),f'{val:+.3f}%',ha='center',va='bottom' if val>=0 else 'top',fontsize=9)
ax.set_xticks(x,['Frecuencia','Gravedad','Completo frente a estático']);ax.axhline(0,color='#576e80',lw=.8);ax.set_ylim(-1.38,.22);ax.set_ylabel('Reducción relativa del pinball (%)');ax.legend(frameon=False,loc='lower left');ax.set_title('E20: efectos factoriales históricos (proxy para E22)',loc='left',weight='bold');f.tight_layout()
for ext in ['pdf','png']:f.savefig(P/f'pilot_factorial.{ext}',dpi=220,bbox_inches='tight')
plt.close(f)
d=pd.read_csv(P/'power_simultaneous.csv').query("block==42 and margin_relative_pct==0.5")
f,ax=plt.subplots(figsize=(7.1,4.2))
for key,label,col,ls in [('all_positive_1pct','Mejora común 1%','#9fb9d6','-'),('all_positive_2pct','Mejora común 2%','#85b7a8','-'),('all_equivalent_zero','Equivalencia en cero','#d6afcd','--'),('mixed_99_frequency_2pct','Mixto: frecuencia 99% +2%','#dcc497',':')]:
 a=d[d.scenario==key].sort_values('weeks_nominal')
 ax.plot(a.weeks_nominal/52,100*a.joint,'o',ls=ls,lw=2,label=label,color=col)
ax.axhline(80,ls='--',color='#62798a',lw=1,label='Objetivo 80%');ax.set_ylim(-3,100);ax.set_xlabel('Años nominales de datos');ax.set_ylabel('Clasificación conjunta correcta (%)');ax.set_title('Potencia condicional proxy: bandas simultáneas',loc='left',weight='bold');ax.legend(loc='upper left',frameon=False,fontsize=8.7);ax.grid(axis='y',color='#e7edf2',lw=.7);f.tight_layout()
for ext in ['pdf','png']:f.savefig(P/f'power_proxy.{ext}',dpi=220,bbox_inches='tight')
