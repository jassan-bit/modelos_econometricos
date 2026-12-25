"""Figuras del Paper 5. Sin acceso a los datos de entrenamiento ni a la red."""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, FuncFormatter

NAMES = ('GARCH-t', 'HS', 'AEWMA-t', 'GJR-GARCH-t', 'EGARCH-t', 'FIAPARCH-t',
         'MS-GARCH-t', 'GAS-t', 'CAViaR-SAV', 'CAViaR-AS', 'GARCH-EVT',
         'Dynamic POT', 'CAViaR-EVT', 'Realized GARCH', 'HAR-QREG', 'Combinación')
RIVALS = (0, 1, 2, 3, 4, 6, 7, 8, 9, 10)
COMPONENTS = (0, 3, 6, 9, 10)
LEVELS = np.array([.95,.99])
INK, GREY, GRID = '#192F49', '#4F657C', '#DDE5EC'
PALETTE = ('#0D747F', '#80508D')
LIGHT = ('#9DD9D4', '#D9B9E2')
MONTHS = ('ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic')
STYLE = {'font.family':'DejaVu Sans', 'font.size':9, 'text.color':INK,
         'axes.labelcolor':GREY, 'axes.edgecolor':GRID,
         'axes.spines.top':False, 'axes.spines.right':False, 'axes.spines.left':False,
         'axes.spines.bottom':False, 'axes.axisbelow':True,
         'xtick.color':GREY, 'ytick.color':GREY, 'xtick.major.size':0, 'ytick.major.size':0,
         'xtick.labelsize':8, 'ytick.labelsize':8, 'grid.color':GRID, 'grid.linewidth':.6,
         'legend.frameon':False, 'pdf.fonttype':42, 'pdf.compression':9,
         'path.simplify':True, 'path.simplify_threshold':.16, 'savefig.facecolor':'white'}


def _fmt(x, places=2):
    return f'{x:,.{places}f}'.replace(',', ' ').replace('.', ',').replace('-', '−')


def _tick(x, _):
    return _fmt(x, 0 if x==int(x) else 1)


def _time_ticks(times, num):
    dates = times[np.unique(np.linspace(0, len(times)-1, num).round().astype(int))]
    return dates, [f'{d.day} {MONTHS[d.month-1]} {str(d.year)[-2:]}' for d in dates]


def _canvas(w, h, title, subtitle):
    fig = Figure(figsize=(w, h), facecolor='white')
    FigureCanvasAgg(fig)
    fig.text(.034, 1-.18/h, title, fontsize=14.2, weight='bold', va='top')
    fig.text(.034, 1-.50/h, subtitle, fontsize=9.1, color=GREY, va='top')
    return fig


def _save(fig, out, name):
    fig.savefig(out/(name+'.pdf'), metadata={'CreationDate':None, 'ModDate':None})
    # Exportar el lienzo en PNG indexado. Se conservan la resolución y los datos.
    fig.set_dpi(160)
    fig.canvas.draw()
    rgb = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:,:,:3])
    rgb.quantize(colors=128, dither=Image.Dither.NONE).save(
        out/(name+'.png'), dpi=(160,160), optimize=True)
    fig.clear()


def _line(ax,times,values,**kwargs):
    # Keep the unscored last week of December visibly blank.
    full=pd.date_range(times[0],times[-1],freq='4h')
    ax.plot(full,pd.Series(values,index=times).reindex(full).values,**kwargs)


