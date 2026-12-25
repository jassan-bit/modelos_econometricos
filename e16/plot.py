"""E16. Comparaciones de pérdida cuantílica fuera de muestra por rival y nivel."""
from pathlib import Path

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, FuncFormatter
import numpy as np
from PIL import Image

_NAMES = ('GARCH-t', 'HS', 'AEWMA-t', 'GJR-GARCH-t', 'EGARCH-t', 'FIAPARCH-t',
          'MS-GARCH-t', 'GAS-t', 'CAViaR-SAV', 'CAViaR-AS', 'GARCH-EVT',
          'Dynamic POT', 'CAViaR-EVT', 'Realized GARCH', 'HAR-QREG', 'Combinación')
_IDS = tuple('E'+str(i) for i in range(len(_NAMES)))
_LEVELS = (.95, .99)
_INK, _GREY = '#192F49', '#475E73'
_COLORS = (('#106B72', '#94CDC8'), ('#734684', '#CDB0D9'))


def _number(value):
    """Etiqueta porcentual sin redondear el signo de una diferencia diminuta."""
    x = abs(value)
    if x == 0:
        return '0,00'
    sign = '+' if value > 0 else '−'
    if x < .005:
        return sign+format(x, '.2g').replace('.', ',').replace('-', '−')
    fmt = ',.2f' if x < 1000 else '.2e'
    return sign+format(x, fmt).replace(',', ' ').replace('.', ',')


def _tick(value, pos):
    if abs(value)<1.e-12:
        return '0'
    return f'{value:.4g}'.replace('.', ',').replace('-', '−')


def render(frame, path, *, period="2025 y enero–agosto de 2026", candidate="E16"):
    """Exporta la comparación de 32 filas a <path>.pdf y <path>.png.

    gain_pct y los límites se reciben en porcentajes. La decisión con Holm
    proviene del contraste en el marco de entrada, no del intervalo puntual.
    """
    data = frame.copy()
    data['level'] = data['level'].astype(float)
    data = data.set_index(['level','rival'])
    if (len(data) != 32 or not data.index.is_unique or
            set(data.index) != {(c, model) for c in _LEVELS for model in _IDS}):
        raise ValueError('Se espera una fila por rival E0–E15 y por nivel 0,95 o 0,99.')
    values = data[['gain_pct','ci_low_pct','ci_high_pct']].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values[:,1]>values[:,2]).any():
        raise ValueError('Los límites del intervalo deben ser finitos y estar ordenados.')
    pvals = data['p_holm'].to_numpy(dtype=float)
    if ((pvals < 0) | (pvals > 1)).any():
        raise ValueError('El valor p ajustado está fuera del intervalo unitario.')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    style = {'font.family':'DejaVu Sans','font.size':9,'text.color':_INK,
             'axes.spines.top':False,'axes.spines.bottom':False,'axes.spines.left':False,
             'axes.spines.right':False,'axes.axisbelow':True,
             'xtick.major.size':0,'xtick.color':_GREY,'xtick.labelsize':8,
             'pdf.fonttype':42,'pdf.compression':9,'savefig.facecolor':'white'}
    with mpl.rc_context(style):
        fig = Figure(figsize=(11.6,7.45),facecolor='white')
        FigureCanvasAgg(fig)
        fig.text(.030,.972,f'Mejora de {candidate} frente a cada rival en el VaR de Bitcoin',
                 weight='bold',size=15.1,va='top')
        fig.text(.030,.921,f'Horizonte de cuatro horas  ·  {period}  ·  Las mejoras positivas indican menor pérdida cuantílica para {candidate}.',
                 size=9.5,color=_GREY,va='top')
        bottom, height = .180,.632
        top = bottom+height
        fig.text(.031,top+.018,'Rival',weight='bold',color=_GREY,va='bottom')
        for j,(level,left) in enumerate(zip(_LEVELS,(.222,.614))):
            ax = fig.add_axes([left,bottom,.285,height])
            d = data.loc[level].loc[list(_IDS)]
            point,lo,hi,p = d[['gain_pct','ci_low_pct','ci_high_pct','p_holm']].to_numpy(float).T
            dark,pastel = _COLORS[j]
            fig.text(left,top+.017,f'VaR del {round(level*100)} %',size=11,
                     weight='bold',color=dark,va='bottom')
            right=left+.352
            fig.text(right,top+.018,'Mejora (%)',size=8.4,color=_GREY,
                     weight='bold',ha='right',va='bottom')
            x0 = min(float(min(lo)),float(min(point)),0.)
            x1 = max(float(max(hi)),float(max(point)),0.)
            margin = (x1-x0)*.083 if x1>x0 else .10
            ax.set_xlim(x0-margin,x1+margin)
            ax.set_ylim(15.5,-.5)
            ax.set_yticks([])
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1,2,2.5,5,10]))
            ax.xaxis.set_major_formatter(FuncFormatter(_tick))
            ax.grid(axis='x',color='#DFE7EC',linewidth=.52)
            ax.axvline(0,color=_GREY,ls=(0,(3,2.5)),lw=.95,zorder=1.5)
            ax.set_xlabel('Reducción de la pérdida cuantílica (%)',labelpad=6,color=_GREY)
            rows = np.arange(len(d))
            for i in rows[::2]:
                ax.axhspan(i-.5,i+.5,color='#F5F8FA',zorder=0)
            ax.hlines(rows,lo,hi,color=pastel,lw=2.7,zorder=2)
            for ends in (lo,hi):
                ax.vlines(ends,rows-.117,rows+.117,color=dark,lw=.77,zorder=2)
            significant = (p<=.05)&(point>0)
            ax.scatter(point[~significant],rows[~significant],s=26,marker='o',
                       edgecolors=dark,facecolors='white',linewidths=1.25,zorder=3)
            ax.scatter(point[significant],rows[significant],s=33,marker='D',
                       edgecolors='white',facecolors=dark,linewidths=.45,zorder=3)
            for i,x in enumerate(point):
                y = top-height*(i+.5)/16
                if j==0:
                    fig.text(.031,y,_IDS[i],va='center',color=_GREY,size=8.8)
                    fig.text(.072,y,_NAMES[i],va='center',size=9.1)
                fig.text(right,y,_number(x),va='center',ha='right',
                         size=8.85,weight='bold' if significant[i] else 'normal',
                         color=dark if significant[i] else _INK)
        fig.text(.031,.069,'Los segmentos muestran intervalos bootstrap puntuales del 95 %. La línea discontinua marca la igualdad de pérdida.',
                 va='center',size=8.7,color=_GREY)
        fig.text(.031,.037,'El rombo identifica una mejora positiva con p ajustado por Holm ≤ 0,05. Los círculos muestran las demás estimaciones.',
                 va='center',size=8.7,color=_GREY)
        fig.savefig(path.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
        fig.set_dpi(160)
        fig.canvas.draw()
        im=Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:,:,:3])
        im.quantize(colors=128,dither=Image.Dither.NONE).save(
            path.with_suffix('.png'),dpi=(160,160),optimize=True)
        fig.clear()
