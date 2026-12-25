"""Reproduce the E18 comparison from the three paired evaluations."""
from pathlib import Path

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from PIL import Image

_SAMPLES = [('historical', 'Calendario original', 3564),
            ('extension', 'Sep.–nov. 2026', 546),
            ('december', '1–24 dic. 2026', 144)]
_SOURCES = {0.95: 'E17', 0.99: 'E16-EQ'}
_MODELS = [f'E{i}' for i in range(17)] + ['E16-EQ', 'E17']
_LABELS = ['GARCH-t', 'Simulación histórica', 'AEWMA-t', 'GJR-GARCH-t',
           'EGARCH-t', 'FIAPARCH-t', 'MS-GARCH-t', 'GAS-t', 'CAViaR-SAV',
           'CAViaR-AS', 'GARCH-EVT', 'Dynamic POT', 'CAViaR-EVT',
           'Realized GARCH', 'HAR-QREG', 'Combinación E15', 'Pesos fijos',
           'Pesos iguales', 'Pesos por régimen']
_INK, _GREY, _PALE = '#16324A', '#465F76', '#F2F6FA'
_GAIN = ['#E5F5F1', '#BDE7DC', '#87CFC2']
_LOSS = ['#FFF0E6', '#FDDBC6', '#F5B59F']
_SAME = '#E8E2F6'


def _read(out, part, n):
    a = pd.read_csv(out / f'{part}_pairs.csv', float_precision='round_trip')
    a = a.set_index(['level', 'rival'])
    if not a.index.is_unique or set(a.index) != {(c, m) for c in _SOURCES for m in _MODELS}:
        raise ValueError(f'{part} requiere 19 pares por nivel.')
    same = (a.status == 'identical')
    if (set(a.index[same]) != set(_SOURCES.items()) or not (a.n == n).all()
            or not np.isfinite(a.gain_pct).all() or (a.loc[same, 'gain_pct'] != 0).any()
            or not a.loc[same, 'p_holm'].isna().all()
            or not a.loc[~same, 'p_holm'].between(0, 1).all()):
        raise ValueError(f'Error en los tamaños de muestra, contrastes o identidades de {part}.')
    return a


def _figure(samples):
    f = Figure(figsize=(10, 9), facecolor='white')
    FigureCanvasAgg(f)

    def label(x, y, s, size=10, color=_INK, bold=False, ha='left'):
        f.text(x, y, s, color=color, fontsize=size, va='center', ha=ha,
               weight='bold' if bold else 'normal')

    def box(x, y, w, h, color):
        f.add_artist(Rectangle((x, y-h/2), w, h, facecolor=color, edgecolor='none', zorder=0))

    label(.030, .957, 'E18 frente a los 19 modelos de referencia', 17, bold=True)
    label(.030, .912, 'Reducción de la pérdida cuantílica media (%) en Bitcoin a cuatro horas. '
          'Los valores positivos favorecen a E18.', 10, _GREY)
    top, step = .786, .033
    x0, panel, width = .298, .228, .108
    label(.030, top+.025, 'Rival', 9.6, _GREY, True)
    label(.104, top+.025, 'Especificación', 9.6, _GREY, True)
    for row, (model, name) in enumerate(zip(_MODELS, _LABELS)):
        y = top - step*(row+.5)
        is_source = model in _SOURCES.values()
        if is_source or row % 2 == 0:
            box(.024, y, .265, step-.002, _SAME if is_source else _PALE)
        label(.030, y, model, 9.2, _INK if is_source else _GREY, True)
        label(.104, y, name, 9.5, bold=is_source)
    end = top - step*len(_MODELS)
    label(.030, end-.025, 'Menor pérdida de E18', 9.5, _INK, True)
    label(.030, end-.057, 'Mejoras con Holm', 9.5, _GREY, True)
    for j, ((_, title, n), data) in enumerate(zip(_SAMPLES, samples)):
        left = x0 + panel*j
        mid = left + width
        label(mid, .866, title, 10.7, _INK, True, 'center')
        count = f'{n:,}'.replace(',', '.')
        label(mid, .839, f'{count} orígenes', 9.2, _GREY, ha='center')
        for k, c in enumerate(_SOURCES):
            x = left + width*k
            center = x + width/2
            label(center, top+.025, f'VaR {round(100*c)} %', 9.6, _GREY, True, 'center')
            col = data.loc[c].loc[_MODELS]
            wins = col.gain_pct > 0
            sig = wins & (col.p_holm <= .05)
            ntests = col.p_holm.count()
            label(center, end-.025, f'{wins.sum()}/{ntests}', 10, _INK, True, 'center')
            label(center, end-.057, f'{sig.sum()}/{ntests}', 9.5, _GREY, True, 'center')
            for i, row in enumerate(col.itertuples()):
                y = top - step*(i+.5)
                v = row.gain_pct
                if row.status == 'identical':
                    box(x, y, width-.002, step-.002, _SAME)
                    label(center, y, 'Idéntico', 9.0, '#604A7F', True, 'center')
                    continue
                intensity = int(abs(v) >= 1) + int(abs(v) >= 5)
                fill = (_GAIN if v > 0 else _LOSS)[intensity] if v else _PALE
                box(x, y, width-.002, step-.002, fill)
                number = f'{v:+.2f}'.replace('.', ',').replace('-', '−') if v else '0,00'
                label(center, y, number, 9.5, _INK, sig.iloc[i], 'center')
                if sig.iloc[i]:
                    label(x+.094, y+.002, '◆', 6.8, _INK, ha='center')
    box(.024, .073, .944, .0014, '#CDDCE4')
    for x, colors, s in [(.030, _GAIN, 'E18 mejora'), (.222, _LOSS, 'E18 empeora')]:
        for i, color in enumerate(colors):
            box(x+i*.017, .051, .016, .017, color)
        label(x+.059, .051, s, 9.2, _GREY)
    box(.431, .051, .017, .017, _SAME)
    label(.456, .051, 'Mismo pronóstico', 9.2, _GREY)
    label(.647, .051, '◆', 7.8, _INK)
    label(.665, .051, 'Mejora con p de Holm ≤ 0,05', 9.2, _GREY)
    label(.030, .022, 'Intensidad según el cambio absoluto (menos del 1 %, del 1 % a menos del 5 %, y 5 % o más). '
          'Holm cubre 36 contrastes por periodo.', 8.35, _GREY)
    return f


def render(out):
    """Draw identical-size vector PDF and indexed PNG without embedded dates."""
    out = Path(out)
    samples = [_read(out, part, n) for part, _, n in _SAMPLES]
    with mpl.rc_context({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'pdf.compression': 9,
                         'savefig.facecolor': 'white', 'savefig.bbox': None}):
        fig = _figure(samples)
        fig.savefig(out / 'comparison.pdf', metadata={'CreationDate': None, 'ModDate': None})
        fig.set_dpi(160)
        fig.canvas.draw()
        image = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:, :, :3])
        image.quantize(colors=224, dither=Image.Dither.NONE).save(
            out / 'comparison.png', dpi=(160, 160), optimize=True)
        fig.clear()
