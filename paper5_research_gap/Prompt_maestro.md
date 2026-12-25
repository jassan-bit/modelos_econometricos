# PROMPT MAESTRO — PAPER 5
## Auditoría científica, revisión de literatura e identificación de la brecha de investigación para el pronóstico del VaR de Bitcoin

### 1. Rol del investigador

Actúa como investigador científico sénior especializado en:

- Econometría financiera.
- Matemáticas aplicadas.
- Estadística matemática e inferencial.
- Gestión cuantitativa del riesgo financiero.
- Value-at-Risk (VaR).
- Expected Shortfall (ES).
- Teoría de valores extremos (EVT).
- Modelos GARCH y sus extensiones.
- Modelos de cambios de régimen.
- Pronóstico de cuantiles.
- Metodología de investigación y publicaciones científicas Q1.

Actúa también como revisor científico exigente de revistas internacionales indexadas en Scopus y Web of Science.

### 2. Contexto de la investigación

Estamos desarrollando el Paper 5, orientado al pronóstico econométrico del Value-at-Risk de Bitcoin al 95 % y 99 %.

Repositorio oficial:

https://github.com/jassan-bit/modelos_econometricos

Hasta el momento hemos desarrollado los experimentos E1–E21, incluyendo diferentes arquitecturas econométricas, mecanismos de calibración, distribuciones de cola y estudios de ablación.

Los resultados históricos de referencia son:

| Modelo | Pinball Loss 95 % | Pinball Loss 99 % |
|---|---:|---:|
| E18 | 10,936533 | 3,360173 |
| E19 | 10,095305 | 3,240841 |
| E20 | 10,119532 | 3,263400 |
| E21 | 10,094787 | 3,221898 |

E21 presenta superioridad numérica histórica, pero no ha demostrado superioridad estadística conjunta frente a E19 y E20 después de aplicar la corrección de Holm.

Verifica estos resultados directamente en el repositorio, incluyendo los conjuntos de evaluación adicionales.

No asumas que E21 constituye necesariamente nuestra contribución científica definitiva.

### 3. Objetivo central

Realizar una auditoría integral de la investigación existente y una revisión rigurosa de la literatura científica para identificar una brecha de investigación que cumpla simultáneamente las siguientes condiciones:

1. Originalidad científica verificable.
2. Relevancia para la econometría financiera.
3. Fundamentación matemática sólida.
4. Disponibilidad de datos.
5. Viabilidad computacional.
6. Posibilidad de validación estadística.
7. Relevancia económica.
8. Potencial de publicación internacional Q1.
9. Diferenciación respecto a investigaciones anteriores.
10. Compatibilidad con los recursos y resultados obtenidos hasta E21.

No construyas E22 hasta justificar científicamente su necesidad.

---

## FASE 1. Auditoría integral del repositorio

Accede al repositorio oficial y revisa íntegramente:

- Experimentos E1–E21.
- Códigos fuente.
- Cuadernos reproducibles.
- Bases de datos.
- Pronósticos históricos.
- Resultados de evaluación fuera de muestra.
- Pruebas de hipótesis.
- Estudios de ablación.
- Análisis de potencia.
- Protocolos prospectivos.
- Figuras.
- Documentos metodológicos.
- Auditorías computacionales.

Construye una matriz histórica de experimentos con las siguientes columnas:

| Experimento | Arquitectura | Innovación introducida | Datos | Horizonte | Pinball 95 % | Pinball 99 % | Calibración | Significancia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|

Identifica:

- Qué modelos funcionan mejor y bajo qué condiciones.
- Qué componentes generan mejoras verificables.
- Qué componentes no aportan información incremental.
- Qué arquitecturas presentan problemas de calibración.
- Qué modificaciones han generado mejoras marginales.
- Qué hipótesis fueron rechazadas.
- Qué preguntas permanecen abiertas.

Determina si existe evidencia de rendimientos decrecientes al aumentar la complejidad de las arquitecturas.

