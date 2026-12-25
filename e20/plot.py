"""E20 paired improvements and pointwise confidence intervals."""
from pathlib import Path

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, MaxNLocator
import numpy as np
import pandas as pd
from PIL import Image


_PERIODS = [('historical', 'Original', 3564), ('extension', 'Sep.–nov. 2026', 546),
            ('december', '1–24 dic. 2026', 144)]
_PANELS = [(.95, 'E17', '#10696A', '#87CFC5'), (.99, 'E16-EQ', '#774880', '#CDB2DF')]
_RIVALS = ('E19', 'E18', 'E17', 'E16-EQ')
_INK, _GREY = '#16324A', '#465F76'
_STYLE = {'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'pdf.compression': 9,
          'savefig.facecolor': 'white', 'savefig.bbox': None, 'xtick.color': _GREY,
          'xtick.major.size': 0, 'xtick.labelsize': 9, 'axes.axisbelow': True}


def _read(out):
    a = pd.read_csv(out / 'pairs.csv', float_precision='round_trip')
    a = a.set_index(['sample', 'level', 'rival'])
    keys = {(s, c, m) for s, _, _ in _PERIODS for c, *_ in _PANELS for m in _RIVALS}
    if not a.index.is_unique or set(a.index) != keys:
        raise ValueError('Se requieren cuatro rivales por nivel en cada uno de los tres periodos.')
    tests = ['holm8', 'holm8_two', 'holm8_reverse', 'holm6']
    cols = ['gain_pct', 'ci_low_pct', 'ci_high_pct', *tests]
    if (not np.isfinite(a[cols]).all().all() or (a.ci_low_pct > a.ci_high_pct).any()
            or not ((a[tests] >= 0) & (a[tests] <= 1)).all().all()
            or not (a.favorable == ((a.gain_pct > 0) & (a.holm8 <= .05))).all()):
        raise ValueError('Ganancias, intervalos o decisiones de Holm incoherentes.')
    for s, _, n in _PERIODS:
        for c, same, *_ in _PANELS:
            if (not (a.loc[s].n == n).all() or not np.allclose(
                    a.loc[(s, c, 'E18'), cols].to_numpy(float),
                    a.loc[(s, c, same), cols].to_numpy(float), atol=1e-9, rtol=1e-9)):
                raise ValueError(f'Tamaño de muestra o contraste repetido incorrecto en {s}.')
    return a


def _number(v, prob=False):
    if prob:
        if v < .001:
            return '<0,001'
        if .0495 <= v <= .0505 and v != .05:
            return '<0,050' if v < .05 else '>0,050'
        return f'{v:.3f}'.replace('.', ',')
    if v == 0:
        return '0,00'
    txt = f'{v:+.2g}' if abs(v) < .005 else f'{v:+.2f}'
    return txt.replace('.', ',').replace('-', '−')


