# VaR de Bitcoin a cuatro horas con modelos econométricos

**Informe de resultados históricos · 25 de diciembre de 2026**

[Inicio](../README.md) · [Diseño y calendario](plan.md) · [Ecuaciones](T03_models.md) · [Inferencia](infer.md) · [Verificación](../audit/verification.json)

## Hallazgo principal

**El modelo que minimiza la pérdida depende del nivel de riesgo.** HAR-QREG (E14) ocupa el primer lugar al 95 % y Realized GARCH (E13) al 99 %. Ambos repiten el primer puesto en su nivel en 2025 y de enero a agosto de 2026. Los dos incorporan información de precios de cinco minutos. La clasificación por sí sola no identifica el valor añadido de esa información.

CAViaR-AS (E9) queda tercero en ambos niveles. Es el mejor procedimiento individual basado únicamente en retornos de cuatro horas en los dos casos. También ofrece la mayor reducción significativa al añadir pronósticos a la recalibración de E0 al 95 %. La combinación E15, muy concentrada en E9, queda cuarta en los dos niveles y no cumple el criterio de superioridad conjunta.

### Diseño y disponibilidad

Se estudia una posición larga de BTCUSDT al contado en Binance. La pérdida es el negativo del retorno logarítmico de cuatro horas multiplicado por 10.000. El VaR es el cuantil superior de esa pérdida. El origen t corresponde a la hora de emisión en UTC. La predicción utiliza información disponible hasta t y se verifica en t + 4 horas. Se puntúan seis ventanas diarias consecutivas, sin solapamiento.

La enmienda de calendario sustituyó la ventana inicial de 24 meses por las fechas solicitadas del proyecto de aprendizaje automático, manteniendo el horizonte propio de cuatro horas. Los modelos, los precios y sus transformaciones se obtuvieron de manera independiente. La validación expansiva usa 359 días de 2024 en seis bloques. El cierre de parámetros usa 660 días admisibles entre el 29 de enero de 2023 y el 24 de diciembre de 2024. La prueba utiliza 358 fechas en 2025 y 236 en 2026. El último pronóstico se emite el 24 de agosto de 2026 a las 20 UTC. Las barras de margen actualizan estados sin contribuir a la función objetivo del ajuste o al resultado del bloque.

Se cotejaron 44 meses a dos frecuencias con sus sumas de verificación. Entre las 385.616 velas de cinco minutos faltan 16 posiciones de la rejilla el 24 de marzo de 2023 entre las 12:40 y las 13:55 UTC. La vela de las 12:35 incumple las condiciones de integridad. Se conserva el margen de exclusión del calendario de referencia. Ninguna de las 8.033 barras completas discrepó del OHLC oficial de cuatro horas ni superó la tolerancia de volumen. Hay 8.032 barras con la RV calculable y positiva, pues la primera carece de cierre anterior. De ellas, 7.608 entran en el panel, contando los márgenes.

[Auditoría de datos](../audit/quality.json) · [Ventanas y horas](../audit/T02_partitions.csv) · [Barras omitidas](../audit/omitted_bars.csv) · [Fuente de 5 minutos](../audit/sources_5m.csv) · [Fuente de 4 horas](../audit/sources_4h.csv)

## 1. Precisión predictiva

Se ordena por la media de la pérdida cuantílica sin redondear. La unidad es el punto básico (pb). Un valor menor es mejor. Cada celda de resultado utiliza los mismos 3.564 orígenes. La ganancia porcentual se calcula contra E0 en cada nivel. Solo se redondea para mostrar la tabla.