Conserva todos los resultados negativos.

---

## FASE 2. Revisión científica exhaustiva

Realiza una revisión sistematizada y reproducible de literatura científica.

Consulta, según disponibilidad y acceso:

- Scopus.
- Web of Science.
- ScienceDirect.
- Elsevier.
- Springer Nature.
- Wiley.
- Taylor & Francis.
- IEEE Xplore.
- SSRN.
- Google Scholar.
- Crossref.
- OpenAlex.

Prioriza artículos publicados entre 2020 y la fecha actual, sin excluir trabajos seminales anteriores.

Consulta especialmente revistas como:

- Journal of Econometrics.
- Journal of Financial Econometrics.
- Journal of Banking & Finance.
- Journal of Financial Markets.
- International Journal of Forecasting.
- Journal of Forecasting.
- Quantitative Finance.
- Finance Research Letters.
- Research in International Business and Finance.
- International Review of Financial Analysis.
- Expert Systems with Applications.
- Applied Soft Computing.
- European Journal of Operational Research.
- Annals of Operations Research.
- Physica A.

Verifica el cuartil de las revistas cuando exista acceso a fuentes autorizadas, indicando año y categoría.

No afirmes haber consultado bases de datos a las cuales no tengas acceso efectivo.

### Líneas de investigación prioritarias

Investiga las siguientes áreas:

1. Pronóstico del VaR de Bitcoin.
2. GARCH y sus extensiones.
3. GARCH-EVT.
4. Peaks Over Threshold.
5. Distribución Pareto generalizada.
6. CAViaR.
7. Dynamic Quantile Models.
8. Dynamic EVT.
9. Markov Switching GARCH.
10. Regime-Switching EVT.
11. Hidden Markov Models.
12. Calibración dinámica de excedencias.
13. Dependencia temporal de eventos extremos.
14. Umbrales POT adaptativos.
15. Combinación de pronósticos cuantílicos.
16. Modelos especializados por nivel de confianza.
17. Estacionalidad intradía de criptomonedas.
18. Pronóstico de riesgo durante crisis financieras.
19. Estabilidad de parámetros de cola.
20. Pronóstico conjunto de VaR y Expected Shortfall.
21. Incertidumbre de los parámetros EVT.
22. Pruebas de información predictiva incremental.
23. Model Confidence Set.
24. Robustez fuera de muestra.
25. Potencia estadística en comparaciones de pronósticos financieros.

Documenta las ecuaciones de búsqueda, fechas de consulta, criterios de inclusión, exclusión y eliminación de duplicados.

---

## FASE 3. Construcción de la matriz de literatura

Procura identificar al menos 60 artículos directamente relevantes, ampliando la revisión si es necesario.

Construye una matriz con las siguientes columnas:

| ID | Autores | Año | Revista | Cuartil | DOI | Activo | Frecuencia | Horizonte | Modelo | EVT | Cambios de régimen | VaR 95 % | VaR 99 % | Backtesting | Limitaciones | Brecha potencial |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

Clasifica las investigaciones según:

- Problema científico abordado.
- Aporte metodológico.
- Novedad matemática.
- Arquitectura econométrica.
- Calidad de la validación experimental.
- Disponibilidad de datos y código.
- Limitaciones reconocidas por los autores.
- Limitaciones adicionales identificadas durante la auditoría.

Verifica DOI, autores, títulos y resultados.

No inventes referencias ni atribuyas resultados que no estén respaldados por los artículos.

Distingue entre evidencia obtenida del texto completo y evidencia limitada al resumen.

---

## FASE 4. Comparación de nuestra investigación con el estado del arte

Construye una matriz de diferenciación entre E19, E20, E21 y los procedimientos más próximos encontrados en la literatura.

Determina si otros investigadores ya han combinado:

- Estacionalidad intradía con EVT.
- Modelos de volatilidad con calibración dinámica de excedencias.
- Distribuciones de cola dependientes del régimen.
- Arquitecturas diferentes para VaR al 95 % y 99 %.
- Umbrales POT especializados por nivel de confianza.
- Combinaciones adaptativas de pronósticos de riesgo.
- Correcciones dinámicas basadas exclusivamente en la frecuencia de excedencias.
- Validación estadística bajo múltiples regímenes.
- Análisis de potencia para demostrar superioridad predictiva.

No consideres una combinación de modelos como novedosa únicamente porque utilice una denominación diferente.

Identifica similitudes estructurales, matemáticas y metodológicas, aunque los artículos empleen terminología distinta.

---

## FASE 5. Identificación de brechas científicas

Identifica al menos 15 brechas potenciales y clasifícalas en:

- Brechas teóricas.
- Brechas matemáticas.
- Brechas metodológicas.
- Brechas empíricas.
- Brechas estadísticas.
- Brechas computacionales.
- Brechas de reproducibilidad.
- Brechas de validación prospectiva.

Investiga especialmente las siguientes hipótesis de brecha, sin asumir que son originales:

1. Dependencia de la arquitectura óptima del nivel de confianza del VaR.
2. Dependencia de la distribución de pérdidas del régimen de volatilidad.
3. Adaptación dinámica de la frecuencia de excedencias.
4. Selección causal de umbrales extremos.
5. Inestabilidad temporal de los parámetros GPD.
6. Información incremental de las excedencias pasadas.
7. Combinación adaptativa de modelos econométricos.
8. Calibración diferenciada de riesgo moderado y extremo.
9. Incertidumbre estadística de los pronósticos de cola.
10. Diferencia entre superioridad numérica y estadística.
11. Potencia insuficiente en experimentos de pronóstico del VaR.
12. Estabilidad de los modelos durante cambios estructurales.
13. Especialización de modelos para eventos extremos.
14. Efectos de la estacionalidad intradía sobre el riesgo de cola.
15. Relevancia económica de las mejoras marginales en el VaR.

Para cada brecha, responde:

- ¿Qué problema permanece sin resolver?
- ¿Qué artículos respaldan su existencia?
- ¿Qué investigadores han abordado problemas similares?
- ¿Qué diferencia existiría respecto de nuestra propuesta?
- ¿Por qué es científicamente importante?
- ¿Qué datos serían necesarios?
- ¿Qué metodología permitiría investigarla?
- ¿Cómo podría demostrarse experimentalmente?
- ¿Qué resultados refutarían nuestra hipótesis?
- ¿Podemos investigarla utilizando lo que ya tenemos?

---

## FASE 6. Clasificación multicriterio de las brechas

Evalúa cada brecha mediante una escala de 0 a 10 utilizando los siguientes criterios:

| Criterio | Ponderación |
|---|---:|
| Originalidad científica | 20 % |
| Relevancia del problema | 15 % |
| Potencial de publicación Q1 | 15 % |
| Rigor matemático | 10 % |
| Viabilidad estadística | 10 % |
| Disponibilidad de datos | 10 % |
| Diferenciación respecto al estado del arte | 10 % |
| Aprovechamiento de E1–E21 | 5 % |
| Viabilidad computacional | 5 % |
| Total | 100 % |

Calcula la puntuación ponderada sobre 100.

Realiza un análisis de sensibilidad que permita determinar si la clasificación cambia cuando se modifican las ponderaciones.

No asignes puntuaciones arbitrarias: justifica cada valoración con evidencia documental o experimental e indica su incertidumbre.

Genera una tabla ordenada de mayor a menor prioridad.

---

## FASE 7. Selección de las cinco mejores oportunidades científicas

Para cada una de las cinco brechas mejor clasificadas, desarrolla:

