"""Optional typesetting for the significance report. Run python e18/significancia/report.py on Linux.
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
p=Canvas(str(root/"Significancia_E18.pdf"),pagesize=A4,invariant=1,pageCompression=1)
p.setTitle('Significación estadística de E18 | Paper 5')
p.setAuthor('Proyecto modelos_econometricos')
ink='#173451';sub='#405C72';accent='#006960';rule='#CCDCE1';violet='#734785'
url='https://github.com/jassan-bit/modelos_econometricos/tree/main/e18/significancia'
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
    write(l,36,'PAPER 5   /   INFERENCIA SOBRE E18',9.3,'B',accent)
    write(r,36,label,9.3,'B',sub,True);line(47)
    write(l,82,title,22,'B')
    line(796)
    write(l,814,'github.com/jassan-bit/modelos_econometricos/tree/main/e18/significancia',9,'B',accent)
    p.linkURL(url,(l,h-821,l+311,h-800),relative=0)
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
def values(x, side):
    return '—' if x['status']=='identical' else prob(x[side])
data=csvrows('contrastes.csv')
summary=csvrows('resumen.csv')
cov=csvrows('cobertura.csv')
P={(d['sample'],d['score'],d['rival']):d for d in data}
counts={(d['sample'],d['score'],d['test']):d for d in summary}
def row(key,level,model):return P[key,level,model]
def historical(level,model):return row('historical',level,model)
def gain(x):return pct(x['gain_pct']) if x['status']!='identical' else 'Idéntico'
names=['GARCH-t','Simulación histórica','AEWMA-t','GJR-GARCH-t','EGARCH-t','FIAPARCH-t','MS-GARCH-t',
       'GAS-t','CAViaR-SAV','CAViaR-AS','GARCH-EVT','Dynamic POT','CAViaR-EVT','Realized GARCH',
       'HAR-QREG','Combinación inicial','Pesos fijos','Pesos iguales','Pesos por régimen']
rivals=[f'E{i}' for i in range(17)]+['E16-EQ','E17']
rows=[]
marked=[]
for idx,(model,label) in enumerate(zip(rivals,names),1):
    record=[model+'   '+label]
    cells=[historical(lvl,model) for lvl in levels]
    for x in cells: record.extend([gain(x),values(x,'holm_one'),values(x,'holm_two')])
    if all(x['status']=='ok' and float(x['holm_two'])<=.05 and float(x['gain_pct'])>0 for x in cells):
        marked.append(idx)
    rows.append(record)
assert marked==[5,8]
start(1,'01   /   PRECISIÓN POR NIVEL','¿A qué modelos supera E18?')
y=para(99,'<b>En la muestra original, E18 redujo significativamente la pérdida en ambos niveles frente a nueve rivales según la prueba unilateral del protocolo.</b> Con la prueba bilateral se mantienen EGARCH-t (E4) y GAS-t (E7), resaltados en la tabla. E18 no demostró una ventaja significativa frente a sus dos componentes.',10.8,14.5)
section(y+25,'Pérdida cuantílica y significación en 3.564 orígenes comunes')
y+=36
left=154
wid=(cw-left)/2
for j,(txt,shade,fg) in enumerate([('VaR al 95 %  ·  E17','#D4EFE9',accent),('VaR al 99 %  ·  E16-EQ','#EFE3F5',violet)]):
    rect(l+left+j*wid,y,wid,19,shade)
    write(l+left+j*wid+6,y+13,txt,10,'B',fg)
y=table(y+19,['Rival']+['Mejora','p unilat.','p bilat.']*2,rows,[left]+[wid-112,56,56]*2,(0,),18.0,9.45,marked)
y=para(y+9,'Un porcentaje positivo indica que E18 tiene menor pérdida que el rival. La prueba unilateral busca una mejora de E18. La bilateral detecta diferencias en ambas direcciones. En cada caso se aplica Holm a los 36 contrastes de la muestra. Se usa el umbral de 0,05 con los valores sin redondear. Un guion indica identidad de los pronósticos.',9.85,12.8)
section(y+24,'Qué cambia al elegir la prueba')
y=para(y+33,'<b>Frente a GARCH-t (E0)</b>, la reducción al 95 % es del 2,986 % y supera ambos contrastes. Al 99 %, la reducción es del 6,826 %. El valor p ajustado pasa de 0,0496 en la prueba unilateral a 0,0993 en la bilateral. La conclusión para ese cuantil depende de la dirección del contraste.',10.3,13.7)
y=para(y+9,'<b>Frente a sus fuentes</b>, E18 coincide con E17 al 95 % y con E16-EQ al 99 %. En el otro nivel mejora un 1,099 % sobre E17 y un 0,062 % sobre E16-EQ. Ninguna de estas dos mejoras es estadísticamente significativa.',10.3,13.7)
y=para(y+10,'BTCUSDT al contado de Binance. Barras de cuatro horas sin solapamiento del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026, UTC. Se usa Diebold–Mariano con varianza HAC de Bartlett y 41 rezagos de calendario.',9.65,12.5)
print('Page 1',y)
assert y<790
p.showPage()
start(2,'02   /   SENSIBILIDAD Y COBERTURA','El primer puesto y la evidencia estadística')
y=para(98,'E18 obtuvo la menor pérdida media de los dos niveles en el calendario original. La ventaja sobre E16-EQ y E17 sigue siendo incierta. Los intervalos de ambas comparaciones incluyen cero. En los dos periodos posteriores, ninguna diferencia de precisión entre E18 y sus rivales fue significativa tras Holm.',10.55,14.1)
section(y+22,'Comparación secundaria del promedio de las dos pérdidas')
rows=[]
for code in ['E0','E4','E7','E13','E14','E15','E16','E16-EQ','E17']:
    x=historical('mean',code)
    interval='['+num(x['ci_low_pct'])+' %, '+num(x['ci_high_pct'])+' %]'
    rows.append([code,gain(x),interval,num(x['dm']),prob(x['holm_one']),prob(x['holm_two'])])
y=table(y+33,['Rival','Mejora','IC 95 % de la mejora','DM','p unilat.','p bilat.'],rows,
          [56,77,147,55,67,67],(0,),17.8,9.45,(8,9))
y=para(y+8,'Selección de nueve rivales. Los valores p se ajustan sobre los 19 contrastes de la puntuación media. Los intervalos son puntuales y provienen de 4.999 réplicas por bloques circulares de 42 barras, con semilla 42. La mejora del promedio puede concentrarse en un solo nivel.',9.65,12.5)
section(y+21,'Cuántas mejoras significativas se mantienen al ampliar el ajuste')
rows=[]
for test,label in [('holm_one','Unilateral · E18 por periodo'),('holm_two','Bilateral · E18 por periodo'),
                   ('holm_two_all_periods','Bilateral · E18 en los tres periodos'),
                   ('holm_two_all_pairs','Bilateral · todos los pares del periodo')]:
    a,b,d=[counts['historical',level,test] for level in [*levels,'mean']]
    def quota(v):return v['favorable']+'/'+v['valid']
    both=len(set(a['rivals'].split())&set(b['rivals'].split()))
    rows.append([label,quota(a),quota(b),str(both),quota(d)])
y=table(y+31,['Familia de Holm','95 %','99 %','Ambos niveles','Promedio'],rows,
          [201,58,58,90,75],(0,),18.5,9.5)
y=para(y+7,'Se cuentan las mejoras del calendario original. Al corregir los 342 pares de pronósticos distintos de los dos niveles, E18 supera a E1 al 95 % y a E4 y E7 al 99 %. Ningún rival aparece en ambas listas. El promedio tiene una familia separada de 190 pares.',9.7,12.6)
section(y+21,'Cobertura del riesgo en los dos periodos posteriores')
y=para(y+31,'Entre septiembre y noviembre de 2026 hubo 546 orígenes. Los diagnósticos de cobertura no rechazaron al 5 %. Del 1 al 24 de diciembre se registraron 18 excedencias en 144 barras al 95 % (12,5 % frente al 5 % nominal). Tras ajustar ocho pruebas de calibración, rechazan Kupiec (p = 0,0032), cobertura condicional (0,0106) y DQ (0,0038).',10.05,13.1)
y=para(y+8,'Al 99 % solo hubo dos excepciones en diciembre y fueron consecutivas. Se rechaza independencia (p ajustado de 0,0460) y DQ, con la cautela que exige una muestra con 1,44 eventos esperados.',10.05,13.1)
y=para(y+10,'<b>Conclusión.</b> El análisis es retrospectivo. E18 se eligió con resultados ya conocidos. El ajuste de Holm no elimina esa selección. La superioridad general requiere evidencia en datos nuevos.',10.4,13.6)
print('Page 2',y)
assert y<790
p.showPage()
p.save()
