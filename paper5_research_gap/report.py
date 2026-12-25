from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
import pandas as pd
from xml.sax.saxutils import escape
P=Path(__file__).resolve().parent
font='/usr/share/fonts/truetype/dejavu/'
for n,f in [('D','DejaVuSans.ttf'),('DB','DejaVuSans-Bold.ttf')]:pdfmetrics.registerFont(TTFont(n,font+f))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB')
navy=colors.HexColor('#233B50');muted=colors.HexColor('#546778');blue=colors.HexColor('#DCE8F3');green=colors.HexColor('#DDEEE2')
st= getSampleStyleSheet();st.add(ParagraphStyle(name='TitleX',fontName='DB',fontSize=24,leading=30,textColor=navy,spaceAfter=15));st.add(ParagraphStyle(name='HX',fontName='DB',fontSize=16,leading=20,textColor=navy,spaceAfter=10));st.add(ParagraphStyle(name='BodyX',fontName='D',fontSize=10,leading=15,textColor=navy,spaceAfter=9));st.add(ParagraphStyle(name='SmallX',fontName='D',fontSize=8.4,leading=11.5,textColor=navy,spaceAfter=3));st.add(ParagraphStyle(name='SubX',fontName='DB',fontSize=11.5,leading=15,textColor=navy,spaceAfter=6));st.add(ParagraphStyle(name='CaptionX',fontName='D',fontSize=8.5,leading=11,textColor=muted,spaceAfter=8))
S=[]
def p(x,sty='BodyX'):return Paragraph(x,st[sty])
def add(x,sty='BodyX'):S.append(p(x,sty))
def table(rows,widths):
 t=Table([[p(escape(str(y)),'SmallX') for y in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),blue),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F8FA')]),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#ADC5D5')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]));S.append(t);S.append(Spacer(1,10))
def fig(name,w=475):
 im=Image(str(P/'figures'/f'{name}.png'));ratio=im.imageHeight/im.imageWidth;im.drawWidth=w;im.drawHeight=w*ratio;S.append(im)
def page():S.append(PageBreak())
def header(c,d):
 c.setFont('D',8);c.setFillColor(muted);c.drawString(42,A4[1]-29,'PAPER 5 | Investigación econométrica BTCUSDT 4 h');c.setStrokeColor(colors.HexColor('#C6D6E2'));c.line(42,A4[1]-36,A4[0]-42,A4[1]-36);c.drawString(42,28,'Criba de literatura y protocolo candidato | 25 diciembre 2026');c.drawRightString(A4[0]-42,28,str(d.page))