def _timeline(times, y, forecast):
    ex = y[:, None] > forecast
    fig = _canvas(10.4,4.7,'Pérdidas de Bitcoin y VaR de E15 a cuatro horas',
                  'Cada punto de excedencia marca una pérdida superior al umbral indicado. Las ganancias tienen signo negativo.')
    ax = fig.add_axes([.085,.145,.878,.612])
    ax.grid(axis='y')
    ax.axhline(0, color='#9BAEBF', lw=.7)
    _line(ax,times, y, color='#ADBDC9', lw=.52, label='Pérdida observada')
    for i, c in enumerate(PALETTE):
        _line(ax,times, forecast[:,i], color=c, lw=.87, label=f'VaR {95+4*i} %')
    for mask, color, label, symbol in [
        (ex[:,0]&~ex[:,1], '#DC8057', 'Solo 95 %', 'o'),
        (ex[:,1], '#A4314F', 'Ambos niveles', 'D')
    ]:
        ax.scatter(times[mask], y[mask], s=13 if symbol=='o' else 17, marker=symbol,
                   color=color, edgecolors='white', linewidths=.37, zorder=5,
                   label=f'{label} ({mask.sum()})')
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(_tick))
    ax.set_ylabel('Puntos básicos', labelpad=6)
    ax.set_xticks(*_time_ticks(times, 7))
    ax.margins(x=.005, y=.08)
    ax.set_xlabel('Emisión del pronóstico en UTC', labelpad=8)
    ax.legend(loc='lower left', bbox_to_anchor=(0.,1.01), ncols=5, borderaxespad=0,
              handletextpad=.6, columnspacing=1.6, fontsize=8.6)
    return fig


def _coverage(y, q):
    rates = 100*np.mean(y[:,None,None]>q,axis=0)
    fig = _canvas(10.,6.28, 'Frecuencia de excedencias por modelo',
                  'Porcentaje de pérdidas que superan el VaR. La línea discontinua señala la frecuencia nominal de cada nivel.')
    rows = np.arange(16)
    for j, (target, left) in enumerate([(5., .254), (1., .655)]):
        ax = fig.add_axes([left,.075,.269,.745])
        col = PALETTE[j]
        right = max(1.30*target,1.08*rates[:,j].max())
        ax.set_xlim(0,right)
        ax.set_ylim(15.5,-.5)
        ax.set_yticks([])
        ax.grid(axis='x', color='#E8EDF1')
        ax.axhspan(14.5,15.5, color='#EBF2F6', zorder=0)
        ax.axvline(target, lw=1., color=GREY, ls=(0,(3,3)))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1,2,2.5,5,10]))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v,p:_tick(v,p)+' %'))
        ax.set_title(f'VaR {95+4*j} %  ·  objetivo {int(target)} %',loc='left',
                     fontsize=10.4, color=col, weight='bold',pad=10)
        ax.hlines(rows,target,rates[:,j],color=LIGHT[j],lw=3.8)
        ax.scatter(rates[:,j],rows, marker='o', edgecolors=col, s=33,
                   facecolors=[LIGHT[j]]*15+[col], linewidths=1., zorder=4,clip_on=False)
        for i, rate in enumerate(rates[:,j]):
            weight='bold' if i==15 else 'normal'
            trans=ax.get_yaxis_transform()
            ax.text(1.22,i,_fmt(rate)+' %', ha='right', va='center', weight=weight,
                    transform=trans, color=col if i==15 else INK)
            if not j:
                ax.text(-.815,i,f'E{i}',transform=trans,va='center',color=GREY,fontsize=8.8)
                ax.text(-.655,i,NAMES[i],transform=trans,va='center',weight=weight)
    return fig


