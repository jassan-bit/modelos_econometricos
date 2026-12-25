from pathlib import Path
import pandas as pd, numpy as np, json, re, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent; R=P.parent
def write(name,body): (P/name).write_text(body.strip()+'\n',encoding='utf-8')
def tab(d):
    return '\n'.join(['| '+' | '.join(map(str,d.columns))+' |','| '+' | '.join(['---']*len(d.columns))+' |']+['| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in row)+' |' for row in d.itertuples(index=False,name=None)])
# Corpus: preserve the earlier source documentation and its level of verification.
old=pd.read_csv(R/'literatura/estudios_var_bitcoin.csv').fillna('')
new=json.loads((P/'new_sources.json').read_text())
metadata={r['id']:r for r in json.loads((P/'old_metadata.json').read_text())}
liter=[]
for _,r in old.iterrows():
    year=int(re.search(r'\b(19\d{2}|20\d{2})\b',r['Estudio']).group())
    liter.append(dict(ID=r.ID,Autores=r.Estudio,Año=year,Título=metadata[r.ID]['title'],Revista=metadata[r.ID]['journal'],Cuartil='No verificado',DOI=r.URL.removeprefix('https://doi.org/'),Activo='Ver estudio / método',Frecuencia=r['Frecuencia u horizonte'],Horizonte=r['Frecuencia u horizonte'],Modelo=r.Modelos,EVT='Sí' if re.search('EVT|POT|Pareto',r.Modelos,re.I) else 'No determinado',Regímenes='Sí' if re.search('régimen|MSGARCH|MS-',r.Modelos,re.I) else 'No determinado',VaR95='Registrado' if '95' in r['VaR de interés (%)'] else 'No cotejado',VaR99='Registrado' if '99' in r['VaR de interés (%)'] else 'No cotejado',Backtesting='Ver registro previo',Evidencia=r['Lectura y límites'],Brecha='Contrastar mecanismo específico y evaluación a cuatro horas',Profundidad='Registro heredado; título y DOI recotejados; lectura íntegra no repetida',Fuente=metadata[r.ID]['source']))
seen=set(r['DOI'].lower() for r in liter)
for i,r in enumerate(new,1):
    if r['doi'].lower() in seen and r['doi']: continue
    if r['doi']:seen.add(r['doi'].lower())
    liter.append(dict(ID=f'N{i:02}',Autores=r['authors'],Año=r['year'],Título=r['title'],Revista=r['journal'],Cuartil='No verificado',DOI=r['doi'] or 'Pendiente',Activo=r['asset'],Frecuencia='No cotejada',Horizonte='No cotejado',Modelo=r['model'],EVT='Sí' if re.search('EVT|POT|GPD',r['model'],re.I) else 'No determinado',Regímenes='Sí' if re.search('regímen|MSM|MS-GARCH',r['model'],re.I) else 'No determinado',VaR95='Ver evidencia',VaR99='Ver evidencia',Backtesting='Ver evidencia',Evidencia=r['note'],Brecha='Contraste requerido; alcance del resumen no prueba ausencia',Profundidad=r['depth'],Fuente=r['url']))
L=pd.DataFrame(liter)
L.to_csv(P/'04_Matriz_Literatura.csv',index=False)
pd.DataFrame({'Fecha UTC/local':'2026-12-25','Consulta':json.loads((P/'queries.json').read_text()),'Origen':'Búsqueda web pública','Límite':'Resultados selectivos del buscador; sin recuento exhaustivo de bases'}).to_csv(P/'03_Registro_Busquedas.csv',index=False)
# model matrix
rank=pd.read_csv(R/'e21/results/ranking.csv')
base=rank.query('sample=="historical"').copy()
arch=['GARCH-t','HS','AEWMA-t','GJR-GARCH-t','EGARCH-t','FIAPARCH-t','MS-GARCH-t','GAS-t','CAViaR-SAV','CAViaR-AS','GARCH-EVT','POT dinámico','CAViaR-EVT','Realized GARCH','HAR-QREG','Combinación convexa','Combinación de tres modelos','Combinación por régimen','Especialización por nivel','HAR log-RV y periodicidad + HF','E19 + GPD frecuencia y gravedad','E19 + GPD estática 95 / frecuencia 99']
notes=['Escala paramétrica','Cuantil móvil','Asimetría','Asimetría','Log-varianza','Memoria larga','Dos estados filtrados','Gradiente de densidad','Cuantil directo','Asimetría del cuantil','Filtro escala y cola','Forma dinámica','Umbral CAViaR y GPD','Medición RV','Regresión de cuantiles multiescala','Pesos por nivel fijos','Pesos ajustados','Pesos ex ante por régimen','E17 95; E16-EQ 99','18 celdas por hora/tipo día','Dos mecanismos de corrección','Selección exploratoria sobre ablación E20']
audit=[]
for m,g in base.groupby('model'):
    idx=int(re.match(r'E(\d+)',m).group(1))
    x=g.set_index('level')
    if m=='E16-EQ': a,n='Combinación equiponderada de tres modelos','Control E16'
    else:a,n=arch[idx],notes[idx]
    audit.append({'Modelo':m,'Arquitectura':a,'Innovación/mecanismo':n,'Datos':'BTCUSDT Binance spot','Horizonte':'4 h no solapadas','N':3564,'Pinball 95 pb':x.loc[.95,'pinball_bp'],'Pinball 99 pb':x.loc[.99,'pinball_bp'],'Excedencias 95':int(x.loc[.95,'exceptions']),'Excedencias 99':int(x.loc[.99,'exceptions']),'Significancia':'Consultar inferencia de cada experimento; no deducir del ranking','Limitación':'Retrospectivo; E16–E21 elegidos tras inspección histórica' if idx>=16 else 'Evaluación histórica; no prospectiva'})
A=pd.DataFrame(audit).sort_values('Modelo',key=lambda s:s.str.extract(r'E(\d+)')[0].astype(int))
A.to_csv(P/'01_Matriz_Experimentos.csv',index=False)
# Scores: advisory, evidence-linked analyst assessment, not calibrated probabilities.
crit=['Originalidad','Relevancia','Publicación','Matemática','Viabilidad estadística','Datos','Diferenciación','Reutilización','Cómputo']
w=np.array([20,15,15,10,10,10,10,5,5])
gaps=[
('G01','Decisión por margen de utilidad y potencia, por cuantil','Estadística','R20, R29, R30; N03, N20, N29, N35, N36','E21: 0/4 Holm, 0.005% al 95; MDE 1.287% a 5 años','Ningún modelo nuevo; diferenciar incertidumbre, equivalencia y calibración a 4 h','Margen económico externo; validación independiente; no equivale a nueva teoría', [8,9,8,8,7,10,8,10,10]),
('G02','Ocurrencia frente a severidad bajo escala y umbral comunes','Metodológica','R08, R25; N01,N05,N06,N17,N27,N32','E20/E21: dinámica completa pierde; control frecuencia 99 no significativo','Factorial 2×2 y score censurado en umbral común; comparar contra simple recalibración','Taylor y Allen ya separan frecuencia/severidad; novedad empírica, no conceptual', [7,9,8,9,6,9,7,10,8]),
('G03','Coherencia y calibración simultánea de VaR 95/99','Matemática/estadística','N26, N32; R24','E18 selecciona por nivel; E21 ordena; 35.64 excedencias 99 esperadas','Contraste conjunto en niveles y proyección monotónica','Las pruebas multinivel ya existen; no se ha demostrado aporte adicional',[6,8,7,8,6,10,6,9,9]),
]
gaps += [
('G04','Robustez a cambios estructurales y abstención por incertidumbre','Metodológica','N03,N19,N33; R23','E21 diciembre rango 22/20','Reglas de fallback y validación de deterioro por período','Régimen ya estudiado, riesgo de elegir a posteriori',[7,9,7,7,5,9,7,9,8]),
('G05','Incertidumbre paramétrica de GPD y selección de umbral','Matemática','R07,R25; N07,N34','291/485 excesos de ajuste; umbral distinto por nivel','Propagar incertidumbre a VaR; bootstrap temporal, comparar mismo filtro','Selección por CV ya conocida, umbral 87.5% requiere diagnóstico',[6,8,7,9,6,9,6,8,8]),
('G06','Especialización por nivel de confianza','Empírica','R01,R02,R20; N20,N25','E18 y E21 ya ensayados','Prueba de interacción normalizada, no comparar pb de cuantiles directamente','Ranking dependiente del nivel ya documentado',[4,8,6,7,6,10,4,10,10]),
('G07','Selección causal de umbral POT','Metodológica','R07,N34','E20 rejilla 2024','Validación anidada y estabilidad','POT adaptativo y selección predictiva existentes',[5,7,6,8,5,9,5,8,8]),
('G08','Regímenes de volatilidad y combinación','Empírica','R03,R11,R23; N03,N04','E6/E17 implementados, ningún contraste E17 significativo','Comparar sólo si aporte independiente','Coincidencia fuerte con Franco-Hotta 2026',[3,8,5,7,5,9,3,9,7]),
('G09','Calibración dinámica por frecuencia','Metodológica','N01,N05,N27; R08','E21 99 +0.188% frente GPD estática, Holm .506','Control contra ajuste constante y modelo Bernoulli','No es novedad; ya evaluado E21',[3,8,5,7,5,10,3,10,9]),
('G10','Severidad dinámica y riesgo de cola','Metodológica','N05,N17,N32; R08','E20 gravedad empeora pérdida','Usar score condicional del exceso, no solo pinball','Modelo de marcas ya existente',[4,8,6,8,5,9,4,9,8]),
('G11','VaR-ES conjunto a cuatro horas','Empírica','R11,R20; N14,N20,N21,N24','ES no está en el objetivo primario actual','FZ score y ES backtest con conjunto independiente','Área muy estudiada; 1% escaso',[4,8,6,8,5,8,4,7,7]),
('G12','Periodicidad intradía y días de semana','Empírica','R01; N11,N28,N30,N31','E19 18 celdas, fuerte mejora respecto E18','Comparar E19 sin periodicidad y controles HF','Periodicidad conocida',[3,7,5,6,7,10,4,10,10]),
('G13','Aporte incremental de información externa','Empírica','R12,R18; N03,N09,N14','E21 usa mismos precios, no información externa','Volúmenes/activos externos con UTC verificado','Requiere nuevas fuentes y controles; fuera del núcleo actual',[6,8,7,7,5,5,6,5,6]),
('G14','Backtesting de duraciones y tamaño en muestras pequeñas','Estadística','N26,N29,N36','Diciembre 1.44 excedencias esperadas 99','Simulación nula con dependencia y tamaño; potencia diagnóstica','Backtesting pequeño N ya conocido',[5,8,6,8,7,10,5,9,9]),
('G15','Reproducción transparente de panel de modelos','Reproducibilidad','N09,N35; R20','E17 panel completo faltante, E21 no replicado desde ZIP','MCS 23 modelos y clon limpio; manifiestos','Reproducibilidad necesaria, no suficiente como contribución',[4,8,6,5,8,9,5,10,8])
]
G=pd.DataFrame([dict(ID=i,Brecha=b,Tipo=t,Antecedentes=a,Evidencia=e,Prueba=p,Limitación=l,**dict(zip(crit,s))) for i,b,t,a,e,p,l,s in gaps])
G['Puntaje']=G[crit].to_numpy()@w/10
G=G.sort_values('Puntaje',ascending=False).reset_index(drop=True)
weights=[('base',w),('igual',np.ones(9)*100/9)]
for i,c in enumerate(crit):
 for f in [.75,1.25]:
    a=w.astype(float).copy();a[i]*=f;a*=100/a.sum();weights.append((c+str(f),a))
sens=[]
for name,ww in weights:
    vals=G[crit].to_numpy()@ww/10
    for i,v in enumerate(vals):sens.append({'Escenario':name,'ID':G.loc[i,'ID'],'Puntaje':v,'Rango':int(1+sum(vals>v+1e-9))})
S=pd.DataFrame(sens)
G['Mejor rango sensibilidad']=G.ID.map(S.groupby('ID').Rango.min());G['Peor rango sensibilidad']=G.ID.map(S.groupby('ID').Rango.max())
G.to_csv(P/'06_Clasificacion_Brechas.csv',index=False);S.to_csv(P/'06_Sensibilidad.csv',index=False)
# Exploratory practical intervals: no new inferential claims.
I=pd.read_csv(R/'e21/results/inference.csv').query('family=="primary"').copy()
for delta in [.05,.10,.20]:
 I[f'IC95_puntual_dentro_pm{delta}_pb']=(I.ci_low_bp_42>-delta)&(I.ci_high_bp_42<delta)
I[['sample','level','rival','gain_bp','holm_p_one','ci_low_bp_42','ci_high_bp_42']+[x for x in I if x.startswith('IC95_')]].to_csv(P/'sensibilidad_margen_descriptiva.csv',index=False)
write('01_Auditoria_E1_E21.md',f"""
# Auditoría inicial E0–E21
**25 diciembre 2026 | alcance documental, no réplica integral**
Base Git: 76df4047371f563698287545bf72305eb2f3236e. Árbol recursivo: 408 entradas (376 blobs), sin truncar. Se consultaron README raíz, docs/T03_models.md, docs/resultados.md, docs/plan.md, README E16–E21, plan E19, resultados y manifiestos archivados. No se reejecutaron optimizadores ni todos los cuadernos. Inventario Git adjunto; la verificación E21 previa cubrió 41 archivos. Panel E17 completo y E16-EQ 95 diciembre faltaban en E21; reconstrucción de ZIP Binance pendiente.
Datos spot, 4h sin solapamiento, n=3564 histórico; 546 extensión; 144 diciembre; 2154 validación 2024 y 3960 ajuste. 23 procedimientos (E0–E21 más E16-EQ). Calendarios previamente inspeccionados: exploratorios. E17 ya pondera regímenes, E6 ya es MS-GARCH. E18 ya especializa niveles. E19 periodicidad intradía; E20 frecuencia y gravedad; E21 seleccionó ablaciones retrospectivamente.
{tab(A[['Modelo','Arquitectura','Pinball 95 pb','Pinball 99 pb','Excedencias 95','Excedencias 99']].round(6))}
## Resultados no favorables
E15 no demostró superioridad conjunta; E16-EQ apenas mejora a E13 al 99, E17 no gana significativamente frente E16-EQ, E18 comparte trayectorias, E19 gana frente a E18/E17/E16-EQ al 95 pero no al 99. E20 pierde contra E19 en el histórico y E21 no gana frente E19/E20 después de Holm. E21 95 es 0.9943505751982 × E19 antes de ordenar, de modo que no hay dinámica nueva. Al 99 frecuencia-only mejora 0.188% frente GPD estática y 0.7595% frente E19 recalibrado; Holm 0.506484 en ambos casos. No confundir ausencia de rechazo con equivalencia ni atribuir información externa. El histórico de E19: 178/49 excedencias, E21: 181/42, esperadas 178.2/35.64. Diciembre E21 19/4 de 144 esperadas 7.2/1.44; variabilidad y degradación.
{tab(I[['sample','level','rival','gain_bp','holm_p_one','ci_low_bp_42','ci_high_bp_42']].round(6))}
Los IC son puntuales, no simultáneos; las bandas descriptivas de margen no son TOST ni confirmación. Los cuatro IC históricos están dentro de ±0.10 pb, referencia descriptiva que ya existía, pero no todos en extensión y ninguno debe extrapolarse como equivalencia. Un 0.10 pb equivale a diferente mejora porcentual en cada nivel; no es rentabilidad.
""")
write('02_Protocolo_Revision_Literatura.md',f"""
# Revisión dirigida y trazable (no revisión sistemática completa)
Fecha 25-12-2026. Pregunta: qué evidencia distingue el valor incremental de dinámica de cola de la mera recalibración de escala. Se ejecutaron {len(json.loads((P/'queries.json').read_text()))} ecuaciones de búsqueda pública documentadas (consultas de búsqueda web, no acceso directo a Scopus/WoS). Incluyen Bitcoin/crypto, VaR, EVT, POT, régimen, seasonal, calibration, forecast evaluation, threshold, power. Los resultados de editoriales Elsevier, Wiley, Springer, Taylor & Francis, Oxford, MDPI, RePEc y repositorios fueron seleccionados por relevancia y no representan todas las referencias recuperadas. Sin consulta autenticada de Scopus/WoS/JCR, no se certifica cuartil. No se fabrican recuentos PRISMA ni cobertura de bases. Periodo principal 2020–2026, más métodos seminales anteriores.
Inclusión: artículo empírico de riesgo cripto, mecanismo EVT cuantílico transferible, método de inferencia/calibración necesario; excluir predicción puntual de precios sin aporte metodológico, duplicados de publicación, notas comerciales. Registro previo 30 entradas (incluye preprint) y {len(L)-30} nuevas referencias candidatas de búsqueda. DOI normalizado para deduplicar; las entradas sin DOI confirmado conservan enlace editorial y estado pendiente. No todos son textos íntegros: distinguir evidencia heredada, resumen/extracto y texto abierto en matriz. Se recotejaron títulos y DOI de las 30 referencias heredadas; falta recotejo individual de todos sus resultados, lectura integral, metadatos faltantes y búsqueda de citas hacia adelante/atrás en índices suscritos. No presentar 60 artículos como íntegramente leídos ni brecha como ausencia demostrada.
Siguiente fase: exportar Scopus y WoS con TITLE-ABS-KEY/TS (bitcoin OR cryptocurrenc*) AND ("value at risk" OR VaR OR "expected shortfall") AND ("extreme value" OR quantile OR "regime switch*" OR forecast* OR calibration); ampliar ("tail calibration" OR "forecast equivalence" OR "incremental predictive ability" OR "exceedance probability") AND (forecast* OR financial); revisión doble independiente y DOI; registrar motivos de exclusión y disponibilidad de full text.
""")
write('07_Comparacion_Estado_Arte.md',"""
# Similitud estructural, no por nombres
| Antecedente DOI | Mecanismo establecido | Diferencia candidata / consecuencia |
|---|---|---|
| 10.1016/j.frl.2018.08.009 | MS-GARCH Bitcoin | E6 ya usa estados; E22 por régimen no original |
| 10.1016/j.frl.2022.102826 | MS-CAViaR VaR-ES | régimen+cuantil existe |
| 10.1016/j.frl.2022.103086 | POT dinámico BTC diario | GPD dinámica no es original |
| 10.1177/22785337221148878 | EVT condicional intradía cripto | intradía+EVT no basta |
| 10.1002/for.2929 | benchmark VaR-ES y combinaciones BTC/ETH | añadir control empírico de utilidad, no otro ranking |
| 10.1016/j.frl.2026.111072 | ponderación CDF por régimen 37 criptos | abstract: ventajas pequeñas, MCS no separa mejores univariados; texto no accesible |
| 10.1111/rssa.12176 | logit dinámico para excedencias + EVT | frecuencia dinámica no original |
| 10.1016/j.jbankfin.2012.08.011 | Hawkes/GPD marcas de excesos | ocurrencia y severidad ya separadas |
| 10.1080/01621459.2025.2506194 | tail calibration ocurrencia y severidad | aplicar al riesgo intradía, no adjudicar teoría nueva |
| 10.1016/j.ijforecast.2013.07.014 | pruebas multinivel | evaluación 95/99 conjunta no novedosa sola |
| 10.1016/j.ijforecast.2024.12.002 | GRF para VaR 105 criptomonedas, código público | comparador fuerte si se extiende objetivo |
| 10.3390/math14040624 | Stacked ML-GARCH en Bitcoin | comparador cercano al grupo de investigación; no replicar sin cotejar diseño |
| 10.1093/jjfinec/nbac034 | periodicidad en volatilidad/liquidez cripto | E19 captura patrón conocido |
| 10.12660/rbfin.v24n1.2026.97569 | escala no lineal y VaR-ES | mejor score no implica superioridad DM |
| https://www.mdpi.com/1911-8074/19/12/963 | seis modelos diarios, 95/97.5/99; todos en MCS | ya discute complejidad vs significancia, futuro estado-dependiente; DOI 10.3390/jrfm19120963, autores verificados |
| 10.5604/01.3001.0014.5726 | tamaño del backtest con muestras pequeñas | potencia y tamaño se han estudiado; no basta registrarlos |
Conclusión: los elementos aislados, combinaciones y cautela estadística tienen precedentes. La hipótesis candidata es una investigación empírica de utilidad incremental condicionada por horizonte/cuántiles, controlando la recalibración, descomponiendo mecanismos y declarando márgenes y potencia prospectiva. No encontramos en la búsqueda dirigida una reproducción exacta de este protocolo de cuatro horas; la ausencia de coincidencia no demuestra originalidad.
""")
write('09_Seleccion_Brecha_Optima.md',f"""
# Priorización y decisión (provisional)
{tab(G[['ID','Brecha','Puntaje','Mejor rango sensibilidad','Peor rango sensibilidad']])}
Puntajes 0–10 son juicio analítico, no evidencia empírica de publicación. Justificación por fila: antecedentes, resultados propios, prueba y limitación. 0 = no viable/antecedente exacto, 5 = parcial/condicionado, 10 = soporte fuerte; se penaliza solapamiento directo, evidencia no independiente y poder limitado. Ponderaciones 20/15/15/10/10/10/10/5/5; 20 escenarios (base, igualitaria, ±25% una a una, normalizadas). No se interpreta como probabilidad Q1. Los cinco primeros son provisionales y deben someterse a revisión del director.
## Brecha candidata
**¿Cuándo la dinámica residual de cola añade utilidad predictiva económicamente relevante, más allá de recalibración estática y escala intradía, para VaR 95/99 y bajo escasez de extremos?** La dificultad real es distinguir equivalencia práctica, imprecisión y superioridad con datos dependientes. No se afirma que literatura ignore ninguno de esos componentes. El foco combina G01 y G02 en un diseño anidado de controles y pruebas de utilidad.
A: artículo exploratorio con E0–E21 (viable y honesto, novedad limitada si solo ranking). B: E22 régimen (no autorizar; E17 y Franco-Hotta se solapan). C: reformulación orientada a utilidad y discriminación de mecanismos (recomendada). No entrenar nueva arquitectura ahora. Proponer E22-A como auditoría de información incremental y diseño, no modelo entrenado.
Título aprobado: **Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value**.
Aporte matemático candidato: identidad de escala y sensibilidad explícita de la función de cuantiles a probabilidad/escala/forma, score censurado coherente de ocurrencia y magnitud, comparación de utilidad por márgenes. Todo debe referenciar teoría previa. Contribución econométrica empírica: aislar valor de mecanismos bajo el mismo filtro y umbral. Contribución estadística: decisiones preespecificadas e incertidumbre robusta a dependencia. Impacto: evitar complejidad no justificada y alertar sobre cola escasa, no garantía de reducir pérdidas monetarias.
""")
write('10_Formulacion_Matematica.md',r"""
# Diseño matemático (borrador, no implementado)
L_t = -10^4 log(P_{t+4h}/P_t), sigma_t>0 medible respecto a F_t. Para una distribución común seleccionar una única escala E19 antes de evaluación, no mezclar escalas dependientes del nivel. Z=L/sigma; umbral u fijo en unidades estandarizadas, seleccionado en desarrollo y común a todos los controles. I=1{Z>u}, p_t=P(I=1|F_t). Condicional a I=1, X=Z-u ~ GPD(beta_t,xi_t), beta>0, soporte 1+xi X/beta>0. Para c con p_t>1-c:
q_t(c)=sigma_t [u+beta_t/xi_t((p_t/(1-c))^xi_t-1)] (límite xi=0: sigma[u+beta log(p/(1-c))]).
Si p_t<=1-c, el cuantil queda en el cuerpo; se exige distribución empírica condicional bajo u o descartar la extrapolación con regla preestablecida, nunca extrapolar fuera de dominio. Con p, beta, xi comunes y soporte válido, derivada dq/dc=sigma beta (p/(1-c))^xi/(1-c)>0. dq/dlog(p)=sigma beta (p/(1-c))^xi; confusión con cambios de beta; q depende de ambos. E21 95=c0*E19 95 preordenación; una recalibración multiplicativa idéntica no añade un predictor independiente (colinealidad perfecta).
## Control factorial
A00: p constante y GPD fija; A10: p_t dinámico, beta fija; A01: p fijo, beta_t dinámica; A11: ambos dinámicos. xi fijo inicialmente; control B: E19 recalibración simple; E20/E21 archivados como referencias, E0/E6/E11/E12/E13/E14/E17. Una familia de ecuaciones discretas candidata: logit p_{t+1}=a+b logit p_t+d(I_t-p_t), |b|<1; log beta_{t+1}=e+f log beta_t+g*I_t*s_t, |f|<1, score acotado de GPD; beta>0. Condiciones, estimación, bounds y regla para ausencia de excesos deben congelarse antes de predicción; proponer ajuste con likelihood censurado, no optimizar sobre prueba.
Score censurado en umbral común (minimizar): S=-I log p-(1-I)log(1-p)-I log g_GPD(X;beta,xi). Factoriza log-probabilidad de ocurrencia y log-densidad condicional. Para observaciones no excedentes el valor de X no se evalúa. Es estrictamente propio para la distribución censurada si está bien especificada, no para cuerpo completo. Los scores de magnitud solo sobre el mismo conjunto de excedencias, no umbrales variables por competidor. Ver Taylor (2016), Chavez-Demoulin y McGill (2012), Allen et al. (2025); fórmula estándar, no novedad teórica. Si xi>=1 ES infinito; excluir ES del objetivo primario.
Pinball S_c(q,L)=(L-q)(c-1{L<q}), d_t=S_c(B)-S_c(A); para qA>qB, S_c(A)-S_c(B)=integral desde qB a qA de (1{L<=v}-c) dv. El esperado es integral de F(v)-c, de modo que un VaR más conservador no garantiza mejor score ni cobertura. Normalizar ganancias por media del benchmark fijada en desarrollo, no comparar pb absolutos entre niveles para interacción.
""")
write('11_Protocolo_Experimental_Confirmatorio.md',"""
# Protocolo confirmatorio propuesto (pendiente de aprobación y congelación)
No entrenar E22 ni emitir pronósticos en vivo ahora. E0–E21 y todos los datos hasta 25-12-2026 00 UTC son histórico inspeccionado. 2024 6 cortes expansivos para ajuste de nuevos controles, 2025/2026 solo diagnóstico exploratorio. Si se reentrena antes de confirmación, documentar fecha/base, reevaluar íntegramente y no usar calibración/test futuros. Preparar pipeline con UTC, 4h no solapadas, hash del ZIP y del pronóstico emitido antes del cierre, política de fallos/obligatorio registrar todos los orígenes. Congelar pesos, thresholds, escala, límites de parámetros y comparadores antes de abrir nuevas realizaciones.
## Contrastes
Primarios confirmatorios candidatos: A10 vs A00 al 95/99 y A11 vs A10 al 95/99, cuatro contrastes direccionales con Holm al 5%; si la hipótesis de utilidad principal cambia, reemplazar CON prerregistro, no añadir tras mirar datos. B recalibrado contra A10/A11 y E19/20/21, secundarios Holm en familia separada. Calibración: Kupiec, Christoffersen, DQ, duración y prueba multilevel con simulación a N pequeño. Score censurado ocurrencia y tamaño sobre común umbral como métricas diagnósticas predefinidas; no inferir mejora de calibración comparando p-valores aislados. Comparar MCS de 23 si recuperados paneles, no inferir equivalencia de retención MCS. Regímenes definidos por cortes de volatilidad de desarrollo; no usar estados suavizados ni agrupamiento ex post.
## Márgenes y decisiones
Ganancia d>0 significa mejor. Margen delta>0 debe justificarse ex ante con pérdida cuantílica y criterio operativo (por ejemplo severidad/penalización) acordado con director. 0.10 pb es umbral DESCRIPTIVO previo, no margen económico validado. Probar candidatos 0.05, 0.10, 0.20 pb solo como sensibilidad exploratoria. Para inferencia TOST equivalencia: H0: mu<=-delta OR mu>=delta, H1: |mu|<delta. Dos pruebas unilaterales al nivel ajustado; IC 90% al 5% no ajustado, adoptar bandas simultáneas o Holm sobre max(p1,p2). Superioridad práctica exige límite inferior >delta, no solo >0; inferioridad práctica simétrica, indeterminado en otro caso. No proclamar equivalencia por falta de significancia. Comparaciones de 95/99 en escala relativa fijada previamente y contraste interacción predefinido.
## Potencia y regla de parada
E21 previo: 5000 réplicas, semilla 42, bloques 18/42/84, 260 semanas 10920 barras, potencia conjunta .001 para efecto histórico completo y 0/5000 mitad, 0.5528 para mejora hipotética 1%, MDE conjunta 1.2872%. Esto NO determina potencia de TOST ni del factorial. Ejecutar simulaciones específicas antes de aprobar E22-A; medir potencia de superioridad y equivalencia, tamaño bajo nula y cambios de régimen. Fijar N y fecha final por potencia >=80% conjunta y viabilidad, no detenerse al lograr p<.05. Si no hay N viable: declarar estudio no confirmatorio, reducir número de hipótesis solo antes de datos nuevos, o detener diseño. Datos nuevos se recolectarán únicamente tras fecha formal de congelación; no existen aún resultados prospectivos.
## Auditoría
Clon limpio, datos Binance con checksums, CAs y origen UTC verificados, recuperar panel E17 y E16-EQ, verificar fórmula y prefijo en 9 cortes, semilla 42, bloquear versiones y hash de artefactos. CPU suficiente para controles simples; los tiempos de una nueva réplica no se midieron. Fracaso: ausencia de mejora material o de potencia/identificación; conservar todo.
""")
write('12_Evaluacion_Revisor_Q1.md',"""
# Evaluación de revisor simulado (juicio provisional, no dictamen editorial)
Originalidad 12/20 (solapamiento fuerte), relevancia 13/15 (riesgo extremo y complejidad), matemática 11/15 (formulación conocida; no teorema nuevo), rigor estadístico 11/15 (Holm, bloques, potencia; falta margen y simulación TOST), diseño 10/15 (retrospectivo, muestra nueva pendiente), reproducibilidad 7/10 (panel y replay incompletos), claridad 8/10. Total: 72/100. Puntuación orientativa de propuesta actual, no probabilidad de aceptación.
Objeciones: ¿qué aporta frente Franco-Hotta, Ke, Taylor y Allen? ¿Por qué usar umbrales 87.5%/92.5% para cola? ¿Cómo separar escala de frecuencia? ¿Cómo identificar información incremental con E21 colineal al 95? ¿Cuánto importa 0.1 pb? ¿Validez fuera de una exchange? ¿Cómo reducir selección tras observar E1–E21? Respuesta: diseño controlado con umbral común, distribución censurada, márgenes justificados y validación temporal independiente; adicionalmente revisión completa y análisis de potencia. Sin ello riesgo alto de rechazo por escasa novedad y ausencia de demostración confirmatoria. Revistas candidatas International Journal of Forecasting, Journal of Empirical Finance, Quantitative Finance, Finance Research Letters según alcance, sin alegar cuartil vigente ni garantía.
""")
titles={
'G01':'Power-aware evaluation of four-hour Bitcoin tail-risk forecasts',
'G02':'Separating exceedance occurrence and severity in intraday Bitcoin tail forecasts',
'G03':'Coherent multilevel calibration of intraday Bitcoin value-at-risk',
'G04':'Regime-dependent degradation and robust fallback in Bitcoin risk forecasts',
'G05':'Threshold and parameter uncertainty in intraday Bitcoin extreme quantiles'}
chunks=['# Cinco propuestas (según ranking, no autorizan entrenamiento)']
for _,r in G.head(5).iterrows():
    chunks.append(f"""## {r.ID} — {titles.get(r.ID,r.Brecha)}
**Problema y gap candidato**: {r.Brecha}. {r.Evidencia}. Antecedentes: {r.Antecedentes}.
**Pregunta e hipótesis**: ¿{r.Prueba.lower()} permite mejora material frente al control más parsimonioso? H0 no hay utilidad material; H1 utilidad positiva más allá de margen acordado; secundarias, calibración y estabilidad. Objetivo general: evaluar con controles pareados; específicos: identificar mecanismo, estimar incertidumbre, contrastar fuera de muestra.
**Novedad y contribución**: {r.Prueba}. {r.Limitación}. Matemática: usar definiciones coherentes, descomposición de pérdidas o parámetros según propuesta; econometría: control igual de escala; empírica: horizonte 4h y niveles 95/99 con orígenes comunes.
**Diseño**: datos BTCUSDT 5m/4h ya archivados para diagnóstico; disponer de nuevas barras para confirmación. Base E19, E20, E21, controles de mismo filtro, comparadores próximos. Pinball, cobertura, DQ, DM/HAC y Holm; bootstrap sensibilidad; potencia específica. Recursos CPU; no hay tiempo medido para nueva ejecución, planificación de días para diseño y meses/años para confirmación según potencia. 
**Revisor y riesgo**: {r.Limitación}. Refutar si IC descarta beneficio material o es insuficiente para distinguirlo; declarar indeterminado si intervalo ancho. Revistas candidatas Journal of Empirical Finance, International Journal of Forecasting, Finance Research Letters, sin verificar cuartil vigente. Puntaje exploratorio {r.Puntaje:.1f}/100.""")
write('08_Cinco_Propuestas_Cientificas.md','\n\n'.join(chunks))
# Bib entries only when title and author verified in current extraction; other rows have DOI in matrix.
bib=[]
for r in new:
 if r['doi'] and 'cotejar' not in r['authors'].lower():
    idx=L.loc[L.DOI==r['doi'],'ID']
    if idx.empty:continue
    name=r['authors'].replace(';',' and')
    bib.append('@article{'+idx.iloc[0]+',\n  author = {'+name+'},\n  title = {'+r['title']+'},\n  year = {'+str(r['year'])+'},\n  journal = {'+r['journal']+'},\n  doi = {'+r['doi']+'},\n  url = {'+r['url']+'}\n}')
for _,r in L[L.ID.str.startswith('R')].iterrows():
 name=re.sub(r'\s*\(.*$', '', r.Autores).replace(' et al.',' and others').replace(' y ',' and ').replace(', ',' and ')
 typ='misc' if r.ID=='R22' else 'article'
 bib.append('@'+typ+'{'+r.ID+',\n  author = {'+name+'},\n  title = {'+r.Título+'},\n  year = {'+str(r.Año)+'},\n  journal = {'+r.Revista+'},\n  doi = {'+r.DOI+'},\n  url = {'+r.Fuente+'}\n}')
write('13_Referencias.bib','% Bibliografía de trabajo: autores de registros heredados abreviados según matriz; completar metadatos antes de publicación.\n\n'+'\n\n'.join(bib))
write('README.md',f"""
# Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value

Paper 5 | criba de brecha y propuesta de protocolo
25 diciembre 2026. **Borrador de decisión. E22 no entrenado.**
Registros: {len(L)} candidatos bibliográficos (30 heredados + {len(L)-30} nuevos), niveles de evidencia explícitos, no revisión sistemática ni 60 textos íntegros. Fuentes públicas; Scopus/WoS/JCR no verificados.
[Auditoría](01_Auditoria_E1_E21.md) | [Matriz experimental](01_Matriz_Experimentos.csv) | [Registro de búsquedas](03_Registro_Busquedas.csv) | [Literatura](04_Matriz_Literatura.csv) | [Brechas](06_Clasificacion_Brechas.csv) | [Comparación](07_Comparacion_Estado_Arte.md) | [Selección](09_Seleccion_Brecha_Optima.md) | [Matemática](10_Formulacion_Matematica.md) | [Protocolo](11_Protocolo_Experimental_Confirmatorio.md) | [Revisor](12_Evaluacion_Revisor_Q1.md)
Recomendación: G01+G02, evaluación de valor incremental con escala común, descomposición, margen y potencia, no otra combinación por régimen. Validación independiente y aprobación del director pendientes.
Para regenerar datos y gráficos: python paper5_research_gap/build.py (requiere pandas, numpy, matplotlib y fuente histórica incluida en Git). Las matrices XLSX y el informe se exportan por separado; CSV canónico. No se modificaron resultados E0–E21.
""")
# Figures (observed/candidate counts and advisory rank; use pastel)
plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'figure.dpi':125,'axes.titleweight':'bold','axes.labelsize':10})
colors=['#A9C9E8','#C6DFCB','#F2C6C2','#E6D5A7','#D6C9E9']
def save(fig,name):
 fig.tight_layout();fig.savefig(P/'figures'/f'{name}.pdf',bbox_inches='tight');fig.savefig(P/'figures'/f'{name}.png',dpi=220,bbox_inches='tight');plt.close(fig)
