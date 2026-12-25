"""Publication figures for E17. Run render(Path('e17/results')) after scoring."""
import json
from pathlib import Path

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator
import numpy as np
import pandas as pd
from PIL import Image

_HOME = Path(__file__).resolve().parent
_INK, _GREY = '#18334D', '#465E73'
_LEVELS = (.95, .99)
_PAIRS = (('#0D666B', '#89C8C4'), ('#724381', '#CDB2D8'))
_COMPONENTS = (('E14', 'HAR-QREG', '#91D4CD', '#166760'),
               ('E13', 'Realized GARCH', '#D2BDE3', '#674678'),
               ('E9', 'CAViaR-AS', '#F5C79F', '#883F18'))
_MODELS = tuple(f'E{j}' for j in range(17)) + ('E16-EQ',)
_NAMES = ('GARCH-t', 'HS', 'AEWMA-t', 'GJR-GARCH-t', 'EGARCH-t', 'FIAPARCH-t',
          'MS-GARCH-t', 'GAS-t', 'CAViaR-SAV', 'CAViaR-AS', 'GARCH-EVT',
          'Dynamic POT', 'CAViaR-EVT', 'Realized GARCH', 'HAR-QREG',
          'Combinación E15', 'Pesos fijos', 'Pesos iguales')
_STYLE = {'font.family':'DejaVu Sans', 'font.size':9, 'text.color':_INK,
          'axes.spines.top':False, 'axes.spines.bottom':False,
          'axes.spines.left':False, 'axes.spines.right':False,
          'axes.axisbelow':True, 'xtick.major.size':0, 'xtick.color':_GREY,
          'xtick.labelsize':8.5, 'pdf.fonttype':42, 'pdf.compression':9,
          'savefig.facecolor':'white'}


def _number(x, signed=False):
    sign = '−' if x < 0 else '+' if signed and x > 0 else ''
    u = abs(x)
    s = f'{u:.2g}' if 0 < u < .005 else f'{u:.2f}'
    return sign+s.replace('.', ',').replace('-', '−')


def _fig(size):
    fig = Figure(figsize=size, facecolor='white')
    FigureCanvasAgg(fig)
    return fig


def _save(fig, path):
    fig.savefig(path.with_suffix('.pdf'),metadata={'CreationDate':None,'ModDate':None})
    fig.set_dpi(160)
    fig.canvas.draw()
    image = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:,:,:3])
    image.quantize(colors=192, dither=Image.Dither.NONE).save(
        path.with_suffix('.png'),dpi=(160,160),optimize=True)
    fig.clear()


def _weights(frozen):
    """Rows of the frozen tensor are low, middle and high volatility, in that order."""
    weights = np.asarray(frozen['weights'],float)
    cuts = np.asarray(frozen['cuts'],float)
    if (weights.shape!=(3,2,3) or not np.isfinite(weights).all() or weights.min() < -1e-10
            or not np.allclose(weights.sum(axis=-1),1.,atol=1e-9,rtol=0)):
        raise ValueError('Se requieren tres pesos no negativos de suma uno por régimen y nivel.')
    if cuts.shape != (2,) or not np.isfinite(cuts).all() or not 0 < cuts[0] < cuts[1]:
        raise ValueError('Se requieren dos cortes de volatilidad positivos y crecientes.')
    fig = _fig((11.6,5.24))
    fig.text(.031,.959,'Pesos de E17 según el régimen de volatilidad de Bitcoin',
             weight='bold',size=15,va='top')
    fig.text(.031,.873,'VaR a cuatro horas  ·  Cada barra suma el 100 % y representa la combinación que se aplica en ese régimen.',
             size=9.6,color=_GREY,va='top')
    x0, span = .230,.388
    fig.text(.031,.734,'VaR',weight='bold',color=_GREY)
    fig.text(.109,.734,'Volatilidad',weight='bold',color=_GREY)
    fig.text(x0,.734,'Composición',weight='bold',color=_GREY)
    columns = (.685,.810,.927)
    for x,(code,name,pastel,dark) in zip(columns,_COMPONENTS):
        fig.text(x,.779,code,color=dark,weight='bold',ha='center',size=10)
        fig.text(x,.734,name,color=dark,ha='center',size=8.5)
    centers = [.652,.568,.484,.355,.271,.187]
    for k in range(2):
        fig.text(.031,centers[3*k+1],f'{95+4*k} %',va='center',
                 color=_PAIRS[k][0],size=12,weight='bold')
        for j,label in enumerate(('Baja','Intermedia','Alta')):
            y = centers[3*k+j]
            if j!=1:
                fig.add_artist(Rectangle((.099,y-.041),.872,.082,facecolor='#F4F7F9',
                                         edgecolor='none',zorder=0))
            fig.text(.109,y,label,va='center',size=9.8)
            start = x0
            for x,w,(_,_,pastel,dark) in zip(columns,weights[j,k],_COMPONENTS):
                fig.add_artist(Rectangle((start,y-.026),span*w,.052,facecolor=pastel,
                                         edgecolor='none',zorder=1))
                start += span*w
                fig.text(x,y,_number(100*w)+' %',ha='center',va='center',
                         color=dark,size=10,weight='bold')
    fig.text(.031,.068,'Los cambios de régimen se determinan con volatilidad pasada. '
             f'Los cortes se fijaron en {_number(cuts[0])} y {_number(cuts[1])} puntos básicos.',
             size=9,color=_GREY,va='center')
    return fig


