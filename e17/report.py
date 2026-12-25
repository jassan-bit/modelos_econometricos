"""Optional typesetting for the E17 release. Run python e17/report.py on Linux.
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
root=Path(__file__).resolve().parent
for name,face in [('R','Lato:style=Regular'),('B','Lato:style=Bold')]:
    font=subprocess.check_output(['fc-match','-f','%{file}',face],text=True)
    pdfmetrics.registerFont(TTFont(name,font))
pdfmetrics.registerFontFamily('R',normal='R',bold='B')
w,h=A4
p=Canvas(str(root/'E17.pdf'),pagesize=A4,invariant=1,pageCompression=1)
p.setTitle('E17 y E16-EQ · VaR de Bitcoin | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e17'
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
    write(l,36,'PAPER 5   /   SUPLEMENTO E17',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/e17',9,'B',accent)
    p.linkURL(url,(l,h-821,l+226,h-800),relative=0)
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
def picture(name,y):
    from PIL import Image
    path=root/'results'/name
    a,b=Image.open(path).size
    height=cw*b/a
    p.drawImage(str(path),l,h-y-height,width=cw,height=height)
    return y+height
def pct(x):
    return f"{float(x):+.3f}".replace('.',',').replace('-','−')+' %'
def prob(x):
    return '<0,0001' if float(x)<.0001 else num(x,4)
levels=('0.95','0.99')
samples=[('historical','Histórica'),('extension','Sep.–nov.'),('december','Diciembre')]
comparisons=csvrows('results/vs_E16_EQ.csv')
rows=[]
for part,name in samples:
    rank=csvrows('results/'+part+'_ranking.csv')
    for lvl in levels:
        x=next(t for t in comparisons if t['sample']==part and t['level']==lvl)
        a,b=[next(t for t in rank if t['level']==lvl and t['model']==key) for key in ('E17','E16-EQ')]
        rows.append([name,num(lvl,0,100)+' %',a['rank'],num(a['pinball_bp'],5),b['rank'],
                     num(b['pinball_bp'],5),pct(x['gain_pct']),prob(x['p_holm_EQ_2'])])
assert all(float(x['p_holm_EQ_2'])>.05 for x in comparisons)
def band(y,x,width,label,tint,col):
    rect(l+x,y,width,16,tint)
    write(l+x+5,y+11.3,label,9.5,'B',col)
start(1,'01    /    PESOS Y RESULTADOS','VaR de Bitcoin con pesos por régimen')
y=para(97,'<b>E17 superó numéricamente al promedio E16-EQ en cuatro de seis comparaciones.</b> Ninguna mejora fue significativa después de Holm. E17 obtuvo el primer puesto en la muestra histórica al 95 % y en septiembre–noviembre al 99 %. En diciembre quedó sexto y duodécimo, respectivamente.',10.6,13.7)
section(y+24,'E17 frente a la combinación de tres pesos iguales')
y+=33
band(y,90,127,'E17   ·   Por régimen','#DCF1ED',accent)
band(y,217,127,'E16-EQ   ·   Promedio','#EFE5F4',violet)
y=table(y+16,['Periodo','VaR','Puesto','Pérdida','Puesto','Pérdida','Mejora de E17','p Holm'],rows,
        [54,36,51,76,51,76,98,cw-442],(0,),18.2,9.5)
y=para(y+8,'El puesto corresponde a 19 procedimientos. Se presenta la pérdida cuantílica media en puntos básicos (pb). Una mejora positiva indica que E17 tuvo menor pérdida. Los valores p se ajustan por los dos niveles de cada muestra. Las diferencias se calculan antes de redondear.',9.6,12.5)
y=picture('weights.png',y+6)
section(y+13,'Qué cambia en cada pronóstico')
y=para(y+23,'E17 mide la volatilidad de las 24 horas anteriores con la raíz de la varianza realizada media de seis barras de cuatro horas. Cada barra utiliza 48 retornos de cinco minutos de BTCUSDT al contado de Binance. La mediana y el percentil 90 del ajuste inicial de 2023 separan los tres regímenes.',10.25,13.35)
y=para(y+9,'Se estimaron seis combinaciones con los 2.154 orígenes de validación de 2024. Los pesos se acercaron al promedio uniforme para limitar la inestabilidad. La validación cronológica eligió una intensidad de 20 al 95 % y de 1 al 99 %. En prueba solo cambia el régimen que determina qué pesos se aplican.',10.25,13.35)
print('Página 1',y)
assert y<789
p.showPage()
start(2,'02    /    EVIDENCIA ESTADÍSTICA','E17 frente a los 18 rivales')
y=para(97,'La muestra histórica contiene 3.564 orígenes del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Al 95 % E17 obtuvo una pérdida menor que los 18 rivales. Su ventaja frente al segundo, HAR-QREG, fue de solo 0,019 %. Al 99 % lideró E16-EQ.',10.4,13.5)
pairs=csvrows('results/historical_pairs.csv')
assert len(pairs)==36 and sum(a['decision']=='favorable' for a in pairs)==19
names=['GARCH-t','Simulación histórica','AEWMA-t','GJR-GARCH-t','EGARCH-t','FIAPARCH-t','MS-GARCH-t',
       'GAS-t','CAViaR-SAV','CAViaR-AS','GARCH-EVT','Dynamic POT','CAViaR-EVT','Realized GARCH',
       'HAR-QREG','Combinación inicial','Pesos fijos','Pesos iguales']
rows=[]
for i,name in enumerate(names):
    code=f'E{i}' if i<17 else 'E16-EQ'
    row=[code+'   '+name]
    for lvl in levels:
        x=next(t for t in pairs if t['rival']==code and t['level']==lvl)
        row.extend([pct(x['gain_pct']),prob(x['p_holm'])])
    rows.append(row)
y+=12
off=161
width=(cw-off)/2
band(y,off,width,'VaR al 95 %','#DCF1ED',accent)
band(y,off+width,width,'VaR al 99 %','#EFE5F4',violet)
y=table(y+16,['Rival']+['Mejora de E17','p Holm']*2,rows,[off]+[96,width-96]*2,(0,),17.0,9.45,(18,))
y=para(y+8,'Se aplicó Diebold–Mariano unilateral con HAC a 41 rezagos y corrección de Holm conjunta sobre 36 contrastes por muestra. Al nivel de significancia del 5 % se obtuvieron 12 victorias al 95 % y 7 al 99 % en el histórico. Los valores p de E16-EQ cambian respecto a la primera página porque allí se corrigen dos pruebas.',9.6,12.4)
section(y+22,'Septiembre–noviembre de 2026 · 546 orígenes')
y=para(y+31,'Al 99 % E17 redujo la pérdida frente a E16-EQ en 3,250 %. El valor p unilateral de 0,0481 pasó a 0,0962 al ajustar por los dos niveles. En la familia de 36 pruebas solo se confirmó la mejora frente a E16 al 99 % (p ajustado de 0,0045). Ambos tramos ya se habían analizado antes de proponer E17. La selección retrospectiva limita la interpretación de estas pruebas.',10.1,13.1)
section(y+21,'1–24 de diciembre de 2026 · 144 orígenes')
y=para(y+31,'En este tramo histórico adicional E17 mejoró frente a E16-EQ en ambos niveles, sin victorias significativas ante los 18 rivales. Al 95 % registró 18 excedencias en 144 barras (12,5 %) frente a 7,2 esperadas y Kupiec rechazó la cobertura nominal (p de 0,00046). Las dos excedencias al 99 % fueron consecutivas. Con solo 1,44 esperadas, la inferencia sobre la cola es especialmente frágil.',10.1,13.1)
y=para(y+10,'<b>La evidencia no demuestra superioridad conjunta de E17.</b> El criterio exigía 36 mejoras significativas en una misma muestra.',10.3,13.2)
print('Página 2',y)
assert y<789
p.showPage()
p.save()