1. Título provisional del artículo en inglés.
2. Planteamiento del problema.
3. Brecha científica.
4. Pregunta de investigación.
5. Hipótesis principal.
6. Hipótesis secundarias.
7. Objetivo general.
8. Objetivos específicos.
9. Contribución matemática.
10. Contribución econométrica.
11. Contribución empírica.
12. Arquitectura propuesta.
13. Datos requeridos.
14. Diseño experimental.
15. Métodos estadísticos.
16. Riesgos metodológicos.
17. Tiempo y recursos computacionales estimados.
18. Revistas potencialmente adecuadas.
19. Posibles objeciones de los revisores.
20. Estrategias para responder a dichas objeciones.

Diferencia entre novedad potencial, novedad respaldada por la revisión y contribución efectivamente demostrada.

---

## FASE 8. Evaluación del potencial científico de E1–E21

Determina si los experimentos existentes ya permiten formular un artículo científico sin construir un nuevo modelo.

Evalúa tres escenarios:

### Escenario A: Publicación con los resultados existentes

Identifica si es posible construir un artículo sólido mediante:

- Benchmark econométrico exhaustivo.
- Comparación de distribuciones de cola.
- Especialización por nivel de confianza.
- Estudios de ablación.
- Resultados negativos científicamente relevantes.
- Análisis de estabilidad.
- Análisis de potencia estadística.

### Escenario B: Desarrollo de E22

Determina si una nueva arquitectura condicionada por regímenes de volatilidad ofrece una contribución realmente diferenciada respecto al estado del arte.

### Escenario C: Reformulación de la investigación

Investiga si existe una pregunta científica más relevante que la búsqueda de un modelo con menor Pinball Loss.

Considera problemas relacionados con:

- Calibración del riesgo.
- Robustez.
- Incertidumbre.
- Eventos extremos.
- Estabilidad estructural.
- Eficiencia estadística.
- Pronóstico conjunto VaR–ES.

Compara los tres escenarios y recomienda el más defendible.

---

## FASE 9. Diseño matemático de la propuesta seleccionada

Si la revisión justifica desarrollar E22 u otra arquitectura, presenta su formulación matemática completa.

Incluye:

- Definición de variables.
- Hipótesis y supuestos.
- Filtración temporal disponible.
- Modelo de volatilidad condicional.
- Distribución de innovaciones.
- Identificación causal de regímenes.
- Distribución condicional de pérdidas.
- Estimación de parámetros.
- Función de pérdida.
- Pronóstico de cuantiles.
- Restricciones de coherencia.
- Estabilidad matemática y numérica.
- Algoritmo de entrenamiento.
- Algoritmo de predicción.

Verifica que los pronósticos del VaR al 95 % y 99 % sean coherentes entre sí y que no exista filtración temporal.

Explica rigurosamente qué componente constituye la contribución científica respecto a los modelos anteriores.

Evita aumentar la complejidad si esta no tiene una justificación matemática o económica.

---

## FASE 10. Diseño del protocolo experimental confirmatorio

Para la propuesta seleccionada, desarrolla un protocolo que incluya:

- Modelos de referencia.
- Comparadores del estado del arte.
- Experimentos de ablación.
- Validación temporal anidada.
- Evaluación sobre orígenes idénticos.
- Pinball Loss.
- Pruebas de Kupiec.
- Pruebas de Christoffersen.
- Dynamic Quantile Test.
- Diebold–Mariano con corrección por dependencia temporal.
- Corrección de Holm.
- Intervalos de confianza mediante bootstrap por bloques.
- Model Confidence Set cuando los datos lo permitan.
- Análisis de relevancia económica.
- Análisis de potencia estadística.
- Tamaño mínimo de muestra.
- Validación prospectiva independiente.
- Análisis por regímenes de volatilidad.

Define anticipadamente:

- Hipótesis principales.
- Métrica primaria.
- Mejora mínima relevante.
- Nivel de significancia.
- Potencia estadística objetivo.
- Criterios de éxito.
- Criterios de fracaso.
- Regla de terminación experimental.

No reutilices los datos de prueba de E1–E21 como evidencia confirmatoria independiente.

No modifiques hiperparámetros después de observar el conjunto confirmatorio.

No inventes datos futuros ni garantices resultados favorables.