| Puesto | VaR 95 % | Pérdida en pb | Mejora vs. E0 | VaR 99 % | Pérdida en pb | Mejora vs. E0 |
|---:|---|---:|---:|---|---:|---:|
| 1 | E14 · HAR-QREG | 10,93864 | 2,968 % | E13 · Realized GARCH | 3,36261 | 6,759 % |
| 2 | E13 · Realized GARCH | 10,99975 | 2,426 % | E14 · HAR-QREG | 3,38631 | 6,102 % |
| 3 | E9 · CAViaR-AS | 11,08484 | 1,671 % | E9 · CAViaR-AS | 3,50660 | 2,766 % |
| 4 | E15 · Combinación E15 | 11,08662 | 1,655 % | E15 · Combinación E15 | 3,52916 | 2,141 % |
| 5 | E6 · MS-GARCH-t | 11,18946 | 0,743 % | E8 · CAViaR-SAV | 3,55134 | 1,526 % |
| 6 | E5 · FIAPARCH-t | 11,20376 | 0,616 % | E5 · FIAPARCH-t | 3,55365 | 1,461 % |
| 7 | E12 · CAViaR-EVT | 11,20920 | 0,568 % | E6 · MS-GARCH-t | 3,56764 | 1,074 % |
| 8 | E8 · CAViaR-SAV | 11,21089 | 0,553 % | E12 · CAViaR-EVT | 3,57617 | 0,837 % |
| 9 | E10 · GARCH-EVT | 11,21785 | 0,491 % | E3 · GJR-GARCH-t | 3,60510 | 0,035 % |
| 10 | E4 · EGARCH-t | 11,23474 | 0,341 % | E0 · GARCH-t | 3,60636 | 0,000 % |
| 11 | E7 · GAS-t | 11,26489 | 0,074 % | E10 · GARCH-EVT | 3,61073 | -0,121 % |
| 12 | E3 · GJR-GARCH-t | 11,26955 | 0,032 % | E2 · AEWMA-t | 3,61434 | -0,221 % |
| 13 | E0 · GARCH-t | 11,27320 | 0,000 % | E11 · Dynamic POT | 3,62403 | -0,490 % |
| 14 | E11 · Dynamic POT | 11,27465 | -0,013 % | E4 · EGARCH-t | 3,64058 | -0,949 % |
| 15 | E2 · AEWMA-t | 11,51946 | -2,184 % | E7 · GAS-t | 3,68311 | -2,128 % |
| 16 | E1 · HS | 11,65779 | -3,412 % | E1 · HS | 3,71676 | -3,061 % |

[Clasificación al 95 %](../tables/T05_rank95.csv) · [Clasificación al 99 %](../tables/T06_rank99.csv) · [Validación](../tables/validation.csv)

La diferencia de pérdida entre E0 y el primer clasificado fue de 0,33456 pb al 95 % y 0,24375 pb al 99 %. En las [comparaciones bilaterales](../tables/T08_pairs.csv), los valores p sin ajustar son 0,00386 y 0,02545. Con Holm sobre los 120 pares de cada nivel pasan a 0,43180 y 1,00000. La clasificación proporciona una ventaja numérica. La inferencia conjunta no permite identificar un ganador único. Los [conjuntos de confianza](../tables/MCS.csv) al 95 % retienen 15 procedimientos para el VaR al 95 % y 13 para el VaR al 99 %, incluido E0 en ambos.

Los ganadores individuales de validación fueron E13 al 95 % y E9 al 99 %. Aplicar sin cambios esa selección en prueba habría dado puntuaciones de 10,99975 y 3,50660 pb, mejores que las de E15. Los ganadores de prueba se identifican a posteriori y no sustituyen a los modelos seleccionados en validación.

## 2. Calibración del riesgo

Se esperaban 178,2 excedencias al 95 % y 35,64 al 99 %. La tabla muestra las observadas y los valores p individuales, sin corrección por multiplicidad. UC corresponde a Kupiec, IND y CC a Christoffersen, DQ a cuantiles dinámicos con cuatro rezagos.