def _figure(a):
    fig = Figure(figsize=(12, 7.5), facecolor='white')
    FigureCanvasAgg(fig)

    def label(x, y, s, size=10, color=_INK, bold=False, ha='left'):
        fig.text(x, y, s, fontsize=size, color=color, weight='bold' if bold else 'normal',
                 ha=ha, va='center')

    label(.030, .942, 'E20 frente a E19, E18, E17 y E16-EQ en el VaR de Bitcoin a cuatro horas', 16, bold=True)
    label(.030, .877, 'La mejora mide la reducción porcentual de la pérdida cuantílica media. '
          'Los valores positivos favorecen a E20.', 10.6, _GREY)
    bottom, top = .184, .780
    row_count = len(_PERIODS)*len(_RIVALS)
    step = (top-bottom)/row_count
    group = step*len(_RIVALS)
    label(.030, .816, 'Periodo', 10, _GREY, True)
    label(.158, .816, 'Rival', 10, _GREY, True)
    for j, (_, title, n) in enumerate(_PERIODS):
        y = top-group*(j+.5)
        if j % 2 == 0:
            fig.add_artist(Rectangle((.022, y-group/2), .955, group,
                                     facecolor='#F2F6FA', edgecolor='none', zorder=-1))
        label(.030, y+.018, title, 10, _INK, True)
        label(.030, y-.021, f'{n:,} orígenes'.replace(',', '.'), 9.4, _GREY)
        for row, name in enumerate(_RIVALS):
            label(.158, top-j*group-(row+.5)*step, name, 10, _INK, name == 'E19')

    for j, (level, _, dark, pastel) in enumerate(_PANELS):
        left = .226 + j*.388
        right = left+.350
        ax = fig.add_axes([left, bottom, .207, top-bottom], facecolor='none')
        ax.spines[:].set_visible(False)
        label(left, .816, f'VaR del {round(level*100)} %', 12, dark, True)
        label(right-.073, .816, 'Mejora', 9.4, _GREY, True, 'right')
        label(right, .816, 'p Holm', 9.4, _GREY, True, 'right')
        indices = [(s, level, m) for s, _, _ in _PERIODS for m in _RIVALS]
        d = a.loc[indices]
        gain, lo, hi, p = d[['gain_pct', 'ci_low_pct', 'ci_high_pct', 'holm8']].to_numpy(float).T
        sig = d.favorable.to_numpy(bool)
        xmin, xmax = min(0., lo.min(), gain.min()), max(0., hi.max(), gain.max())
        pad = (xmax-xmin)*.072 if xmax > xmin else .1
        ax.set_xlim(xmin-pad, xmax+pad)
        ax.set_ylim(row_count-.5, -.5)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
        ax.xaxis.set_major_formatter(FuncFormatter(
            lambda x, pos: '0' if abs(x)<1e-12 else f'{x:.4g}'.replace('.', ',').replace('-', '−')))
        ax.set_yticks([])
        ax.set_xlabel('Mejora (%)', labelpad=5, color=_GREY, fontsize=9.5)
        ax.grid(axis='x', color='#DCE4EA', linewidth=.55)
        ax.axvline(0, color=_GREY, linewidth=1, linestyle=(0, (3, 2)), zorder=2)
        rows = np.arange(row_count)
        ax.hlines(rows, lo, hi, color=pastel, linewidth=3.5, zorder=3)
        for ends in (lo, hi):
            ax.vlines(ends, rows-.15, rows+.15, color=dark, linewidth=.86, zorder=3)
        ax.scatter(gain[~sig], rows[~sig], s=31, marker='o', edgecolors=dark,
                   facecolors='white', linewidths=1.3, zorder=4)
        ax.scatter(gain[sig], rows[sig], s=42, marker='D', edgecolors='white',
                   facecolors=dark, linewidths=.6, zorder=4)
        for row, v in enumerate(gain):
            y = top-step*(row+.5)
            ink = dark if sig[row] else _INK
            label(right-.073, y, _number(v)+' %', 9.6, ink, sig[row], 'right')
            label(right, y, _number(p[row], prob=True), 9.6, ink, sig[row], 'right')
    label(.030, .077, 'Las barras muestran IC bootstrap puntuales del 95 %. Los rombos indican mejoras '
          'con p ≤ 0,05 tras aplicar Holm a ocho contrastes por periodo.', 9.25, _GREY)
    label(.030, .037, 'Los círculos indican los demás resultados. E18 reproduce a E17 al 95 % y a '
          'E16-EQ al 99 %, de modo que se repiten dos contrastes.', 9.25, _GREY)
    return fig


def render(out):
    """Read pairs.csv and write a deterministic vector PDF and PNG beside it."""
    out = Path(out)
    pairs = _read(out)
    with mpl.rc_context(_STYLE):
        fig = _figure(pairs)
        fig.savefig(out / 'gains.pdf', metadata={'CreationDate': None, 'ModDate': None})
        fig.set_dpi(160)
        fig.canvas.draw()
        image = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:, :, :3])
        image.quantize(colors=224, dither=Image.Dither.NONE).save(
            out / 'gains.png', dpi=(160, 160), optimize=True)
        fig.clear()