def _gains(data):
    data = data.set_index(['level','rival'])
    if (not data.index.is_unique or set(data.index) !=
            {(c,j) for c in _LEVELS for j in _MODELS}):
        raise ValueError('Se requieren los 18 rivales de E17 en cada uno de los dos niveles.')
    cols = ['gain_pct','ci_low_pct','ci_high_pct','p_holm']
    values = data[cols].to_numpy(float)
    if not np.isfinite(values[:,:3]).all() or (values[:,1]>values[:,2]).any():
        raise ValueError('Mejoras o intervalos inválidos.')
    if np.any((values[:,3]<0)|(values[:,3]>1)):
        raise ValueError('Probabilidad ajustada fuera del intervalo unitario.')
    fig = _fig((11.8,8.35))
    fig.text(.031,.970,'Comparación histórica de E17 frente a los 18 rivales',
             weight='bold',size=15,va='top')
    fig.text(.031,.925,'Bitcoin a cuatro horas  ·  3.564 orígenes de 2025 y enero–agosto de 2026  ·  Una mejora positiva favorece a E17.',
             size=9.5,color=_GREY,va='top')
    bottom,top = .163,.832
    height = top-bottom
    step = height/len(_MODELS)
    fig.text(.031,top+.014,'Rival',weight='bold',color=_GREY,va='bottom')
    fig.add_artist(Rectangle((.025,bottom),.950,step,facecolor='#E3EFF9',
                             edgecolor='none',zorder=-1))
    for j,(level,left) in enumerate(zip(_LEVELS,(.238,.622))):
        ax = fig.add_axes([left,bottom,.275,height],facecolor='none')
        d = data.loc[level].loc[list(_MODELS)]
        point,lo,hi,p = d[cols].to_numpy(float).T
        dark,pastel = _PAIRS[j]
        fig.text(left,top+.014,f'VaR del {round(level*100)} %',size=11,
                 weight='bold',color=dark,va='bottom')
        right = left+.344
        fig.text(right,top+.014,'Mejora (%)',size=8.5,color=_GREY,
                 weight='bold',ha='right',va='bottom')
        x0,x1 = min(lo.min(),point.min(),0.), max(hi.max(),point.max(),0.)
        margin = (x1-x0)*.076 if x1>x0 else .1
        ax.set_xlim(x0-margin,x1+margin)
        ax.set_ylim(len(d)-.5,-.5)
        ax.set_yticks([])
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5,steps=[1,2,2.5,5,10]))
        ax.xaxis.set_major_formatter(FuncFormatter(
            lambda x,pos: '0' if abs(x)<1.e-12 else f'{x:.4g}'.replace('.',',').replace('-','−')))
        ax.grid(axis='x',color='#DDE5EB',linewidth=.52)
        ax.axvline(0,color=_GREY,ls=(0,(3,2.5)),lw=.95,zorder=1.5)
        ax.set_xlabel('Reducción de la pérdida cuantílica (%)',labelpad=6,color=_GREY)
        rows = np.arange(len(d))
        for i in rows[::2]:
            ax.axhspan(i-.5,i+.5,color='#F5F8FA',zorder=0)
        ax.hlines(rows,lo,hi,color=pastel,lw=2.8,zorder=2)
        for ends in (lo,hi):
            ax.vlines(ends,rows-.12,rows+.12,color=dark,lw=.8,zorder=2)
        significant = (p<=.05)&(point>0)
        ax.scatter(point[~significant],rows[~significant],s=27,marker='o',
                   edgecolors=dark,facecolors='white',linewidths=1.25,zorder=3)
        ax.scatter(point[significant],rows[significant],s=34,marker='D',
                   edgecolors='white',facecolors=dark,linewidths=.45,zorder=3)
        for i,x in enumerate(point):
            y = top-step*(i+.5)
            eq = _MODELS[i]=='E16-EQ'
            if j==0:
                fig.text(.031,y,_MODELS[i],va='center',color=_INK if eq else _GREY,
                         size=8.8,weight='bold' if eq else 'normal')
                fig.text(.092,y,_NAMES[i],va='center',size=9.2,weight='bold' if eq else 'normal')
            fig.text(right,y,_number(x,True),va='center',ha='right',size=8.9,
                     weight='bold' if significant[i] or eq else 'normal',
                     color=dark if significant[i] else _INK)
    fig.text(.031,.065,'Los segmentos muestran intervalos bootstrap puntuales del 95 %. La línea discontinua marca la igualdad de pérdida.',
             va='center',size=8.9,color=_GREY)
    fig.text(.031,.033,'Los rombos indican mejoras con p ajustado por Holm ≤ 0,05. Los círculos corresponden a las demás estimaciones.',
             va='center',size=8.9,color=_GREY)
    return fig


def render(out):
    """Read frozen weights and scored historical comparisons and render both figures."""
    out = Path(out)
    frozen = json.loads((_HOME/'freeze.json').read_text(encoding='utf-8'))
    pairs = pd.read_csv(out/'historical_pairs.csv',float_precision='round_trip')
    with mpl.rc_context(_STYLE):
        _save(_weights(frozen),out/'weights')
        _save(_gains(pairs),out/'gains')