def _gains(times, y, q):
    u = y[:,None,None]-q
    score = u*(LEVELS-(u<0))
    gain = np.cumsum(score[:,RIVALS,:]-score[:,15:16,:], axis=0)
    fig = _canvas(10.4,9.33, 'Ganancia acumulada de E15 frente a los diez rivales principales',
                  'Suma de la pérdida cuantílica del rival menos la de E15, en pb. Un valor positivo favorece a E15.')
    fig.legend(handles=[Line2D([],[],color=c,lw=2.,label=f'VaR {95+4*i} %')
                        for i,c in enumerate(PALETTE)],
               loc='upper left',bbox_to_anchor=(.025,.929),ncols=2,fontsize=9.2)
    fig.text(.961,.909,'Escala vertical propia en cada panel',ha='right',va='center',
             fontsize=8.7,color=GREY)
    ticks, labels = _time_ticks(times, 4)
    for k,model in enumerate(RIVALS):
        row,col = divmod(k,2)
        ax = fig.add_axes([.085+col*.483,.732-.166*row,.385,.119])
        ax.set_title(f'E{model}   {NAMES[model]}',loc='left',fontsize=9.6,pad=4,weight='bold')
        ax.grid(axis='y',linewidth=.45)
        ax.axhline(0, color='#8B9CA9',ls=(0,(3,2)),lw=.8)
        for j,c in enumerate(PALETTE):
            vals = gain[:,k,j]
            _line(ax,times,vals,lw=1.,color=c)
            ax.scatter(times[-1:],vals[-1:],s=11,color=c,zorder=4)
        ax.margins(x=.01,y=.10)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.yaxis.set_major_formatter(FuncFormatter(_tick))
        ax.set_xticks(ticks, labels if row==4 else ['']*len(ticks))
        ax.tick_params(labelsize=7.7)
    fig.text(.52,.017,'Emisión del pronóstico en UTC',ha='center',color=GREY)
    return fig


def _weights(tables):
    data = pd.read_csv(tables/'T10_weights.csv')
    frame = data.loc[data.variant=='full'].pivot(index='component', columns='level',values='weight')
    w = 100*frame.loc[[f'E{i}' for i in COMPONENTS], LEVELS].to_numpy()
    np.testing.assert_allclose(w.sum(axis=0),100,atol=1.e-4)
    fig = _canvas(9.6,4.06, 'Pesos de la combinación E15',
                  'Los pesos se estiman por nivel en validación y permanecen fijos durante la prueba. Cada columna suma el 100 %.')
    for j,left in enumerate([.239,.634]):
        ax = fig.add_axes([left,.125,.265,.598])
        ax.set_xlim(0.,100.)
        ax.set_ylim(4.57,-.57)
        ax.set_yticks([])
        ax.set_xticks([0,25,50,75,100],['0 %','25 %','50 %','75 %','100 %'])
        ax.set_title(f'VaR {95+4*j} %',loc='left',weight='bold',fontsize=10.5,color=PALETTE[j],pad=5)
        ax.barh(range(5),np.full(5,100.),height=.48,color='#EFF3F6')
        ax.barh(range(5),w[:,j],height=.48,color=LIGHT[j])
        for i,model in enumerate(COMPONENTS):
            tr=ax.get_yaxis_transform()
            val = max(0.,w[i,j])
            label = '<0,01 %' if 0<val<.005 else _fmt(val)+' %'
            ax.text(1.255,i,label,transform=tr,ha='right',va='center',
                    color=PALETTE[j] if val>0 else GREY,
                    weight='bold' if val>0 else 'normal')
            if not j:
                ax.text(-.754,i,f'E{model}',color=GREY,va='center',transform=tr)
                ax.text(-.591,i,NAMES[model],va='center',transform=tr)
    return fig


def render(times, y, q, tables, outdir):
    """Escribe F1–F4 en PNG de 160 ppp y PDF vectorial en el directorio de salida."""
    times, y, q = pd.DatetimeIndex(times), np.asarray(y,float), np.asarray(q,float)
    if not times.is_unique or not times.is_monotonic_increasing or not len(times):
        raise ValueError('Se requieren orígenes únicos en orden temporal.')
    if y.shape != (len(times),) or q.shape != (len(times),16,2):
        raise ValueError('Se esperaban pérdidas (N,) y pronósticos (N,16,2).')
    if not np.isfinite(q).all() or not np.isfinite(y).all() or np.any(q[:,:,0]>q[:,:,1]):
        raise ValueError('Usar el panel común completo con cuantiles ordenados.')
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with mpl.rc_context(STYLE):
        _save(_timeline(times,y,q[:,15]),outdir,'F1_var')
        _save(_coverage(y,q),outdir,'F2_cobertura')
        with mpl.rc_context({'path.simplify_threshold':.39}):
            _save(_gains(times,y,q),outdir,'F3_ganancias')
        _save(_weights(Path(tables)),outdir,'F4_pesos')
