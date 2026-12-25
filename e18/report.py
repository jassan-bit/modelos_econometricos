"""Optional typesetting for the E18 release. Run python e18/report.py on Linux.
Requires the generated tables, ReportLab 4.4.10, pypdf, fontconfig and Lato regular/bold.
Commentary and dates are specific to this research release.
"""
import subprocess,csv
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as hx
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
root=Path(__file__).resolve().parent
for name,face in [('R','Lato:style=Regular'),('B','Lato:style=Bold')]:
    font=subprocess.check_output(['fc-match','-f','%{file}',face],text=True)
    pdfmetrics.registerFont(TTFont(name,font))
pdfmetrics.registerFontFamily('R',normal='R',bold='B')
w,h=A4
from io import BytesIO
stream=BytesIO()
p=Canvas(stream,pagesize=A4,invariant=1,pageCompression=1)
p.setTitle('E18 por nivel · VaR de Bitcoin | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e18'
l=40; r=w-l; cw=r-l
def write(x,y,s,size=10,font='R',color=ink,right=False):
    p.setFillColor(hx(color));p.setFont(font,size)
    (p.drawRightString if right else p.drawString)(x,h-y,s)
def line(y):
    p.setStrokeColor(hx(rule));p.setLineWidth(.65);p.line(l,h-y,r,h-y)
def rect(x,y,width,height,col):
    p.setFillColor(hx(col));p.rect(x,h-y-height,width,height,stroke=0,fill=1)
def para(y,s,size=10.7,lead=14.3):
    st=ParagraphStyle('text',fontName='R',fontSize=size,leading=lead,textColor=hx(ink))
    t=Paragraph(s,st)
    _,ht=t.wrap(cw,700)
    t.drawOn(p,l,h-y-ht)
    return y+ht
def section(y,s):write(l,y,s,13,'B',accent)
def start(n,label,title):
    write(l,36,'PAPER 5   /   SUPLEMENTO E18',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/tree/main/e18',9,'B',accent)
    p.linkURL(url,(l,h-821,l+253,h-800),relative=0)
    write(r,814,f'25 DIC 2026      /      {n} de 2',9,'B',sub,True)
def table(y,headers,data,widths,left=(0,),rh=18,fs=9.3,marked=()):
    widths=[cw*j/sum(widths) for j in widths]
    for i,row in enumerate([headers]+data):
        fill='#E4ECF5' if not i else '#E0F3ED' if i in marked else '#F3F7FA' if i%2==0 else '#FFFFFF'
        rect(l,y,cw,rh,fill)
        x=l
        for k,(s,wide) in enumerate(zip(row,widths)):
            font='B' if i==0 or i in marked or k==0 else 'R'
            sz=fs
            while pdfmetrics.stringWidth(s,font,sz)>wide-10:sz-=.1
            assert sz>7,(s,wide)
            write(x+5 if k in left else x+wide-5,y+rh/2+sz*.34,s,sz,font,accent if i in marked else ink,k not in left)
            x+=wide
        y+=rh
    line(y)
    return y
def csvrows(f):
    with (root/f).open() as file:return list(csv.DictReader(file))
def num(x,prec=3,m=1):
    return f'{float(x)*m:.{prec}f}'.replace('.',',')
def pct(x):
    return f"{float(x):+.3f}".replace('.',',').replace('-','−')+' %'
def prob(x):
    return '<0,0001' if float(x)<.0001 else num(x,4)
levels=('0.95','0.99')
samples=[('historical','Histórica'),('extension','Sep.–nov.'),('december','Diciembre')]
from pypdf import PdfReader, PdfWriter, Transformation
import json
audit=json.loads((root/'results/verification.json').read_text())
rows=[]
joint=[]
coverage=[]
for part,name in samples:
    info=audit[part]
    rank=csvrows('results/'+part+'_ranking.csv')
    cov=csvrows('results/'+part+'_coverage.csv')
    for lvl in levels:
        a=next(t for t in rank if t['level']==lvl and t['model']=='E18')
        k=info['levels'][lvl]
        assert a['rank']==str(k['e18_rank'])
        rows.append([name,num(lvl,0,100)+' %',k['source'],a['rank']+' / 20',num(a['pinball_bp'],5),
                     pct(a['gain_E0_pct']),str(k['numerical_wins'])+'/18',str(len(k['favorable_rivals']))+'/18'])
        c=next(t for t in cov if t['level']==lvl and t['model']=='E18')
        coverage.append([name,num(lvl,0,100)+' %',c['exceptions']+' / '+f"{int(c['n']):,}".replace(',','.'),
            num(c['expected'],2),num(c['rate'],2,100)+' %',*[prob(c['p_'+lab]) for lab in ['uc','ind','cc','dq']]])
    pairs=csvrows('results/'+part+'_joint_pairs.csv')
    rivals=[next(x for x in pairs if x['rival']==rival) for rival in ['E16-EQ','E17']]
    a=info['joint']
    joint.append([name,str(a['e18_rank'])+' / 20',num(a['e18_score_bp'],5),
                  *[z for x in rivals for z in (pct(x['gain_pct']),prob(x['p_holm']))],
                  str(len(a['favorable_rivals']))+'/19'])
assert [info['holm_wins'] for info in audit.values()]==[21,0,0]
start(1,'01    /    RESULTADOS','E18 elige un modelo para cada nivel de VaR')
y=para(98,'<b>E18 compartió el primer lugar al 95 % y al 99 % en la muestra original.</b> Al evaluar el par completo, quedó primero entre 20 procedimientos en esa muestra, quinto en septiembre–noviembre y décimo en diciembre. La ventaja histórica frente a sus dos componentes no fue estadísticamente significativa.',10.8,14.5)
y=para(y+10,'<b>Calendario UTC de BTCUSDT al contado en Binance.</b> La muestra original incluye del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Los otros dos cortes abarcan del 1 de septiembre al 30 de noviembre y del 1 al 24 de diciembre de 2026. Se usan seis barras diarias de cuatro horas sin solapamiento.',10.2,13.5)
section(y+24,'Precisión a cuatro horas en Bitcoin')
y=table(y+34,['Periodo','VaR','Fuente','Puesto','Pérdida (pb)','Vs. E0','Victorias','Con Holm'],rows,
        [70,40,54,53,76,64,58,61],(0,2),20,9.7,(1,2))
y=para(y+8,'Cada pronóstico de E18 coincide exactamente con el de su fuente. La clasificación conserva el empate y ordena las pérdidas cuantílicas sin redondear. Una variación positiva frente a GARCH-t (E0) indica una reducción de la pérdida. Se comparan 18 rivales distintos por nivel y se excluye la identidad del recuento de victorias.',9.7,12.7)
section(y+23,'¿Conviene usar la misma regla en ambos niveles?')
y=para(y+33,'Como análisis secundario, se promediaron las pérdidas del 95 % y del 99 % en cada origen, con el mismo peso. Cada mejora compara el par de E18 con aplicar E16-EQ o E17 en los dos niveles. El ajuste de Holm abarca 19 contrastes por periodo.',10.3,13.5)
y=table(y+10,['Periodo','Puesto','Media (pb)','Vs. E16-EQ','p Holm','Vs. E17','p Holm','Con Holm'],joint,
        [67,48,71,75,53,65,55,63],(0,),21,9.65,(1,))
y=para(y+9,'En el calendario original, la mejora del 0,047 % frente a E16-EQ tiene un intervalo del 95 % de −0,295 % a 0,391 %. Frente a E17, la mejora del 0,260 % tiene un intervalo de −0,051 % a 0,594 %. Ambos intervalos incluyen cero. Los resultados miden precisión predictiva en puntos básicos (pb), sin medir beneficios de una inversión.',10.25,13.5)
section(y+23,'Cómo se construye E18')
y=para(y+33,'<b>Al 95 % se usa E17.</b> El nivel de volatilidad de las 24 horas previas determina los pesos de HAR-QREG, Realized GARCH y CAViaR-AS. En el régimen bajo, Realized GARCH recibe el 67,95 %. En el alto, el mayor peso corresponde a CAViaR-AS con el 58,83 %. Los pesos de E17 se estimaron en la validación de 2024.',10.2,13.5)
y=para(y+8,'<b>Al 99 % se usa E16-EQ.</b> Los mismos tres modelos reciben un tercio cada uno. En los 4.254 orígenes no hubo cruces de cuantiles. La separación mínima entre los niveles fue de 53,98 pb.',10.2,13.5)
y=para(y+10,'<b>Alcance.</b> La elección se hizo después de observar los resultados de los modelos en los tres periodos. Los contrastes son retrospectivos. Para confirmar el desempeño de la regla se necesita un periodo nuevo sin modificar E18.',10.2,13.5)
print('Página 1',y)
assert y<790
p.showPage()
start(2,'02    /    COMPARACIONES Y COBERTURA','Dónde cambia la ventaja de E18')
# Place the generated vector plot on this page after typesetting.
chart_y=90
chart_h=cw*.9
y=para(chart_y+chart_h+3,'En el histórico, E18 obtuvo una ventaja significativa en ambos niveles frente a E0, E3, E4, E5, E6, E7, E10, E11 y E12. Se usó Diebold–Mariano unilateral con HAC a 41 rezagos. Los intervalos puntuales emplean 4.999 réplicas de bloques circulares de 42 barras y semilla 42.',9.6,12.3)
section(y+20,'Excedencias y valores p de las pruebas de cobertura')
y=table(y+29,['Periodo','VaR','Observadas','Esperadas','Tasa','Kupiec','Indep.','Condic.','DQ'],coverage,
        [64,38,68,58,56,55,49,51,51],(0,),16.6,9.25)
y=para(y+6,'En diciembre, el VaR al 95 % fue insuficiente en 18 de 144 barras, frente a 7,2 esperadas. Al 99 % ambas excedencias ocurrieron el 3 de diciembre en barras consecutivas. Con solo 1,44 esperadas, las pruebas asintóticas son frágiles. Independencia y cobertura condicional corresponden a Christoffersen. Los diagnósticos se presentan sin ajuste múltiple.',9.35,11.7)
print('Página 2',y)
assert y<792
p.showPage()
p.save()
stream.seek(0)
doc=PdfReader(stream)
pic=PdfReader(root/'results/comparison.pdf').pages[0]
doc.pages[1].merge_transformed_page(pic,Transformation().scale(cw/720).translate(l,h-chart_y-chart_h))
writer=PdfWriter()
writer.append_pages_from_reader(doc)
writer.add_metadata({'/Title':'E18 · Un procedimiento para cada nivel de VaR','/Author':'Proyecto modelos_econometricos'})
writer.write(str(root/'E18.pdf'))
