"""Optional typesetting for the E19 release. Run python e19/report.py on Linux.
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
p.setTitle('E19 · HAR estacional · VaR de Bitcoin | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e19'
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
    write(l,36,'PAPER 5   /   SUPLEMENTO E19',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/tree/main/e19',9,'B',accent)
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
        base=next(x for x in tests if x['rival']=='E18')
        cal=next(x for x in calibration if x['level']==c and x['sample']==part and x['model']=='E19')
        level=num(c,0,100)+' %'
        stability.append([title,level,cal['n'],str(a['e19_rank'])+' / 21',num(a['e19_pinball_bp'],5),
                          pct(base['gain_pct']),prob(base['holm6']),str(len(a['favorable_rivals']))+' / 3'])
        coverage.append([title,level,cal['exceptions'],num(cal['expected'],2),num(cal['rate'],2,100)+' %',
                         *[prob(cal['p_'+name]) for name in ('uc','ind','cc','dq')]])
        if part=='historical':
            for b in tests:
                ci='['+num(b['ci_low_pct'],2)+' %, '+num(b['ci_high_pct'],2)+' %]'
                comparisons.append([level,b['rival'],pct(b['gain_pct']),ci,num(b['dm']),prob(b['holm6']),prob(b['holm6_two'])])
assert [v['holm_wins'] for v in audit.values()]==[3,0,0]
start(1,'01    /    LOS SEIS CONTRASTES','E19 mejora el VaR de Bitcoin al 95 %')
y=para(98,'<b>En el calendario original, E19 obtuvo la menor pérdida cuantílica de los 21 procedimientos en los dos niveles.</b> Al 95 % superó significativamente a E18, E17 y E16-EQ. Al 99 % la ventaja fue menor y los tres intervalos incluyeron el cero. Se cumplieron tres de los seis contrastes exigidos para afirmar superioridad en ambos niveles.',10.7,14.25)
section(y+22,'Comparaciones emparejadas sobre 3.564 orígenes')
y=table(y+32,['VaR','Rival','Mejora','IC 95 % de la mejora','DM','p unilat.','p bilat.'],comparisons,
        [39,54,68,131,48,60,60],(0,1),19.4,9.75,(1,2,3))
y=para(y+8,'El valor p unilateral de Holm corresponde al criterio principal, con seis contrastes al 5 %. El bilateral es una sensibilidad. Los intervalos puntuales se obtienen con 4.999 réplicas de bloques de 42 barras y semilla 42. Las ganancias positivas representan una reducción porcentual de la pérdida media frente al rival.',9.7,12.7)
section(y+21,'La ventaja cambia con el periodo')
y=table(y+31,['Periodo','VaR','Barras','Puesto','Pérdida (pb)','Vs. E18','p Holm','Victorias¹'],stability,
        [65,37,46,48,68,63,56,59],(0,),18.6,9.5)
y=para(y+7,'¹ Victorias significativas frente a los tres rivales. El calendario original abarca del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Las otras muestras cubren septiembre–noviembre y del 1 al 24 de diciembre de 2026. Se comparan las mismas barras de cuatro horas sin solapamiento en UTC.',9.65,12.5)
section(y+20,'Calibración del riesgo')
y=table(y+30,['Periodo','VaR','Excesos','Esperados','Tasa','Kupiec','Indep.','Condic.','DQ'],coverage,
        [68,38,51,61,53,53,49,52,54],(0,),17.8,9.3)
y=para(y+8,'Diagnósticos individuales sin ajuste por multiplicidad. En la muestra original al 99 % se produjeron 49 excedencias frente a 35,64 esperadas. Las pruebas de Kupiec y DQ rechazan al 5 %. En diciembre la subestimación afecta a ambos niveles. Con solo 1,44 eventos esperados al 99 %, la inferencia de ese tramo es especialmente frágil.',10.0,13.1)
print('Page 1',y)
assert y<790
p.showPage()
start(2,'02    /    MÉTODO Y ESTABILIDAD','Qué aporta la estacionalidad intradía')
chart_y=94
chart_h=cw*6.8/12
y=chart_y+chart_h
section(y+19,'La regla que se fijó antes de puntuar E19')
y=para(y+29,'El modelo estima la volatilidad de BTCUSDT al contado de Binance a partir de 48 retornos de cinco minutos por barra. Separa 18 combinaciones de horario UTC y tipo de día. Pronostica la logvolatilidad ajustada con medias de las últimas 1, 6 y 42 barras y añade la actividad de los últimos 30 y 60 minutos, el signo de los retornos y una medida de saltos.',10.45,13.7)
y=para(y+8,'Las seis ventanas bimestrales de 2024 aportaron 2.154 pronósticos de validación por configuración. Entre 36 configuraciones por nivel se eligió una distribución t de Student para el 95 % y el cuantil empírico para el 99 %. El ajuste final utilizó 3.876 filas con historia continua. Durante la prueba se mantuvieron los parámetros fijos.',10.45,13.7)
section(y+21,'Qué sucede al retirar componentes')
ab=csvrows('results/ablation.csv')
controls=[]
for key,label in [('no_season','Sin perfil horario y semanal'),('HAR_only','Solo rezagos HAR y perfil horario'),('no_damping','Sin amortiguación de escala')]:
    cells=[next(a for a in ab if a['sample']=='historical' and a['level']==c and a['variant']==key) for c in levels]
    controls.append([label]+[j for x in cells for j in [num(x['pinball_bp'],5),pct(x['gain_E19_over_variant_pct'])]])
y=table(y+30,['Control','Pérdida 95 %','Mejora E19','Pérdida 99 %','Mejora E19'],controls,[171,84,79,84,79],(0,),18.8,9.4)
y=para(y+7,'Comparaciones descriptivas en la muestra original. La mayor diferencia al 95 % se observa al retirar el patrón horario y semanal. Sin amortiguación, la pérdida fue ligeramente menor en ambos niveles. Se conservó la especificación fijada en validación.',9.9,12.9)
y=para(y+9,'<b>Alcance de la evidencia.</b> E18 coincide con E17 al 95 % y con E16-EQ al 99 %. Repetir Holm para las cuatro comparaciones distintas mantiene la conclusión. El contraste de Diebold–Mariano usa HAC de Bartlett a 41 rezagos. La selección es retrospectiva porque las muestras ya se habían evaluado en trabajos previos del proyecto.',10.05,13.15)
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
writer.add_metadata({'/Title':'E19 · HAR estacional para el VaR de Bitcoin','/Author':'Proyecto modelos_econometricos'})
writer.write(str(root/'E19.pdf'))
