"""Optional typesetting for the E20 release. Run python e20/report.py on Linux.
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
p.setTitle('E20 · Valores extremos · VaR de Bitcoin | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e20'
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
    write(l,36,'PAPER 5   /   SUPLEMENTO E20',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/tree/main/e20',9,'B',accent)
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
pairs=csvrows('results/pairs.csv')
calibration=csvrows('results/coverage.csv')
comparisons=[]
stability=[]
coverage=[]
for part,title in samples:
    for c in levels:
        a=audit[part]['levels'][c]
        tests=[x for x in pairs if x['level']==c and x['sample']==part]
        base=next(x for x in tests if x['rival']=='E19')
        cal=next(x for x in calibration if x['level']==c and x['sample']==part and x['model']=='E20')
        level=num(c,0,100)+' %'
        stability.append([title,level,cal['n'],str(a['e20_rank'])+' / 22',num(a['e20_pinball_bp'],5),
                          pct(base['gain_pct']),prob(base['holm8']),str(len(a['favorable_rivals']))+' / 4'])
        coverage.append([title,level,cal['exceptions'],num(cal['expected'],2),num(cal['rate'],2,100)+' %',
                         *[prob(cal['p_'+name]) for name in ('uc','ind','cc','dq')]])
        if part=='historical':
            for b in tests:
                ci='['+num(b['ci_low_pct'],2)+' %, '+num(b['ci_high_pct'],2)+' %]'
                comparisons.append([level,b['rival'],pct(b['gain_pct']),ci,num(b['dm']),prob(b['holm8']),prob(b['holm8_two'])])
assert [v['holm_wins'] for v in audit.values()]==[3,0,0]
start(1,'01    /    PRECISIÓN Y COBERTURA','E20 reduce las excedencias del VaR al 99 %')
y=para(96,'<b>En 3.564 orígenes E20 quedó segundo entre 22 procedimientos en ambos niveles. E19 conservó la menor pérdida cuantílica.</b> E20 superó con significancia a E18, E17 y E16-EQ al 95 %. Al 99 % el VaR medio aumentó 8,73 pb frente a E19 y las excedencias bajaron de 49 a 42. Ninguna mejora de precisión fue significativa a ese nivel.',10.45,13.45)
section(y+21,'Tres de los ocho contrastes favorecen a E20')
y=table(y+29,['VaR','Rival','Mejora','IC 95 % de la mejora','DM','p unilat.','p bilat.'],comparisons,
        [39,54,68,131,48,60,60],(0,1),17.4,9.5,(2,3,4))
y=para(y+6,'Una mejora positiva indica menor pérdida pinball. Se aplicó Diebold–Mariano con HAC de Bartlett a 41 rezagos y Holm a los ocho contrastes al 5 %. La decisión usa el valor p unilateral. La columna bilateral es una sensibilidad. Los intervalos puntuales usan 4.999 réplicas emparejadas de 42 barras y semilla 42.',9.65,12.5)
section(y+20,'Resultados por periodo frente a E19')
y=table(y+28,['Periodo','VaR','Barras','Puesto','Pérdida (pb)','Vs. E19','p Holm','Victorias¹'],stability,
        [65,37,46,48,68,63,56,59],(0,),17.6,9.35)
y=para(y+6,'¹ Victorias significativas de E20 frente a los cuatro rivales. El periodo histórico comprende del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Los dos tramos posteriores son septiembre a noviembre y el 1 al 24 de diciembre de 2026. Las barras de cuatro horas no se solapan.',9.6,12.4)
section(y+20,'Calibración de E20')
y=table(y+28,['Periodo','VaR','Excesos','Esperados','Tasa','Kupiec','Indep.','Condic.','DQ'],coverage,
        [68,38,51,61,53,53,49,52,54],(0,),17.3,9.25)
y=para(y+7,'Los valores p de cobertura se interpretan por separado. En la muestra histórica al 99 %, Kupiec y DQ rechazan en E19 (0,0333 y 0,0047) y dejan de rechazar en E20. Esto no prueba que la calibración sea correcta. En diciembre hay señales de deterioro en ambos niveles, con solo 1,44 excedencias esperadas al 99 %.',9.85,12.8)
print('Page 1',y)
assert y<790
p.showPage()
start(2,'02    /    MÉTODO Y CONTROLES','Qué aporta la calibración dinámica de la cola')
chart_y=94
chart_h=cw*7.5/12
y=chart_y+chart_h
section(y+18,'De la volatilidad prevista a la pérdida extrema')
y=para(y+28,'E20 divide cada pérdida de BTCUSDT al contado de Binance entre la escala estacional prevista por E19. Ajusta una Pareto generalizada a los excesos sobre un umbral. Después de cada cierre ajusta la escala de la cola según la frecuencia y gravedad observadas. Cada pronóstico usa solo barras ya cerradas.',10.3,13.4)
y=para(y+6,'Seis ventanas de 2024 permitieron elegir entre 54 configuraciones por nivel. Los umbrales fueron los percentiles 92,5 y 87,5 para el VaR del 95 % y 99 %, con 291 y 485 excesos de ajuste. En ambos niveles la semivida fue de 24 horas. Los parámetros quedaron fijados antes de evaluar E20.',10.3,13.4)
section(y+21,'Qué cambia al retirar componentes en la muestra histórica')
ab=csvrows('results/ablation.csv')
controls=[]
for key,label in [('E19','E19'),('static','Pareto estática'),('hits_only','Solo frecuencia'),('severity_only','Solo gravedad'),('E20','E20 completo')]:
    cells=[next(a for a in ab if a['sample']=='historical' and a['level']==c and a['variant']==key) for c in levels]
    controls.append([label]+[j for x in cells for j in [num(x['pinball_bp'],5),x['exceptions']]])
y=table(y+30,['Especificación','Pérdida 95 %','Excedencias','Pérdida 99 %','Excedencias'],controls,[148,91,84,91,84],(0,),17.4,9.5,(5,))
y=para(y+7,'Al 99 %, el control que solo responde a la frecuencia logró la menor pérdida de esta tabla con 42 excedencias. Frente a E19 la reducción fue del 0,584 %, con IC puntual del 95 % de −1,17 % a +2,75 %. Es un resultado exploratorio. Los controles se mantienen fuera del ranking principal.',9.85,12.85)
y=para(y+7,'<b>Alcance.</b> E18 coincide con E17 al 95 % y con E16-EQ al 99 %. Holm sobre las seis comparaciones distintas conserva la conclusión. El estudio es retrospectivo porque estas fechas ya se habían utilizado al analizar los modelos anteriores. La evidencia confirmatoria requerirá datos nuevos.',9.85,12.85)
print('Page 2',y)
assert y<790
p.showPage()
p.save()
stream.seek(0)
doc=PdfReader(stream)
pic=PdfReader(root/'results/gains.pdf').pages[0]
doc.pages[1].merge_transformed_page(pic,Transformation().scale(cw/float(pic.mediabox.width)).translate(l,h-chart_y-chart_h))
writer=PdfWriter()
writer.append_pages_from_reader(doc)
writer.add_metadata({'/Title':'E20 · Valores extremos y calibración del VaR de Bitcoin','/Author':'Proyecto modelos_econometricos'})
writer.write(str(root/'E20.pdf'))