| Nivel | Modelo | Excedencias | Frecuencia | UC | IND | CC | DQ |
|---|---|---:|---:|---:|---:|---:|---:|
| 95 % | E0 | 216 | 6,061 % | 0,0049 | 0,1695 | 0,0074 | 0,0229 |
| 95 % | E9 | 169 | 4,742 % | 0,4759 | 0,4777 | 0,6028 | 0,6249 |
| 95 % | E13 | 206 | 5,780 % | 0,0369 | 0,5312 | 0,0931 | 0,2096 |
| 95 % | E14 | 190 | 5,331 % | 0,3694 | 0,3602 | 0,4397 | 0,3593 |
| 95 % | E15 | 170 | 4,770 % | 0,5255 | 0,5007 | 0,6517 | 0,6618 |
| 99 % | E0 | 36 | 1,010 % | 0,9518 | 0,3912 | 0,6912 | 0,7095 |
| 99 % | E9 | 31 | 0,870 % | 0,4243 | 0,4606 | 0,5536 | 0,9475 |
| 99 % | E13 | 34 | 0,954 % | 0,7808 | 0,4182 | 0,6932 | 0,8603 |
| 99 % | E14 | 41 | 1,150 % | 0,3782 | 0,3285 | 0,4207 | 0,4715 |
| 99 % | E15 | 31 | 0,870 % | 0,4243 | 0,4606 | 0,5536 | 0,8864 |

En E0 al 95 % hay más excedencias que las nominales y se rechazan cobertura incondicional, cobertura condicional y DQ. E13 también presenta exceso de excepciones al 95 % según Kupiec. E14 al 95 % y E13 al 99 % no presentan rechazos al 5 % en estos diagnósticos. Tampoco E15. Con 3.562 transiciones válidas solo se esperan 0,3562 pares de excepciones consecutivas al 99 % bajo independencia. La capacidad para detectar agrupación de extremos es limitada.

[Todos los diagnósticos e intervalos](../tables/T07_coverage.csv) · [Gráfica de cobertura](../figures/F2_cobertura.pdf)

![Cobertura de los 16 procedimientos](../figures/F2_cobertura.png)

## 3. La hipótesis de E15

Los diez rivales principales se fijaron antes de la prueba. Se mantuvieron los mismos en ambos niveles, independientemente de la clasificación posterior. Los pesos se estimaron por programación lineal en las 2.154 observaciones de validación. La pérdida de validación usada para estimarlos no representa una evaluación independiente de E15.

| Nivel | E0 | E3 | E6 | E9 | E10 |
|---|---:|---:|---:|---:|---:|
| 95 % | 0 % | 0 % | 0 % | 96,8488 % | 3,1512 % |
| 99 % | 0 % | 0 % | 5,5759 % | 68,1417 % | 26,2823 % |

En los primeros dos meses el peso de E6 era del 100 % al 95 % y del 61,5 % al 99 %. El peso de E9 al 99 % pasó del 13,2 % con los dos primeros bloques al 68,1 % con los cinco primeros y se mantuvo con el sexto. Los cambios aconsejan prudencia al interpretar los pesos como importancia estructural. Hubo 18 cruces de cuantiles de E9 en validación (0,836 % de sus orígenes). Al ordenarlos, la pérdida de E9 pasó de 13,21591 a 13,21906 al 95 % y de 4,19049 a 4,18429 al 99 %. No se registraron cruces en prueba.

[Pesos y estabilidad](../tables/T10_weights.csv) · [Cruces](../tables/ordering.csv) · [Ablación](../tables/T11_ablation.csv)

### Superioridad predefinida

**E15 mejoró numéricamente en 18 de 20 contrastes principales. Solo dos resultaron significativos tras Holm.** Al 95 % superó a la simulación histórica (E1) en 4,900 % con p ajustado de 0,01385. Al 99 % superó a EGARCH-t (E4) en 3,060 % con p ajustado de 0,00440. Las dos pérdidas numéricas ante E9 fueron de 0,00178 y 0,02256 pb. Los 18 contrastes restantes fueron inconclusos. Tampoco hubo rechazo en la familia adicional de diez contrastes. La regla científica exigía 20 de 20.