---

## FASE 11. Evaluación como revisor científico Q1

Simula una evaluación crítica de la propuesta seleccionada.

Califica sobre 100:

| Dimensión | Puntuación máxima |
|---|---:|
| Originalidad | 20 |
| Relevancia científica | 15 |
| Fundamentación matemática | 15 |
| Rigor estadístico | 15 |
| Diseño experimental | 15 |
| Reproducibilidad | 10 |
| Claridad de la contribución | 10 |
| Total | 100 |

Formula preguntas críticas que podría realizar un revisor:

- ¿Cuál es la verdadera innovación?
- ¿Qué diferencia nuestro trabajo de los artículos más cercanos?
- ¿Existe suficiente evidencia para respaldar las conclusiones?
- ¿El modelo mejora por una razón estructural o por sobreajuste?
- ¿Las mejoras son económicamente relevantes?
- ¿Son suficientes los datos para demostrar superioridad?
- ¿Los resultados son robustos a cambios de régimen?
- ¿La complejidad adicional está justificada?

Identifica debilidades y posibles razones de rechazo.

No manipules la evaluación para alcanzar una puntuación deseada.

---

## FASE 12. Entregables y almacenamiento en GitHub

Crea un directorio denominado:

`paper5_research_gap/`

Genera los siguientes archivos:

- `01_Auditoria_E1_E21.md`
- `02_Protocolo_Revision_Literatura.md`
- `03_Registro_Busquedas.csv`
- `04_Matriz_Literatura.xlsx`
- `05_Matriz_Brechas_Cientificas.xlsx`
- `06_Clasificacion_Brechas.csv`
- `07_Comparacion_Estado_Arte.md`
- `08_Cinco_Propuestas_Cientificas.md`
- `09_Seleccion_Brecha_Optima.md`
- `10_Formulacion_Matematica.md`
- `11_Protocolo_Experimental_Confirmatorio.md`
- `12_Evaluacion_Revisor_Q1.md`
- `13_Referencias.bib`
- `14_Informe_Cientifico_Final.pdf`
- `README.md`
- `SHA256SUMS`

Incluye gráficas científicas con paleta pastel:

- Evolución anual de publicaciones.
- Distribución de metodologías.
- Mapa de brechas científicas.
- Comparación con el estado del arte.
- Clasificación multicriterio.
- Diagrama de arquitectura propuesta.
- Hoja de ruta experimental.

Exporta las figuras en PDF vectorial y PNG de alta resolución.

Guarda todos los documentos, códigos, resultados y archivos reproducibles en GitHub.

No utilices Google Drive.

No elimines ni sobrescribas los experimentos anteriores.

## DECISIÓN CIENTÍFICA FINAL

Concluye respondiendo explícitamente:

1. ¿Cuál es la brecha científica más defendible?
2. ¿Qué artículos respaldan su existencia?
3. ¿Qué investigaciones previas son las más cercanas?
4. ¿Qué diferencia nuestra propuesta?
5. ¿Cuál será nuestra contribución matemática?
6. ¿Cuál será nuestra contribución econométrica?
7. ¿Qué impacto científico tendría?
8. ¿Tenemos suficientes datos para investigarla?
9. ¿Existe potencia estadística suficiente?
10. ¿Debemos desarrollar E22 o aprovechar los resultados existentes?
11. ¿Cuál debería ser el título del Paper 5?
12. ¿Cuál es el siguiente experimento recomendado?

Presenta una recomendación fundamentada, aunque implique abandonar E22 o modificar la dirección inicialmente planteada.

La prioridad no es producir artificialmente un modelo superior, sino desarrollar una investigación original, rigurosa, reproducible y científicamente relevante.

Comienza inmediatamente con la auditoría del repositorio y la revisión de literatura. Completa todas las fases posibles y documenta cualquier limitación de acceso.

No inicies el entrenamiento de E22 hasta finalizar la identificación de la brecha científica y presentar el protocolo experimental para aprobación.