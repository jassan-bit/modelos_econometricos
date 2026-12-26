# Auditoría científica integral — Paper 5
**Fecha:** 26 diciembre de 2026 · **Dictamen:** revisión mayor antes de someter a revista Q1.  
**Manuscrito:** *High-frequency volatility scaling and dynamic peaks-over-threshold modeling for intraday Bitcoin Value-at-Risk*.  
**Versión auditada:** [Overleaf](https://www.overleaf.com/project/6b2eccb1286293f5d5e14f60), PDF compilado de 36 páginas, SHA-256 `43e46f77e5b4c175e0bac753382d3a5643cd835669d5026308ef7ccf1330078f`; fuente archivada `paper5_manuscript/MANUSCRIPT.tex`, blob Git `7cffb8592182587eccd1f178049196ae52b28e49`, SHA-256 `665fd55db312fef138def2cf6001f5cbdc89afe6ebeb471859402e2a8497d773`.  
**Alcance:** revisión de las 36 páginas, 15 tablas, 6 figuras de resultados, 1 graphical abstract, 42 referencias, 28 entornos equation y 4 align. Auditoría de archivos, cálculos deterministas y literatura; no se entrenó, reajustó, seleccionó ni cambió ningún modelo ni pronóstico. No se ejecutaron nuevas simulaciones, Colab ni validación prospectiva. Los códigos internos se emplean exclusivamente para referenciar archivos de auditoría, no para redactar el artículo.

## 1. Dictamen y rúbrica
La contribución matemática y los resultados históricos tienen fundamento verificable. El modelo de POT dinámico con escalamiento de volatilidad de alta frecuencia es el mejor candidato numérico del conjunto focal, pero su ventaja estadística no está establecida. Es viable preparar un artículo de evaluación histórica y análisis de detectabilidad, no un artículo que defienda superioridad absoluta o una innovación fundacional en EVT. Rúbrica editorial orientativa, no probabilidad de aceptación ni evaluación oficial de revista:
| Dimensión | Puntos | Hallazgo |
|---|---:|---|
| Coherencia y delimitación de afirmaciones | 13/15 | Hilo lógico consistente; abstract debe explicitar estatus retrospectivo posselección. |
| Matemática | 18/20 | Modelo coherente; completar detalles de estimación, comparadores y notación temporal. |
| Datos y reproducibilidad | 16/20 | Reproducción independiente del núcleo desde barras 4h; no clean-clone integral desde 5 min. |
| Resultados, tablas y figuras | 12/15 | Cifras focales reproducidas; suplemento amplio y calibración requieren fortalecimiento. |
| Inferencia y potencia | 8/15 | Diagnóstico honesto pero fuerte control FWER pendiente y no hay confirmación independiente. |
| Literatura y novedad | 6/10 | Referencias identificables, pero textos clave aún restringidos y precedentes muy próximos. |
| Preparación y formato editorial | 3/5 | Compila; avisos de cajas, declaraciones y formato de envío pendientes. |
| **Total** | **76/100** | **Revisión mayor antes de envío** |

## 2. Evidencia matemática y reproducción
Se contrastaron ecuaciones con `e19/model.py`, `e19/data.py`, `e20/model.py`, `e21/model.py`, `e22_1/fit_development.py`, los parámetros congelados y `e22_2/replay.py`. El script de auditoría reconstruye la escala, umbral, cuerpo empírico, frecuencia recursiva y cuantiles con operaciones independientes usando parámetros congelados; recalcula las pérdidas y no ajusta parámetros.
- Objetivo: el signo negativo del log-retorno en bp y escala positiva en bp generan pérdidas estandarizadas adimensionales; previsión cuatro horas adelante. RV con 48 retornos, últimas 12 y 6 observaciones, semivarianza negativa, bipower con ajuste 48/47 y proxy de saltos coherentes. HAR de 1, 6 y 42 barras, 18 celdas UTC, nueve términos de regresión; la escala de t utiliza historia hasta t−1 y calendario conocido. No se detectó uso de la pérdida futura en estas operaciones.
- En las dos escalas, 3.876 residuos admisibles; condición normal de mínimos cuadrados verificada con máximo absoluto de X' residual inferior a 7.2e−11. Umbral empírico al 90%, cuerpo y número de excedencias coinciden con artefacto de desarrollo (388 excedencias sobre 3.876 en la escala retenida). Parámetros fijos: u=1.12968644699, beta=0.743243342274, xi=0.113431679823 y p0=0.100103199174.
- El score de la Bernoulli respecto a log-odds es I−p; la persistencia 2^(−1/6), ganancia 0.30 y clipping ±1.5 concuerdan con el código. La actualización se produce después de observar cada resultado. La mezcla cuerpo/GPD es monótona, empalma en u, y la inversión y derivada positiva de VaR respecto a p (en la rama de cola a escala y severidad fijas) son algebraicamente correctas; el límite xi=0 es exponencial. Se verificó el orden de ambos cuantiles de todos los orígenes.
- Los 4.380 pasos de replay (incluidos los 126 no puntuados) se reconstruyeron. En los 4.254 puntuados, diferencias máximas frente al parquet original: escala 3.695e−13 bp, p exactamente igual, VaR estático 1.137e−12 bp y VaR dinámico 1.364e−12 bp (redondeo numérico). También coinciden los scores y los hits de ambas escalas y de sus controles estáticos.
- Los 3 competidores conservados se comprobaron en sus pronósticos archivados: 8.508 registros por procedimiento, mismos orígenes y pérdidas (4.254 orígenes, no 8.508 realizaciones independientes). Se recalcularon los seis vectores de diferencias pareadas; coinciden con el piloto. Doce entradas del manifiesto de inputs verificadas por SHA-256; los dos parquets aportados por el autor coinciden con los blobs Git `d204dbeba1b3dd6ace369d76edf3782d60830794` y `a90c093e575d002839eb608f122a522c58f90bea`. Los pronósticos de la escala primaria se reconstruyeron desde datos congelados y compararon con métricas archivadas, no con su parquet binario (no se recuperó por el conector).
- **Correcciones requeridas:** explicitar P_t como precio al límite del intervalo y armonizar subíndices del diagrama; indicar manejo de V=0 y continuidad de lags, interpolación del cuerpo, restricción efectiva del optimizador de GPD (incluido bounds para log-beta y xi), parámetros de ambas escalas y reglas completas de los tres comparadores (estado, umbral, ganancia, límites, ordenamiento, inicialización). Precisar que el ajuste de escala es una regresión de log-volatilidad, no estimación exacta de desviación estándar condicional. La severidad fija por selección no demuestra que la severidad dinámica sea universalmente inútil.

## 3. Diseño y trazabilidad
- Datos originales documentados: BTCUSDT spot de cinco minutos, 44 meses enero 2023–agosto 2026 en auditoría inicial; extensiones posteriores separadas. Auditoría de archivos reporta 385.616 registros 5 min, 16 ausentes, uno inválido, 8.034 intervalos de cuatro horas, 8.032 válidos. Desarrollo: 3.960 barras, 3.876 elegibles, 2.154 validaciones en seis folds de 2024. El calendario retrospectivo puntuado se distribuye 2.148/1.416/546/144, total 4.254. Replay desde 25 dic 2024 y cierre 25 dic 2026 UTC.
- Diferenciar congelación operativa, reconstrucción histórica y preregistro genuinamente prospectivo. `config/design.json` registra fecha 25 dic 2026: posterior a los resultados históricos. La escala de sensibilidad se seleccionó después de examinar esos resultados. No hay prueba confirmatoria posterior a la selección; denominar el conjunto entero *retrospective post-selection pilot*, incluso si cada pronóstico es causal.
- Detallar motivo, fecha de decisión y evidencia de exclusiones (incluidos los períodos no puntuados Dec 25–31 2024, Dec 25–31 2025 y Aug 25–31 2026 y la exclusión del desarrollo de marzo–abril 2023 según protocolo). Explicar cómo se trataron las extensiones y por qué se incluyeron los 126 intervalos solo en estado; publicar calendario y reglas. Es necesario verificar datos fuente 5 min, continuidad y toda la cadena desde archivos originales a tablas con un clon limpio y versiones de dependencias. La presente auditoría reproduce desde observables agregados archivados; no certifica individualmente cada vela 5 min ni la ausencia de toda forma de selección histórica.

## 4. Resultados verificados
| Procedimiento | Pinball 95% (bp) | Pinball 99% (bp) |
|---|---:|---:|
| **POT dinámico propuesto, escala retenida** | **10.578424930** | **3.463176104** |
| POT dinámico de escala primaria | 10.601334067 | 3.544676642 |
| Escala de alta frecuencia con cuantiles residuales fijos | 10.675229979 | 3.527596332 |
| Multiplicador dinámico de exceso de cola | 10.652288000 | 3.469215311 |
| Retroalimentación de violaciones del cuantil | 10.677017494 | 3.463748417 |

Reducciones relativas frente a residual fijo: 0.906819% y 1.826179%; frente a multiplicador: 0.693401% y 0.174080%; frente a retroalimentación: 0.923409% y 0.016523%. Los valores publicados concuerdan a la precisión de redondeo. La ablation estática/dinámica con escala y severidad idénticas reduce 0.8860% y 1.2217% (escala retenida), y 0.718%/1.197% (primaria). Son mejoras descriptivas. Los intervalos bootstrap simultáneos archivados de la ablation (−0.428%, 2.005%) y (−0.978%, 3.236%) incluyen cero y se normalizan por benchmark fijo de desarrollo, no por la media estática del cuadro de mejoras.

Hallazgo ampliado: `e22_2/ranking.csv` contiene 24 especificaciones por nivel para 4.254 orígenes (incluida la escala dinámica primaria). Incorporando la especificación propuesta, ocupa el primer puesto numérico entre las 25 especificaciones registradas en ese ranking, en ambos niveles. No son necesariamente 25 modelos distintos (empates/equivalencias); 20 de los anteriores se sustentan en agregados archivados, no en nueva reproducción individual. Publicar ranking completo como suplemento con procedencia, nombres matemáticos, calendario y etapa de selección, y distinguir entre comparadores internos y referencias externas. No ampliar retrospectivamente la familia Holm.

Heterogeneidad: 95% frente a feedback: +0.350% bloque histórico, −1.074% extensión, +8.757% diciembre. 99%: +0.0759%, −0.2090%, −0.1684%. Diciembre aporta ~83.9% de la ganancia absoluta agrupada 95% vs feedback con solo 144/4.254 orígenes. Por régimen: 95% bajo −1.270%, medio +0.936%, alto +3.138%; 99% bajo +0.308%, medio +0.627%, alto −1.424%. No hay dominio uniforme.

Calibración: 231 y 54 violaciones (5.430% y 1.269%; esperadas 212.70 y 42.54). Control estático 237 y 56. Otros métodos se acercan más a la frecuencia nominal. La discrepancia del conteo de excedencias del umbral estandarizado mejora ~26.9% (500 realizados frente a 425.839 estático y 445.792 dinámico), Brier 0.104026 a 0.103996; log score empeora ligeramente 0.363594 a 0.363684. No confundir evento de umbral con violación de VaR. No se han establecido independencia ni cobertura condicional, ni todos los indicadores de calibración mejoran. Añadir tabla con pruebas de cobertura e independencia/condicional (Kupiec, Christoffersen y DQ o justificación de método robusto al calendario/dependencia); no convertir sus p-valores retrospectivos en confirmación. Dar IC descriptivos dependientes de bloque para los seis diferenciales focales, en bp y con denominadores explícitos.

## 5. Auditoría de inferencia, potencia y varianza
- Hipótesis unilaterales de seis diferencias de score, nivel familiar 5% con Holm. 95% y 99% son niveles de VaR, no el nivel de significancia de las pruebas. El promedio semanal de 42 barras y HAC Bartlett de tres rezagos semanales tiene fórmula válida; coherente con código de potencia. El control fuerte de error no está certificado: tamaño global calibrado 1.62–3.12%; máximo de las configuraciones parciales examinadas 4.24–5.66% frente al 4.92–7.10% anterior. El caso 5.66% tiene MCSE ~0.33 puntos porcentuales. Se prueban seis escenarios parciales con una nula verdadera y las otras cinco desplazadas 3%; no todo el espacio de configuraciones de nulas verdaderas/falsas. Cambiar “worst partial null” por “maximum among the six examined partial-null scenarios” y conservar el carácter preliminar. No se propone elegir una prueba por significancia retrospectiva.
- Tablas 10–13: contrastadas con CSV de resultados registrados, sin nueva simulación; potencia conjunta a 5 años 0.82%, a 30 años 2.58%, bajo efecto observado, bloques 42 y dispersión base. Marginal del contraste limitante al 99%: 2.50% a 5 años; conjunto de 95%: 49.54%. Alternativas son hipotéticas. MDE común a 5 años 1.393%, a 3 años 1.868%, con dispersión base. No confundir MDE con mejora observada ni una prueba de equivalencia; “año” del diseño =52 semanas =2.184 barras (364 días).
- Tablas 14–15: recalculadas independientemente desde vector de diferencias y covariables congeladas: media del diferencial limitante 0.000572313053 bp; HAC(41) LRV 1.7213038 bp², SE 0.0201154635 bp; estadístico descriptivo cercano a 0.02845. A 10.920 orígenes, LRV objetivo ~0.000578525 bp² para 80% de potencia *marginal* bajo aproximación normal unilateral, equivalente a reducción 99.966390%. El máximo oracle in-sample es 0.961263% a HAC(83); a HAC(41) 0.666597%. Ni el centrado usando la misma muestra ni proyección oracle constituyen reducción válida del error de estimación para el estimando en datos futuros. Debe explicitarse la imposibilidad de inferir validación prospectiva a partir del ajuste oracle y conservar los pronósticos. La rutina de precisión archivada no implementa toda la proyección oracle; el script de esta auditoría la reconstruye.
- **Conclusión inferencial:** la superioridad numérica está comprobada; una diferencia de seis diezmilésimas de bp al 99% es demasiado pequeña para distinguir con precisión en el diseño examinado. No existe base para afirmar superioridad estadística ni equivalencia, ni para garantizar que se alcance mediante control de varianza. No iniciar otro experimento, modificar parámetros ni buscar una ventana que produzca significancia.

## 6. Inventario de tablas y figuras
| Elemento (página) | Estado | Observación |
|---|---|---|
| T1 (5) literatura | Parcial | Referencias localizadas; full-text de cuatro trabajos cercanos pendiente. Incorporar criterios de comparación. |
| T2 (12) desarrollo | Concuerda | Contraste con particiones: aclarar exclusiones y warmup. |
| T3 (13) evaluación | Concuerda | Total 4.254 y esperados nominales correctos. |
| T4 (15) ranking focal | Recalculada | Las dos escalas y los tres rivales corroborados. |
| T5 (16) mejoras | Recalculada | Diferencias absolutas/relativas correctas. |
| T6 (17) temporal | Recalculada | Interpretación no uniforme; concentración de diciembre. |
| T7 (19) ablación/coverage | Recalculada en modelos focales | Cifras derivadas de pronósticos; controles degenerados no equivalen a pruebas independientes. |
| T8 (20) contribución/coverage | Recalculada | Indicar denominador del IC distinto del % de mejora. |
| T9 (21) calibración umbral | Recalculada | Diferentes conclusiones en Brier y log score. |
| T10 (22) tamaño | Concuerda con archivos | No certificación de FWER compuesto. |
| T11 (23) potencia histórica | Concuerda con archivos | No potencia real prospectiva. |
| T12 (24) escenarios | Concuerda con archivos | Supuestos, no resultados empíricos. |
| T13 (25) MDE | Concuerda con archivos | MDE común, stress tests condicionales. |
| T14 (26) precisión | Recalculada | Objetivo marginal, no Holm familiar. |
| T15 (27) oracle | Recalculada | No garantía de mejora fuera de muestra. |
| GA (1) | Revisada visualmente y matemáticamente | Flechas conectadas, tamaño legible; alinear notación de P. |
| F1 (16) ganancias | Concuerda | Barras y signos con T5. |
| F2 (18) regímenes | Concuerda | Incluye ganancias negativas y n por grupo. |
| F3 (23) potencia | Concuerda | Dos escalas de Y etiquetadas; separación uniforme de horizontes categóricos: marcarlo o dibujar eje proporcional. |
| F4 (24) escenarios | Concuerda | Alternativas hipotéticas; no interpolar como certeza. |
| F5 (27) varianza | Concuerda | Eje 0–1.10%, no dramatizar pequeña reducción. |
| F6 (28) presupuesto | Concuerda | Escala log; explica brecha entre oracle y LRV requerida. |

Se revisó el PDF descargado de Overleaf (36 páginas renderizadas; revisión del conjunto y ampliación de páginas críticas). No se encontraron tablas imposibles de leer o recortes fuera del papel; hay desbordamientos de margen. Compilación de Overleaf: 0 errores, 0 warnings de LaTeX y 9 avisos de composición (8 overfull hbox: 13.31, 28.35, 6.26, 1.65, 1.36, 39.96, 44.52, 0.86 pt; 1 underfull badness 1609). Los principales se ven en las páginas 8, 20 y 22. Corregir líneas largas, fórmulas inline e intervalos, no reducir tipografía global. Las páginas 1–3 y todos los comienzos de sección respetan la organización solicitada. Highlights: cinco elementos, 66–79 caracteres aproximadamente en fuente (sin markup); abstract ~240 palabras por conteo de tokens separados por espacios. La bibliografía final ocupa 33–36; últimas tres referencias dejan una página breve, normal en borrador, eliminar saltos forzados si la revista no los pide. Verificar variante anónima y que archivos antiguos del proyecto no se empleen para la sumisión.

## 7. Referencias, brecha y novedad
Las 42 claves están citadas; 0 citas sin entrada y 0 etiquetas de referencias cruzadas inexistentes/duplicadas en fuente. Se localizaron 42 trabajos por DOI, título, registro académico o institucional (no significa lectura íntegra de los 42). La referencia Glynn/Szechtman fue localizada en el sitio académico de Stanford, pero el DOI no pudo resolverse directamente en la búsqueda; verificar ficha editorial. Holm 1979 tiene registro JSTOR 4615733; completar enlace estable. Corregir iniciales de autores: R. Ke, L. Yang, C. Tan; A. Roy; M. Patino, F. J. Peter; K. Bień-Barkowska, R. Herrera; L. Coroneo, F. Iacone. Roy: referencia final 2026, Business Perspectives and Research 14(1), 9–25, online 2023. Patino/Peter se mantiene explícitamente como working paper SSRN, no artículo arbitrado verificado.

Antecedentes esenciales:
- Bee, Dupuis y Trapin (2019), [RPOT](https://doi.org/10.1093/jjfinec/nbz003): medidas de alta frecuencia y EVT condicional, por lo que no es original integrar ambos conceptos.
- Ke, Yang y Tan (2022), [POT dinámico Bitcoin](https://doi.org/10.1016/j.frl.2022.103086): dinámica de distribución de cola, comparación con GARCH-EVT; datos diarios, no igual diseño 4h.
- Roy (2026), [EVT intradía](https://doi.org/10.1177/22785337221148878): aplicaciones a cuatro criptomonedas, VaR y ES; no es nuevo tratar riesgo intradía con EVT.
- Patino y Peter (2023), [SSRN](https://doi.org/10.2139/ssrn.4344049): intensidades Hawkes/ACI-POT multivariadas, riesgo intradía y agrupamiento de eventos; antecedente directo de ocurrencia dinámica.
- Bień-Barkowska y Herrera (2026), [SPOT discreto](https://doi.org/10.1016/j.ijforecast.2025.06.001): modelado discreto score-driven de eventos extremos. Diferenciar explícitamente recursion Bernoulli acotada, misma escala/severidad y comparación 4h.
- Candia/Herrera, Tomlinson et al., Fuentes et al. (2024–25) fortalecen antecedentes de EVT condicional, Hawkes y score-driven.
- Coroneo/Iacone (2025), [dependencia y potencia](https://doi.org/10.1016/j.ijforecast.2024.11.003): respalda preocupación por poder bajo y dependencia, no certifica el procedimiento elegido.
- Buse et al. (2025), [generalized random forests](https://doi.org/10.1016/j.ijforecast.2024.12.002), Rubio et al. (2026), [ML-GARCH](https://doi.org/10.3390/math14040624), Oliveira et al. (2026), [escala no lineal y distribuciones](https://doi.org/10.12660/rbfin.v24n1.2026.97569): contextualizan métodos actuales; no son comparadores efectivamente ejecutados en la tabla focal.

Cuatro textos completos pendientes (Ke, Roy, Patino/Peter y Bień-Barkowska/Herrera) por restricciones de acceso registrado en `e22_2/BIBLIOGRAFIA.md`. Registros/abstracts/metadatos verificables, pero insuficientes para afirmar inexistencia de trabajo equivalente. Obtener vía biblioteca universitaria o repositorios/autor autorizados, extraer matriz horizonte, escala, umbral, dinámica, controles, inferencia. Revisar citantes/citados (Scopus/WoS si hay acceso) y cotejar contra benchmarks GARCH-EVT/CAViaR/RPOT/SPOT: utilizar resultados ya archivados cuando tengan exactamente el calendario, distribución y scoring compatibles. Si no hay comparaciones externas compatibles, declarar la limitación; no afirmar superioridad externa. No se certifica exhaustividad de Scopus/WoS.

**Novedad defendible:** evaluación controlada de un estado Bernoulli adaptativo *acotado* de frecuencia de extremos estandarizados, aplicado a una escala predecible de alta frecuencia y estacionalidad UTC para VaR Bitcoin 4h, manteniendo severidad, escala y distribución del cuerpo constantes en la ablación; análisis integrado de detectabilidad y límite de precisión de las mejoras pequeñas. No reclamar primacía de EVT, HAR, GPD, dinámica de frecuencia, score-driven o modelado intradía.

## 8. Revista y envío
El formato Elsevier no determina el alcance. [Applied Soft Computing](https://www.sciencedirect.com/journal/15684946) está orientada a avances y aplicaciones de soft computing (fuzzy, redes neuronales, evolución y otros métodos afines); el artículo actual es predominantemente econometría EVT con regresión y una dinámica simple. Riesgo de desk rejection por encaje, no por mala matemática. Mejor afinidad temática inicial: International Journal of Forecasting o Journal of Empirical Finance (verificar cuartil vigente en categoría y base elegida antes de seleccionar destino; no afirmar aceptación). Consultar guía vigente de revista seleccionada: límites, archivo separado de graphical abstract/highlights, política de revisión ciega, autoría y aprobación de afiliaciones, CRediT, financiación, conflicto de intereses, uso de IA si procede bajo política del editor, disponibilidad de datos/código y licencia. No se accedió a la guía específica completa ni a JCR/Scopus institucional; por tanto no se certifica cumplimiento editorial ni cuartil oficial. Mantener Lihki Rubio como corresponding author según solicitud, confirmar autores y contribuciones antes de enviar.

## 9. Plan de cierre sin nuevos modelos
| Prioridad | Acción | Criterio de cierre |
|---|---|---|
| P0 | Corregir alcance, título/abstract/conclusión y gap sin sobreafirmación | Identificación explícita de evaluación retrospectiva posselección; contribución específica frente a precedentes. |
| P0 | Completar reproducibilidad de datos, calendario, comparadores y parámetros, fijar commit | Un tercero ejecuta la cadena desde datos autorizados en clon limpio; manifiestos y tablas/figuras reproducibles. |
| P0 | Completar cuatro lecturas clave y justificar comparadores externos | Matriz método/horizonte/controles, ranking completo archivado anexo, precedentes directos tratados honestamente. |
| P0 | Completar incertidumbre descriptiva y cobertura del modelo usando pronósticos existentes | IC de seis diferencias y diagnóstico de cobertura debidamente etiquetados; no buscar p-valores favorables. |
| P0 | Precisar FWER y naturaleza de potencia/proyección; no anunciar confirmación | Escenarios parciales delimitados; no inferencia confirmatoria espuria. |
| P1 | Edición técnica: cajas, bibliografía, notación, leyendas, referencias, declaraciones | Revisión final con compilación limpia y paquete de envío adaptado a revista. |
| P1 | Revisión científica por coautores/director | Aprobación de alcance y contribuciones, no envío automático. |
| Diferido | Validación prospectiva si objetivo futuro lo exige | Preregistro auténtico, relevancia mínima y potencia viable sin cambiar pronósticos. No condición necesaria para escribir un piloto honesto, sí para afirmar superioridad inferencial independiente. |

**Decisión final:** conservar el modelo propuesto y sus resultados. No se recomienda desarrollar otro modelo para mejorar artificialmente el p-valor. Es un manuscrito sustantivo con resultados positivos verificables y un aporte metodológico aplicado; aún no debe enviarse como investigación Q1 confirmatoria. La vía más eficiente es fortalecer el artículo de investigación de naturaleza retrospectiva y de detectabilidad, con una revisión mayor dirigida a las carencias descritas. El trabajo de esta auditoría no cambia ni el Overleaf ni los experimentos congelados.

## Anexo: comprobación individual de referencias (identificador de origen)

La existencia editorial se comprobó por DOI, título o registro académico; acceso integral no equivale a esta comprobación. Los registros con corrección indicada requieren edición bibliográfica.

| N.º | Clave de fuente | Registro | Estado |
|---:|---|---|---|
| 1 | hansen2024 | [10.1093/jjfinec/nbac034](https://doi.org/10.1093/jjfinec/nbac034) | Localizada por título/identificador |
| 2 | corsi2009 | [10.1093/jjfinec/nbp001](https://doi.org/10.1093/jjfinec/nbp001) | Localizada por título/identificador |
| 3 | mcneil2000 | [10.1016/S0927-5398(00)00012-8](https://doi.org/10.1016/S0927-5398(00)00012-8) | Localizada por título/identificador |
| 4 | engle2004 | [10.1198/073500104000000370](https://doi.org/10.1198/073500104000000370) | Localizada por título/identificador |
| 5 | bee2019 | [10.1093/jjfinec/nbz003](https://doi.org/10.1093/jjfinec/nbz003) | Localizada por título/identificador |
| 6 | ke2022 | [10.1016/j.frl.2022.103086](https://doi.org/10.1016/j.frl.2022.103086) | Localizada; iniciales; texto íntegro pendiente |
| 7 | roy2023 | [10.1177/22785337221148878](https://doi.org/10.1177/22785337221148878) | Localizada; edición final 2026; inicial; texto íntegro pendiente |
| 8 | patino2023 | [10.2139/ssrn.4344049](https://doi.org/10.2139/ssrn.4344049) | Localizada; working paper; iniciales; texto íntegro pendiente |
| 9 | bien2026 | [10.1016/j.ijforecast.2025.06.001](https://doi.org/10.1016/j.ijforecast.2025.06.001) | Localizada; iniciales; texto íntegro pendiente |
| 10 | coroneo2025 | [10.1016/j.ijforecast.2024.11.003](https://doi.org/10.1016/j.ijforecast.2024.11.003) | Localizada; iniciales |
| 11 | candia2024 | [10.1016/j.jempfin.2024.101488](https://doi.org/10.1016/j.jempfin.2024.101488) | Localizada por título/identificador |
| 12 | tomlinson2024 | [10.1016/j.ijforecast.2023.03.003](https://doi.org/10.1016/j.ijforecast.2023.03.003) | Localizada por título/identificador |
| 13 | fuentes2025 | [10.1016/j.jempfin.2025.101593](https://doi.org/10.1016/j.jempfin.2025.101593) | Localizada por título/identificador |
| 14 | fiszeder2024 | [10.1016/j.econmod.2024.106887](https://doi.org/10.1016/j.econmod.2024.106887) | Localizada por título/identificador |
| 15 | buse2025 | [10.1016/j.ijforecast.2024.12.002](https://doi.org/10.1016/j.ijforecast.2024.12.002) | Localizada por título/identificador |
| 16 | rubio2026 | [10.3390/math14040624](https://doi.org/10.3390/math14040624) | Localizada por título/identificador |
| 17 | oliveira2026 | [10.12660/rbfin.v24n1.2026.97569](https://doi.org/10.12660/rbfin.v24n1.2026.97569) | Localizada por título/identificador |
| 18 | barndorff2004 | [10.1093/jjfinec/nbh001](https://doi.org/10.1093/jjfinec/nbh001) | Localizada por título/identificador |
| 19 | patton2015 | [10.1162/REST_a_00503](https://doi.org/10.1162/REST_a_00503) | Localizada por título/identificador |
| 20 | balkema1974 | [10.1214/aop/1176996548](https://doi.org/10.1214/aop/1176996548) | Localizada por título/identificador |
| 21 | pickands1975 | [10.1214/aos/1176343003](https://doi.org/10.1214/aos/1176343003) | Localizada por título/identificador |
| 22 | creal2013 | [10.1002/jae.1279](https://doi.org/10.1002/jae.1279) | Localizada por título/identificador |
| 23 | gneiting2011 | [10.1016/j.ijforecast.2009.12.015](https://doi.org/10.1016/j.ijforecast.2009.12.015) | Localizada por título/identificador |
| 24 | holm1979 | [JSTOR 4615733](https://www.jstor.org/stable/4615733) | Localizada por JSTOR; añadir enlace |
| 25 | tashman2000 | [10.1016/S0169-2070(00)00065-0](https://doi.org/10.1016/S0169-2070(00)00065-0) | Localizada por título/identificador |
| 26 | cerqueira2020 | [10.1007/s10994-020-05910-7](https://doi.org/10.1007/s10994-020-05910-7) | Localizada por título/identificador |
| 27 | hewamalage2023 | [10.1007/s10618-022-00894-5](https://doi.org/10.1007/s10618-022-00894-5) | Localizada por título/identificador |
| 28 | white2000 | [10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152) | Localizada por título/identificador |
| 29 | diebold1995 | [10.1080/07350015.1995.10524599](https://doi.org/10.1080/07350015.1995.10524599) | Localizada por título/identificador |
| 30 | kupiec1995 | [10.3905/jod.1995.407942](https://doi.org/10.3905/jod.1995.407942) | Localizada por título/identificador |
| 31 | christoffersen1998 | [10.2307/2527341](https://doi.org/10.2307/2527341) | Localizada por título/identificador |
| 32 | kunsch1989 | [10.1214/aos/1176347265](https://doi.org/10.1214/aos/1176347265) | Localizada por título/identificador |
| 33 | ehm2016 | [10.1111/rssb.12154](https://doi.org/10.1111/rssb.12154) | Localizada por título/identificador |
| 34 | nolde2017 | [10.1214/17-AOAS1041](https://doi.org/10.1214/17-AOAS1041) | Localizada por título/identificador |
| 35 | giacomini2006 | [10.1111/j.1468-0262.2006.00718.x](https://doi.org/10.1111/j.1468-0262.2006.00718.x) | Localizada por título/identificador |
| 36 | gneitingraftery2007 | [10.1198/016214506000001437](https://doi.org/10.1198/016214506000001437) | Localizada por título/identificador |
| 37 | neweywest1987 | [10.2307/1913610](https://doi.org/10.2307/1913610) | Localizada por título/identificador |
| 38 | morris2019 | [10.1002/sim.8086](https://doi.org/10.1002/sim.8086) | Localizada por título/identificador |
| 39 | glynn2002 | [10.1007/978-3-642-56046-0_3](https://doi.org/10.1007/978-3-642-56046-0_3) | Localizada por Stanford; DOI editorial no resuelto |
| 40 | dellaportas2012 | [10.1111/j.1467-9868.2011.01000.x](https://doi.org/10.1111/j.1467-9868.2011.01000.x) | Localizada por título/identificador |
| 41 | angelopoulos2023 | [10.1126/science.adi6000](https://doi.org/10.1126/science.adi6000) | Localizada por título/identificador |
| 42 | hansen2011mcs | [10.3982/ECTA5771](https://doi.org/10.3982/ECTA5771) | Localizada por título/identificador |