| Frente a E0 | Ganancia de E15 en pb | IC puntual del 95 % en pb | Mejora | p unilateral | p Holm |
|---|---:|---:|---:|---:|---:|
| VaR 95 % | 0,18658 | [0,04356, 0,33370] | 1,655 % | 0,00663 | 0,10156 |
| VaR 99 % | 0,07720 | [0,00832, 0,15499] | 2,141 % | 0,02020 | 0,21861 |

Los intervalos anteriores son puntuales y el contraste de Holm controla una familia de 20 hipótesis. Por ello, un intervalo que excluye cero puede coexistir con un p ajustado mayor que 0,05. Se usaron 4.999 réplicas circulares por bloques de 42 barras y semilla 42. El bloque principal corresponde al ciclo semanal UTC predefinido. No se optimizó la longitud sobre validación. Se proporciona el [diagnóstico de dependencia en validación](../tables/validation_acf.csv). Los intervalos de E15 frente a E0 mantienen ambos límites positivos también con 18 y 84 barras.

La ablación más costosa fue retirar E9 y reestimar en validación, con incrementos de 0,10284 y 0,04532 pb. Retirar E10 redujo marginalmente la pérdida de prueba en 0,00024 y 0,00931 pb. La combinación equiponderada aumentó la pérdida en 0,08598 y 0,04011 pb. No se creó una nueva especificación con estos hallazgos.

El umbral descriptivo fijado de 0,10 pb por pronóstico se alcanzó frente a E0 al 95 % únicamente. La métrica mide precisión del cuantil. Valorar capital inmovilizado, penalizaciones o utilidad de un inversor exigiría una función de costes adicional.

[Veinte contrastes primarios](../tables/T12_primary20.csv) · [Los treinta contrastes e intervalos de sensibilidad](../tables/T12_challenge.csv) · [Trayectorias acumuladas](../figures/F3_ganancias.pdf)

## 4. Información incremental

Para cada nivel se estimó en validación la regresión cuantílica restringida $a+bv_{0,t}$ y, por separado, su ampliación $a_j+b_jv_{0,t}+d_jv_{j,t}$. Los coeficientes permanecieron fijos durante la prueba. El contraste unilateral usa la pérdida de la regresión restringida menos la de la ampliada. La corrección de Holm abarca las 28 comparaciones.

Al 95 % la referencia recalibrada obtiene 11,42719 pb. Las tres ampliaciones que sobrevivieron al ajuste son las siguientes.

| Incorporación | Pérdida en pb | Reducción en pb | Mejora relativa | p Holm |
|---|---:|---:|---:|---:|
| E9 · CAViaR-AS | 11,20025 | 0,22694 | 1,986 % | 0,000484 |
| E12 · CAViaR-EVT | 11,32546 | 0,10173 | 0,890 % | 0,001904 |
| E11 · Dynamic POT | 11,33070 | 0,09649 | 0,844 % | 0,002172 |

**El punto de comparación importa.** La pérdida del E0 original es 11,27320 pb al 95 %. De estas tres ampliaciones, solo la de E9 también queda por debajo del E0 original. Esa comparación adicional es descriptiva. Las tres pruebas significativas conciernen al E0 recalibrado. Los tres procedimientos transforman la misma serie de retornos. E11 y E12 comparten un umbral SAV y sus resultados no representan dos fuentes independientes de información. A nivel del 99 %, ninguna ampliación alcanza significancia ajustada.

El diagnóstico exploratorio de Giacomini–Komunjer arroja 7 rechazos al 95 % y 11 al 99 % tras Holm entre las parejas identificadas. La colinealidad de E0 con E10 impide estimar el diagnóstico para ese par en los dos niveles. Los dos pronósticos son múltiplos de la misma escala durante la prueba. En el VaR al 95 %, 11 de los 13 diagnósticos identificados rechazan la compatibilidad de los momentos al 5 % sin ajuste. El contraste conjunto es sensible a la pendiente de E0, la regularización numérica y la especificación de los instrumentos. No se usa como prueba de que añadir una señal reduzca la pérdida futura.