doc=SimpleDocTemplate(str(P/'14_Informe_Cientifico_Final.pdf'),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=50,bottomMargin=44,title='Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value',author='Paper 5 - Jassan Arteta')
add('Paper 5','CaptionX');add('Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value','TitleX');add('Auditoría E0–E21 y propuesta de investigación','SubX')
add('Decisión: <b>no entrenar E22 por regímenes todavía</b>. La literatura ya contiene cambios de régimen, EVT dinámica, modelos de probabilidad de excedencia y combinaciones cuantílicas. El protocolo candidato debe distinguir valor incremental material, imprecisión y equivalencia práctica, manteniendo escala y umbral comparables.')
table([['Evidencia','Resultado'],['Procedimientos','23, incluidos E0–E21 y E16-EQ'],['Literatura','66 registros deduplicados (30 heredados con título/DOI recotejados y 36 nuevos); un preprint, lectura no íntegra'],['Experimento histórico E21','4/4 ganancias numéricas; 0/4 rechazos después de Holm'],['Nueva arquitectura','No se entrenó. Protocolo y márgenes pendientes de aprobación.']],[155,356])
add('Pregunta científica','HX')
add('¿La actualización de la distribución residual de cola proporciona mejor precisión material, más allá de una recalibración estática de volatilidad intradía, y puede identificarse de forma fiable con el número de excedencias disponible al 95 % y al 99 %?')
add('Título aprobado el 25 de diciembre de 2026. Véase el suplemento e22_design para la actualización de la brecha y del protocolo.','CaptionX')
add('Alcance: revisión dirigida de fuentes públicas, no revisión sistemática completa. Sin cuartiles verificados. No se consultaron directamente credenciales Scopus/WoS ni se abrió una muestra futura. El informe acompaña los archivos CSV/XLSX, tablas y protocolo del repositorio.','CaptionX')
page();add('1. Auditoría de resultados existentes','HX')
rank=pd.read_csv(P.parent/'e21/results/ranking.csv')
b=rank.query('sample=="historical" and model in ["E18","E19","E20","E21"]').pivot(index='model',columns='level',values='pinball_bp')
table([['Modelo','Pinball 95% (pb)','Pinball 99% (pb)']]+[[i,f'{row[.95]:.6f}',f'{row[.99]:.6f}'] for i,row in b.iterrows()],[140,185,186])
add('E19 es la referencia fuerte. E21 presenta mínimo histórico, pero al 95% antes de ordenar equivale a 0.9943505752 veces E19. El control de frecuencia al 99% mejora solo 0.1883% frente a la GPD estática; Holm 0.5065. Los cuatro contrastes primarios históricos no son significativos tras Holm.')
fig('F4_margen',470);add('Los intervalos de bootstrap son puntuales, no simultáneos. La banda ±0.10 pb es descriptiva y no es una equivalencia confirmada ni una medida de rentabilidad. En diciembre la precisión de E21 cae a los puestos 22/23 y 20/23.','CaptionX')
add('Datos: 3564 orígenes históricos, 546 extensión y 144 diciembre. Todos ya inspeccionados. Pendientes: panel E17 y E16-EQ diciembre, réplica completa desde ZIP originales.','CaptionX')
page();add('2. Estado del arte y solapamientos','HX')
table([['Estudio / DOI','Implicación'],['Ardia et al. (2019) | 10.1016/j.frl.2018.08.009','MS-GARCH para VaR de BTC. E6 y E17 ya consideran regímenes.'],['Ke et al. (2022) | 10.1016/j.frl.2022.103086','POT dinámico en Bitcoin.'],['Roy (en línea 2023) | 10.1177/22785337221148878','EVT condicional intradía de criptomonedas.'],['Gao et al. (2022) | 10.1016/j.frl.2022.102826','CAViaR con estados de Markov para VaR-ES.'],['Franco y Hotta (2026) | 10.1016/j.frl.2026.111072','Mezcla de distribuciones por régimen. El resumen no separa de los mejores univariados en MCS.'],['Taylor y Yu (2016) | 10.1111/rssa.12176','Logit dinámico de excedencias y EVT.'],['Allen et al. (2025) | 10.1080/01621459.2025.2506194','Calibración de ocurrencia y severidad de la cola, teoría previa.'],['De Luca et al. (2026) | 10.3390/jrfm19120963','Comparación BTC diaria VaR-ES 95/97.5/99; modelos permanecen en MCS.']],[220,291])
add('La novedad de un componente aislado queda descartada como justificación suficiente. No se demuestra que la investigación propuesta sea la primera. La diferenciación candidata es un experimento controlado, específico de BTC intradía, nivel de confianza y márgenes preestablecidos.')
add('Los documentos 04 y 07 registran fuentes y límites; autores, títulos, DOI y nivel de lectura se distinguen de la verificación del cuartil.','CaptionX')
page();add('3. Priorización y robustez de la decisión','HX');fig('F5_prioridad',432)
G=pd.read_csv(P/'06_Clasificacion_Brechas.csv')
table([['ID','Brecha','Puntos','Rango sensibilidad']]+[[r.ID,r.Brecha,f'{r.Puntaje:.1f}',f'{r["Mejor rango sensibilidad"]}–{r["Peor rango sensibilidad"]}'] for _,r in G.head().iterrows()],[40,345,58,68])
add('Juicio multicriterio analítico, no probabilidad Q1. Rango de sensibilidad: pesos iguales y ±25% uno a uno sobre nueve criterios. G01 y G02 mantienen posiciones 1 y 2. El E22 de combinación por régimen queda en G08, 57.5/100.','CaptionX')
page();add('4. Formulación y experimento candidato','HX')
add('E22-A = auditoría de valor incremental, no nuevo modelo entrenado. Probar cuatro controles con la misma escala pronosticada y umbral POT. La probabilidad p de excedencia y los parámetros beta, xi de la GPD generan cuantiles coherentes cuando el cuantil está en la cola.')
table([['Variante','Probabilidad de exceso','Magnitud GPD'],['A00','Estática','Estática'],['A10','Dinámica','Estática'],['A01','Estática','Dinámica'],['A11','Dinámica','Dinámica']],[112,199,200]);fig('F6_diseno',500)
add('Score censurado: -I log(p) - (1-I) log(1-p) - I log g(X). Permite diagnosticar ocurrencia y gravedad bajo el mismo umbral; no es innovación teórica. Contrastar también la referencia recalibrada de E19. La proyección de cuantiles no garantiza calibración.')
add('Pinball: comparar ganancias emparejadas y establecer margen delta > 0 antes de los nuevos datos. Superioridad material si límite inferior excede delta; equivalencia práctica si se rechazan ambas hipótesis de no equivalencia con ajuste por multiplicidad; en otro caso, indeterminado.')
add('No adoptar 0.10 pb como criterio económico sin justificarlo con el director y un objetivo operativo.','CaptionX')
page();add('5. Potencia, aprobación y siguientes pasos','HX')
table([['Escenario previo E21 (260 semanas, 10 920 barras)','Resultado'],['Efecto histórico completo','0.1% potencia conjunta'],['Mitad del efecto histórico','0/5000 simulaciones (no probabilidad cero)'],['Mejora común hipotética 1%','55.28% potencia conjunta'],['MDE común al 80%','1.2872%'],['TOST y factorial E22-A','Potencia no estimada todavía; requiere simulación específica.']],[350,161])
add('No se recomienda recolectar cinco años únicamente para perseguir una mejora diminuta. Fijar primero margen, comparadores, tamaño del estudio y regla de terminación; luego emitir y sellar pronósticos antes de las realizaciones futuras. Si no hay potencia factible, declarar el estudio exploratorio.')
fig('F7_hoja_ruta',500)
add('Revisión crítica provisional: 72/100','SubX');add('La propuesta tiene relevancia y un benchmark útil, pero el riesgo principal es la novedad incremental y la no independencia. Prioridades: revisión completa de artículos próximos, verificación de cuartiles, recuperación de paneles, definición de relevancia económica y simulación de potencia. Aprobación pendiente.')
add('Repositorio: github.com/jassan-bit/modelos_econometricos/tree/main/paper5_research_gap . La matriz completa y el .bib son documentación de trabajo, no una garantía de aceptación.','CaptionX')
doc.build(S,onFirstPage=header,onLaterPages=header)
print('PDF',P/'14_Informe_Cientifico_Final.pdf')
