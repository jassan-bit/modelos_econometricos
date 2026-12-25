"""Optional typesetting for the historical release. Run python docs/report.py on Linux.
Requires the generated tables, ReportLab 4.4.10, fontconfig and Lato regular/bold.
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
root=Path(__file__).resolve().parents[1]
for name,face in [('R','Lato:style=Regular'),('B','Lato:style=Bold')]:
    font=subprocess.check_output(['fc-match','-f','%{file}',face],text=True)
    pdfmetrics.registerFont(TTFont(name,font))
pdfmetrics.registerFontFamily('R',normal='R',bold='B')
w,h=A4
p=Canvas(str(root/'docs/Paper5_VaR_Bitcoin.pdf'),pagesize=A4,invariant=1,pageCompression=1)
p.setTitle('VaR de Bitcoin a cuatro horas | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos'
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
    write(l,36,'PAPER 5   /   ECONOMETRÍA FINANCIERA',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos',9,'B',accent)
    p.linkURL(url,(l,h-821,l+226,h-800),relative=0)
    write(r,814,f'25 DIC 2026      /      {n} de 4',9,'B',sub,True)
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
    with (root/'tables'/f).open() as file:return list(csv.DictReader(file))
def num(x,prec=3,m=1):
    return f'{float(x)*m:.{prec}f}'.replace('.',',')
def picture(name,y):
    from PIL import Image
    path=root/'figures'/name
    a,b=Image.open(path).size
    height=cw*b/a
    p.drawImage(str(path),l,h-y-height,width=cw,height=height)
    return y+height
a,b=[csvrows('T0'+k+'.csv') for k in ['5_rank95','6_rank99']]
assert a[0]['model']=='E14' and b[0]['model']=='E13' and len(a)==len(b)==16
start(1,'01    /    PRECISIÓN PREDICTIVA','VaR de Bitcoin a cuatro horas')
y=para(99,'<b>HAR-QREG obtuvo la menor pérdida al 95 % y Realized GARCH al 99 %.</b> Cada uno mantuvo el primer puesto en su nivel en 2025 y en enero–agosto de 2026. Ambos incorporan varianza realizada a partir de precios de cinco minutos. La combinación E15 quedó cuarta en los dos niveles.')
section(y+27,'Clasificación de los 16 procedimientos')
y=para(y+37,'Se compara la pérdida cuantílica media en puntos básicos (pb) de una posición larga en BTCUSDT al contado. La mejora relativa tiene como referencia E0. Un valor positivo indica menor pérdida.',10.2,13.4)
rows=[]
for j,(x,z) in enumerate(zip(a,b)):
    row=[str(j+1)]
    for f in [x,z]:row.extend([f['model']+'   '+f['name'],num(f['pinball_bp'],5),num(f['gain_pct'],2)+' %'])
    rows.append(row)
y=table(y+12,['N.º','Modelo al 95 %','Pérdida','Mejora','Modelo al 99 %','Pérdida','Mejora'],rows,[25,137,58,50,135,58,52],(1,4),19.5,9.2,(1,))
y=para(y+11,'Se ordenó por la pérdida antes del redondeo. Cada pronóstico se verificó contra el retorno de las cuatro horas siguientes. El calendario común contiene 3.564 orígenes por nivel y procedimiento.',9.5,12.5)
section(y+27,'Qué permiten concluir las diferencias')
y=para(y+37,'Frente a GARCH-t, E14 redujo la pérdida en 0,33456 pb al 95 % y E13 en 0,24375 pb al 99 %. En las pruebas bilaterales con Holm sobre los 120 pares de cada nivel, los valores p ajustados fueron 0,4318 y 1,0000. Los conjuntos de confianza al 95 % retuvieron 15 y 13 procedimientos, respectivamente.')
y=para(y+9,'<b>La clasificación identifica líderes numéricos.</b> Las pruebas no permiten declarar un ganador estadístico único. La mejora en la puntuación mide precisión y no equivale al rendimiento de una estrategia.',10.4,14)
print(1,y);assert y<789;p.showPage()
start(2,'02    /    COBERTURA','¿Con qué frecuencia se excedió el VaR?')
y=para(99,'Se cuenta una excedencia cuando la pérdida realizada supera el VaR pronosticado. En 3.564 ventanas, las referencias nominales son 178,2 excedencias para el VaR al 95 % y 35,64 para el VaR al 99 %.')
y=picture('F2_cobertura.png',y+8)
section(y+19,'Calibración de los líderes y las referencias')
rows=[]
for f in csvrows('T07_coverage.csv'):
    if f['model'] in ['E0','E9','E13','E14','E15']:
        rows.append([f['model'],num(f['level'],0,100)+' %',f['exceptions'],num(f['rate'],2,100)+' %']+[num(f[x],4) for x in ['p_uc','p_ind','p_cc','p_dq']])
y=table(y+30,['Modelo','VaR','Excesos','Tasa','Kupiec','Indep.','Cob. cond.','DQ'],rows,[57,43,57,55,65,65,74,59],(0,),16,9,(4,8))
y=para(y+9,'Las últimas cuatro columnas muestran valores p individuales. La independencia y la cobertura condicional se evalúan con Christoffersen. DQ usa cuatro rezagos, una constante y el VaR. En E0 al 95 % se rechazan cobertura incondicional, cobertura condicional y DQ al umbral del 5 %.',9.6,12.5)
y=para(y+6,'La falta de rechazo en los líderes de cada nivel y en E15 es compatible con la cobertura nominal. Al 99 % se esperan solo 0,36 pares consecutivos de excedencias bajo independencia, lo que limita la inferencia.',9.6,12.5)
print(2,y);assert y<789;p.showPage()
start(3,'03    /    COMBINACIÓN CONVEXA','E15 y los veinte contrastes principales')
y=para(99,'<b>Dieciocho mejoras numéricas, dos significativas.</b> Se exigieron veinte ganancias positivas y veinte rechazos tras Holm al 5 %. E15 superó a la simulación histórica al 95 % y a EGARCH-t al 99 % tras el ajuste. No alcanzó el criterio de superioridad conjunta.')
y=picture('F4_pesos.png',y+8)
section(y+20,'Diferencia de pérdida del rival menos la de E15')
rows=[]
d=csvrows('T12_primary20.csv')
for i in [0,1,2,3,4,6,7,8,9,10]:
    row=['E'+str(i)+'   '+next(f['name'] for f in a if f['model']=='E'+str(i))]
    for lev in ['0.95','0.99']:
        z=next(f for f in d if f['level']==lev and f['rival']=='E'+str(i))
        row.extend([num(z['gain_bp'],5),num(z['gain_pct'],3)+' %',num(z['p_holm'],5)])
    rows.append(row)
y=table(y+32,['Rival','pb al 95 %','Mejora','p Holm','pb al 99 %','Mejora','p Holm'],rows,[131,65,62,64,65,62,64],(0,),18,9,(2,5))
y=para(y+10,'En verde se señalan los rivales para los que hubo una victoria estadística en uno de los niveles. Se aplicó Diebold–Mariano unilateral con covarianza HAC y Holm conjunto. Los cinco rivales complementarios aportaron diez contrastes adicionales, todos inconclusos.',9.8,13)
section(y+24,'El papel de CAViaR-AS')
y=para(y+34,'E9 obtuvo la mayor ponderación final. Eliminarlo y volver a estimar los pesos en validación elevó la pérdida de prueba en 0,10284 y 0,04532 pb. Aun así, usar únicamente E9 habría reducido la pérdida frente a la combinación en ambos niveles. Los pesos permanecieron fijos durante la prueba.',10,13.5)
print(3,y);assert y<789;p.showPage()
start(4,'04    /    INFORMACIÓN INCREMENTAL','¿Qué añade cada pronóstico a GARCH-t?')
y=para(99,'Se ajustó en validación una regresión cuantílica de recalibración de E0 y se añadió el pronóstico de cada rival por separado. Se compararon las pérdidas en prueba, con la misma muestra y con Holm sobre las 28 hipótesis. Los porcentajes positivos favorecen la ampliación.')
rows=[]
d=csvrows('T09_incremental.csv')
for i in range(1,15):
    row=['E'+str(i)+'   '+next(f['name'] for f in a if f['model']=='E'+str(i))]
    for lev in ['0.95','0.99']:
        z=next(f for f in d if f['level']==lev and f['added']=='E'+str(i))
        row.extend([num(z['gain_pct'],3)+' %',num(z['p_holm'],6)])
    rows.append(row)
y=table(y+13,['Pronóstico añadido','Mejora al 95 %','p Holm','Mejora al 99 %','p Holm'],rows,[146,100,85,100,85],(0,),17,9.1,(9,11,12))
y=para(y+12,'<b>Al 95 %, E9, E11 y E12 aportaron precisión frente a la referencia recalibrada.</b> Solo la ampliación con E9 también quedó por debajo del E0 original. Al 99 %, ninguna incorporación fue significativa tras Holm. E11 y E12 comparten el umbral intermedio. En E11 la dinámica estimada de la forma de la cola fue casi nula.',10.4,13.5)
section(y+25,'Información intradía y alcance')
y=para(y+35,'El control de HAR-QREG que sustituye la varianza realizada por el retorno de cuatro horas al cuadrado permite aislar la fuente intradía en E14. La mejora con precios de cinco minutos fue del 1,83 % y el 6,46 %, con p ajustado de 0,0731 en ambos casos. La evidencia es insuficiente para atribuir la ventaja a la frecuencia de los datos.',10.1,13.5)
section(y+25,'Diseño y comprobaciones')
y=para(y+35,'Se verificaron 88 archivos mensuales de Binance de enero de 2023 a agosto de 2026. Se conservaron las fechas del calendario de aprendizaje automático, incluidas las exclusiones de 2023. La validación tuvo seis bloques bimestrales en 2024. La prueba incluyó del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026, con seis ventanas diarias UTC.',10.1,13.2)
y=para(y+7,'Los parámetros y pesos se fijaron antes de abrir la prueba. La réplica reprodujo los 18 archivos de pronósticos y controles. El informe completo contiene las ecuaciones, fuentes, diagnósticos y limitaciones. La confirmación de un retador nuevo requiere fechas posteriores.',10.1,13.2)
write(l,y+19,'Consultar el informe, las tablas y el código en GitHub',10,'B',accent)
p.linkURL(url+'/blob/main/docs/resultados.md',(l,h-y-25,l+255,h-y-6),relative=0)
print(4,y+19);assert y+19<789;p.showPage();p.save()