[Comparación incremental](../tables/T09_incremental.csv) · [Coeficientes congelados](../frozen/blend.json) · [Giacomini–Komunjer](../tables/GK.csv)

### ¿Cuánto aporta observar precios cada cinco minutos?

En el [control de frecuencia](../tables/HAR_control.csv), E14C conserva el estimador de E14 y sustituye la varianza realizada por el retorno de cuatro horas al cuadrado. Incorporar la medida de cinco minutos reduce la pérdida un 1,831 % al 95 % y un 6,455 % al 99 %. Los valores p bilaterales son 0,06468 y 0,03655. Ambos pasan a 0,07311 con Holm para dos niveles. La ventaja descriptiva justifica una réplica futura. Aún no se ha aislado un efecto estadísticamente concluyente de la frecuencia intradía. El control se refiere a HAR-QREG y no identifica por separado el mecanismo de E13.

## 5. Estabilidad y limitaciones

| Submuestra | Orígenes | Menor pérdida al 95 % | Menor pérdida al 99 % |
|---|---:|---|---|
| 2025 | 2.148 | E14 · 11,25770 | E13 · 3,44409 |
| Enero–agosto de 2026 | 1.416 | E14 · 10,45463 | E13 · 3,23902 |
| Volatilidad baja | 1.479 | E13 · 8,40729 | E13 · 2,68776 |
| Volatilidad intermedia | 1.533 | E14 · 11,34817 | E14 · 3,53321 |
| Volatilidad alta | 552 | E14 · 16,41813 | E13 · 4,59113 |

Se clasificó cada origen mediante la raíz de la RV media de las seis barras anteriores. Los cortes del ajuste inicial fueron 73,14 y 121,91 pb. Las dos clasificaciones por año y por volatilidad usan las mismas observaciones. Sus conteos no se suman entre sí. En el régimen alto se esperan solo 5,52 excedencias al 99 %. Estos resultados de [robustez](../tables/T13_regimes.csv) son descriptivos.

La estimación de extremos con umbral principal del 90 % tuvo 396 excesos en el ajuste final para E10 y 391 para E11 y E12. En validación hubo 276, 248 y 248, respectivamente. En la prueba los conteos ascendieron a 394, 383 y 383. Los umbrales alternativos 87,5 % y 92,5 % también cumplieron el mínimo de entrenamiento. Ningún exceso puntuado quedó fuera del soporte. En E11 los coeficientes de actualización se encontraron en su límite inferior. La forma de la cola apenas osciló entre 0,532463 y 0,532478 en prueba. Sería injustificado atribuir la mejora de la regresión ampliada a una fuerte dinámica de ese parámetro.

Se obtuvieron pronósticos en todos los orígenes. E0, E3, E5, E6 y E11 alcanzaron al menos un límite numérico en el ajuste final. La convergencia del algoritmo no demuestra un óptimo global. La memoria truncada, las restricciones de escala, los umbrales y las variantes intradía se documentan en los manuales. La verificación contrasta ecuaciones y cálculos, sin presumir identidad con el software original de cada autor.

[Convergencia y tiempos](../tables/T14_convergence.csv) · [Guía de estimación](estimation.md) · [Excesos y formas](../tables/POT_diagnostics.csv) · [Sensibilidad al umbral](../tables/POT_sensitivity.csv)

## Conclusión

La evidencia histórica respalda dos líneas distintas de investigación. Para la clasificación individual destacan los modelos que utilizan varianza realizada. Para el aporte incremental sobre una referencia recalibrada, la evidencia más clara al 95 % corresponde a CAViaR-AS. La combinación de los cinco componentes pierde frente a E9 en ambos niveles. Una nueva combinación elegida tras conocer esta prueba requerirá un periodo posterior independiente. Los resultados corresponden a un activo, una plataforma y un horizonte. La inferencia condiciona en los parámetros y pesos estimados. La repetición de esta muestra histórica verifica reproducibilidad computacional y deja abierta la confirmación prospectiva.
