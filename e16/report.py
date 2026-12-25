"""Optional typesetting for the E16 release. Run python e16/report.py on Linux.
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
p=Canvas(str(root/'E16.pdf'),pagesize=A4,invariant=1,pageCompression=1)
p.setTitle('E16 y E16-EQ · VaR de Bitcoin | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e16'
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
    write(l,36,'PAPER 5   /   SUPLEMENTO E16',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/e16',9,'B',accent)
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
levels=('0.95','0.99')
summary=[]
pairs={}
names={}
for part,sample in [('historical','Histórica'),('extension','Reserva')]:
    for variant,candidate in [('', 'E16'),('_equal','E16-EQ')]:
        base='results/'+part+variant
        rank=csvrows(base+'_ranking.csv')
        data=csvrows(base+'_pairs.csv')
        assert len(data)==32 and len(rank)==34
        names.update({a['model']:a['name'] for a in rank})
        row=[sample,candidate]
        for level in levels:
            a=next(x for x in rank if x['model']==candidate and x['level']==level)
            group=[x for x in data if x['level']==level]
            assert len(group)==16
            for x in group:
                pairs[part,candidate,level,x['rival']]=x
            row.extend([a['rank'],num(a['pinball_bp'],5),
                        str(sum(float(x['gain_pct'])>0 for x in group)),
                        str(sum(x['decision']=='favorable' for x in group))])
        summary.append(row)
assert [r[2::4] for r in summary]==[['2','3'],['2','1'],['1','5'],['1','5']]
weights=csvrows('weights.csv')
start(1,'01    /    RESULTADOS','Dos combinaciones para el VaR de Bitcoin')
y=para(97,'<b>E16 mejoró en 29 de las 32 comparaciones históricas y E16-EQ en 31.</b> Para cada variante, 23 mejoras fueron significativas tras Holm al 5 %. En la reserva, ambas ocuparon el primer lugar al 95 % y el quinto al 99 % en clasificaciones separadas. Ninguna mejora fue significativa en ese tramo.',10.6,13.8)
def bands(y,left_title,right_title,off):
    x=l+off
    width=(cw-off)/2
    for k,title in enumerate([left_title,right_title]):
        rect(x+k*width,y,width,17,['#DCF1ED','#EFE5F4'][k])
        write(x+k*width+6,y+12,title,9.5,'B',[accent,violet][k])
    return y+17
y=bands(y+11,'VaR al 95 %','VaR al 99 %',112)
y=table(y,['Muestra','Variante']+['Puesto','Pérdida','Mejoras','Holm']*2,summary,[59,53]+[43,60,54,44.5]*2,(0,1),17.5,9.2)
y=para(y+7,'Cada variante se evaluó por separado frente a E0–E15. El puesto corresponde a 17 procedimientos. La pérdida cuantílica media se expresa en puntos básicos (pb). Las últimas dos columnas de cada nivel cuentan mejoras numéricas y mejoras significativas entre los 16 rivales.',9.5,12.2)
section(y+21,'Pesos fijados con los 2.154 pronósticos de validación de 2024')
rows=[]
for a in weights:
    if a['variant']=='full':
        rows.append(['E16',num(a['level'],0,100)+' %']+[num(a[k],2,100)+' %' for k in ('E14','E13','E9')])
rows.append(['E16-EQ','Ambos','1/3','1/3','1/3'])
y=table(y+29,['Variante','Nivel','E14 · HAR-QREG','E13 · Realized GARCH','E9 · CAViaR-AS'],rows,[68,53,125,145,124],(0,1),16.8,9.3)
y=para(y+7,'E16 minimiza la pérdida cuantílica de validación con pesos no negativos que suman uno. El control E16-EQ asigna un tercio a cada componente sin estimar los pesos.',9.5,12.2)
y=picture('historical_gains.png',y+3)
y=para(y+5,'<b>La optimización asignó peso cero a E14 en ambos niveles.</b> Aun así, E14 lideró el VaR histórico al 95 %. Los tres componentes se eligieron tras observar la clasificación histórica. El ajuste de Holm no corrige esa selección retrospectiva.',9.8,12.6)
print('Página 1',y)
assert y<791
p.showPage()
start(2,'02    /    CONTRASTES POR RIVAL','¿Cuánto reduce E16 la pérdida cuantílica?')
y=para(97,'La mejora mide la reducción porcentual de la pérdida frente a cada rival. Un signo negativo indica que E16 tuvo mayor pérdida. El tramo histórico comprende del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. La reserva incluye septiembre, octubre y noviembre de 2026.',10.4,13.4)
def pct(x):
    return f"{float(x):+.3f}".replace('.',',').replace('-','−')+' %'
def prob(x):
    return '<0,0001' if float(x)<.0001 else num(x,4)
rows=[]
for j in range(16):
    rival='E'+str(j)
    row=[rival+'   '+names[rival]]
    for level in levels:
        a=pairs['historical','E16',level,rival]
        b=pairs['extension','E16',level,rival]
        assert float(b['p_holm'])==1.
        row.extend([pct(a['gain_pct']),prob(a['p_holm']),pct(b['gain_pct'])])
    rows.append(row)
y=bands(y+13,'VaR al 95 %','VaR al 99 %',134)
y=table(y,['Rival']+['Histórica','p Holm','Reserva']*2,rows,[134]+[68,55,67.5]*2,(0,),19.7,9.55)
y=para(y+8,'Los valores p corresponden al tramo histórico de 3.564 orígenes. En la reserva de 546 orígenes todos los valores p ajustados de E16 fueron 1,0000. Se aplicó Diebold–Mariano unilateral con HAC a 41 rezagos y Holm sobre 32 contrastes por variante y muestra. Los intervalos de la figura usan 4.999 réplicas con bloques de 42 barras.',9.9,13.0)
section(y+24,'El primer puesto de E16-EQ al 99 %')
y=para(y+33,'La combinación de pesos iguales obtuvo 3,36017 pb frente a 3,36261 pb de E13, su rival más cercano. Esa ventaja del <b>0,073 %</b> tuvo un intervalo puntual del 95 % de −1,93 % a 2,18 % y un valor p ajustado de 0,9462. El primer puesto describe la pérdida observada, sin acreditar una ventaja estadística sobre E13.',10.7,14.2)
section(y+24,'Qué permite inferir la reserva')
y=para(y+33,'Al 99 % se observaron cuatro excedencias por variante, frente a 5,46 esperadas. El escaso número de eventos limita la precisión de las pruebas. E9 obtuvo la menor pérdida en ese nivel. La reserva se mantuvo separada y no se usó para elegir los componentes. Sigue siendo una comprobación histórica.',10.7,14.2)
y=para(y+12,'<b>Ninguna variante alcanzó la superioridad global</b> de 32 mejoras significativas. Al corregir conjuntamente las 64 comparaciones históricas de las dos variantes, se mantienen 11 mejoras significativas por variante.',10.7,14.2)
print('Página 2',y)
assert y<791
p.showPage()
p.save()