fig,ax=plt.subplots(figsize=(8,3.4))
v=L.groupby(['Año',L.Profundidad.str.startswith('Registro heredado')]).size().unstack(fill_value=0).sort_index()
v.columns=['Nuevos','Heredados'] if len(v.columns)==2 else v.columns
v.plot(kind='bar',stacked=True,color=colors[:2],ax=ax);ax.set_title('Años de los registros seleccionados (no producción científica total)');ax.set_ylabel('Registros');ax.set_xlabel('Año');ax.legend(frameon=False);save(fig,'F1_anios')
fig,ax=plt.subplots(figsize=(7,3.5));G.Tipo.value_counts().plot.barh(ax=ax,color=colors[0]);ax.set_ylabel('Tipo de brecha');ax.set_xlabel('Candidatas');ax.set_title('Clasificación de 15 oportunidades');save(fig,'F2_tipos')
fig,ax=plt.subplots(figsize=(8,5));im=ax.imshow(G[crit].to_numpy(),cmap='BuPu',vmin=0,vmax=10,aspect='auto');ax.set_xticks(range(len(crit)),crit,rotation=45,ha='right');ax.set_yticks(range(len(G)),G.ID);fig.colorbar(im,ax=ax,label='Juicio 0–10');ax.set_title('Mapa multicriterio (puntuación asesorada)');save(fig,'F3_mapa')
fig,ax=plt.subplots(figsize=(8,4.3));xx=I.query('sample=="historical"');y=np.arange(len(xx));ax.errorbar(xx.gain_bp,y,xerr=[xx.gain_bp-xx.ci_low_bp_42,xx.ci_high_bp_42-xx.gain_bp],fmt='o',color='#476A8C',ecolor='#91B8DA',capsize=4);ax.axvspan(-.1,.1,color='#C6DFCB',alpha=.35,label='±0.10 pb descriptivo');ax.axvline(0,color='gray',lw=.8);ax.set_yticks(y,[f"{r.rival} / {int(r.level*100)}%" for r in xx.itertuples()]);ax.set_xlabel('Ganancia E21 (pb); IC95% puntual');ax.set_title('Precisión histórica frente a los dos rivales');ax.legend(frameon=False,loc='upper right');save(fig,'F4_margen')
fig,ax=plt.subplots(figsize=(8,5.4));gg=G.iloc[::-1];ax.barh(gg.ID,gg.Puntaje,color=[colors[1] if i in ['G01','G02'] else colors[0] for i in gg.ID]);ax.set_xlim(0,100);ax.set_xlabel('Puntaje ponderado (juicio /100)');ax.set_title('Priorización: no es probabilidad de publicación');save(fig,'F5_prioridad')
for filename,title,labels in [('F6_diseno','Propuesta de controles, no implementada',['Escala E19\ncomún','Umbral POT\ncomún','A00 / A10\nA01 / A11','Ocurrencia /\nseveridad','Pinball / margen /\npotencia']),('F7_hoja_ruta','Secuencia de investigación',['Criba\nbibliográfica','Validación\nde fuentes','Aprobación\nde margen','Simulación\nde potencia','Congelación','Datos\nindependientes'])]:
 fig,ax=plt.subplots(figsize=(9,2.4));ax.axis('off');ax.set_title(title,loc='left');forbidden=False
 for i,label in enumerate(labels):
    x=(i+.5)/len(labels);ax.text(x,.48,label,ha='center',va='center',fontsize=9,wrap=True,bbox=dict(boxstyle='round,pad=.6',fc=colors[i%5],ec='none'),transform=ax.transAxes)
    if i<len(labels)-1:ax.annotate('',xy=((i+1)/len(labels)+.012,.48),xytext=((i+1)/len(labels)-.012,.48),xycoords='axes fraction',arrowprops=dict(arrowstyle='->',color='#64748B'))
 save(fig,filename)
def category(row):
 m=row['Modelo'].lower()
 if any(x in m for x in ['evt','pot','gpd','pareto','hawkes','extreme']): return 'EVT / cola'
 if any(x in m for x in ['backtest','mcs','calibración','evaluación','comparación de precisión']): return 'Inferencia / validación'
 if any(x in m for x in ['periodicidad','estacionalidad']): return 'Periodicidad'
 if any(x in m for x in ['caviar','quantile','cuantíl','cuantil','cuantílica','mcqrnn','combinación','expectil']): return 'Cuantiles / combinación'
 if any(x in m for x in ['garch','gas','stochastic','volatilidad','ewma','riskmetrics']): return 'Escala / volatilidad'
 return 'Otros'
fig,ax=plt.subplots(figsize=(7.6,3.6));L.apply(category,axis=1).value_counts().sort_values().plot.barh(ax=ax,color=colors[0]);ax.set_xlabel('Registros seleccionados');ax.set_title('Familia principal de metodología (clasificación heurística)');save(fig,'F8_metodologias')
print(len(L),G[['ID','Puntaje','Mejor rango sensibilidad','Peor rango sensibilidad']].to_string(index=False))
