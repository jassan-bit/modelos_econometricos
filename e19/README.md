# E19 · Estacionalidad, volatilidad realizada y VaR de Bitcoin

[Informe de dos páginas](E19.pdf) · [Cuaderno en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e19/E19.ipynb) · [Método y criterio de éxito](plan.md) · [Contrastes](results/pairs.csv) · [Ranking completo](results/ranking.csv) · [Auditoría](results/verification.json)

**E19 obtuvo el primer puesto entre 21 procedimientos en el calendario original al 95 % y al 99 %. La reducción de pérdida frente a E18, E17 y E16-EQ fue significativa únicamente al 95 %.** La hipótesis de superioridad conjunta requería seis contrastes favorables. Se cumplieron tres. Al 99 % E19 también subestimó la frecuencia de pérdidas extremas.

La [especificación y los coeficientes quedaron fijados en GitHub](https://github.com/jassan-bit/modelos_econometricos/commit/71a0454b1a9a0ae30b4a7ea959fe866b96d7fe43) antes de calcular la puntuación de E19 en los tres periodos. Las fechas ya se habían analizado con E18. Esta es evidencia retrospectiva y la repetición de experimentos sobre los mismos periodos limita su interpretación confirmatoria. Se mantuvo la configuración elegida en 2024 sin ajustarla a los resultados de 2025–2026.

## Los seis contrastes principales

Se pronostica la pérdida logarítmica de una posición larga sobre BTCUSDT al contado de Binance, en puntos básicos (pb). Se evaluaron 3.564 orígenes de cuatro horas no solapados, desde el 1 de enero hasta el 24 de diciembre de 2025 y desde el 1 de enero hasta el 24 de agosto de 2026, inclusive. Los pronósticos usan información conocida en cada apertura UTC. Una mejora positiva indica menor pérdida pinball media.

| VaR | Rival | Pérdida rival | Pérdida E19 | Mejora | IC 95 % de la mejora | DM | p Holm unilateral | p Holm bilateral |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 95 % | E18 | 10,93653 | 10,09531 | +7,692 % | [4,65 %, 10,76 %] | 4,661 | 0,00000786 | 0,00001572 |
| 95 % | E17 | 10,93653 | 10,09531 | +7,692 % | [4,65 %, 10,76 %] | 4,661 | 0,00000786 | 0,00001572 |
| 95 % | E16-EQ | 10,94330 | 10,09531 | +7,749 % | [4,81 %, 10,65 %] | 4,966 | 0,00000205 | 0,00000410 |
| 99 % | E18 | 3,36017 | 3,24084 | +3,551 % | [−3,07 %, 9,98 %] | 1,073 | 0,28330 | 0,56660 |
| 99 % | E17 | 3,39750 | 3,24084 | +4,611 % | [−2,09 %, 11,09 %] | 1,356 | 0,26256 | 0,52512 |
| 99 % | E16-EQ | 3,36017 | 3,24084 | +3,551 % | [−3,07 %, 9,98 %] | 1,073 | 0,28330 | 0,56660 |

El contraste de Diebold–Mariano usa el diferencial de pérdida del rival menos la de E19, con HAC Bartlett a 41 rezagos de calendario. El contraste unilateral se ajusta con Holm al 5 % sobre los seis pares de rival y nivel de cada periodo. Las dos comparaciones que se repiten se deben a que [E18](../e18/README.md) reproduce a E17 al 95 % y a E16-EQ al 99 %. Con Holm sobre cuatro contrastes distintos, los dos del 95 % conservan valores p menores a 0,00001 y los dos del 99 % tienen p de 0,17504. El análisis bilateral da la misma conclusión por nivel.

Los intervalos puntuales del 95 % utilizan 4.999 réplicas emparejadas por bloques circulares de 42 barras, semilla 42. Con 18 y 84 barras todos los intervalos del calendario original al 95 % continúan por encima de cero y todos los del 99 % incluyen cero. En el conjunto de confianza de modelos (MCS) del 95 %, E19 es el único procedimiento retenido al VaR del 95 %. Al VaR del 99 % también se retienen sus tres rivales principales, entre otros. [Métodos de inferencia](../docs/infer.md)

![Mejoras porcentuales de E19, intervalos de confianza y valores p de Holm en los tres periodos](results/gains.png)

## Qué cambia en E19

La especificación propia combina una regresión HAR de la logvolatilidad realizada y un perfil de 18 celdas. Se cruzan las seis aperturas UTC con tres tipos de día, de lunes a viernes, sábado y domingo. Tras retirar el componente periódico se usan los promedios anteriores de 1, 6 y 42 barras. Se añaden la actividad de los últimos 30 y 60 minutos de la barra ya cerrada, la proporción de semivarianza negativa, el retorno normalizado y una medida de saltos. La escala prevista recupera el componente periódico de la hora que se pronostica. Se estima el cuantil sobre las pérdidas estandarizadas de entrenamiento.

Los antecedentes son el [modelo HAR de Corsi](https://doi.org/10.1093/jjfinec/nbp001) y el [análisis de periodicidad de Hansen, Kim y Kimbrough](https://doi.org/10.1093/jjfinec/nbac034). La agrupación del calendario, los predictores y el procedimiento de selección de E19 se especifican en el [diseño matemático](plan.md).

Se evaluaron 36 configuraciones por nivel en seis ventanas expansivas de 2024, con 2.154 predicciones de validación por configuración. Ambas soluciones eligieron las variables intradía y una elasticidad de 0,8. Al 95 % se eligió intensidad estacional 1,25 con distribución t de Student y al 99 % intensidad 1 con cuantil empírico. La elasticidad en ambos niveles y la intensidad al 95 % están en el borde de la rejilla, lo que limita las conclusiones sobre su optimalidad. Las pérdidas de validación fueron 11,98623 y 3,76796 pb aproximadamente. La validación formó parte del proceso de selección.

El ajuste final partió de las 3.960 barras admitidas hasta el 24 de diciembre de 2024. Para disponer de 42 rezagos consecutivos se omitieron las primeras 42 barras y las 42 posteriores a la discontinuidad del calendario de entrenamiento de 2023. Se conservaron 3.876 filas para la regresión y los cuantiles. Los 72 ajustes de escala de validación convergieron desde los dos inicios de la distribución t. No hubo cruces de cuantiles en los 4.254 orígenes de evaluación.

[Rejilla](grid.csv) · [Bloques de validación](folds.csv) · [Diagnósticos de ajuste](diagnostics.csv) · [Pronósticos seleccionados de 2024](validation.parquet) · [Parámetros fijados](freeze.json)

## Estabilidad y calibración

| Periodo | VaR | Orígenes | Puesto | Pérdida (pb) | Mejora frente a E18 | Excesos | Esperados | p Kupiec | p DQ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 95 % | 3.564 | 1 | 10,09531 | +7,69 % | 178 | 178,20 | 0,9877 | 0,6538 |
| Original | 99 % | 3.564 | 1 | 3,24084 | +3,55 % | 49 | 35,64 | 0,0333 | 0,0047 |
| Sep.–nov. 2026 | 95 % | 546 | 1 | 9,94104 | +7,37 % | 26 | 27,30 | 0,7970 | 0,6470 |
| Sep.–nov. 2026 | 99 % | 546 | 15 | 3,71842 | −2,33 % | 7 | 5,46 | 0,5256 | 0,0376 |
| 1–24 dic. 2026 | 95 % | 144 | 20 | 27,81219 | −13,58 % | 19 | 7,20 | 0,00015 | <0,0001 |
| 1–24 dic. 2026 | 99 % | 144 | 19 | 9,90124 | −38,23 % | 5 | 1,44 | 0,0199 | <0,0001 |

- **Muestra original.** El VaR al 95 % tuvo 4,994 % de excedencias. Ninguno de los cuatro diagnósticos de cobertura rechazó al 5 %. La reducción frente a E18 fue del 8,59 % en 2025 y del 6,22 % en enero–agosto de 2026. Al 99 % hubo 1,375 % de excedencias, y las pruebas individuales de Kupiec y DQ rechazaron. El VaR medio de E19 fue 233,03 pb frente a 270,80 pb de E18 al 99 %. Una menor pérdida media no implica calibración correcta de la cola.
- **Septiembre–noviembre.** Al 95 % la prueba frente a E18 pasó de p unilateral de 0,0286 a p ajustado de 0,1716. Al 99 % la pérdida de E19 fue mayor que la de los tres rivales.
- **Diciembre.** E19 perdió numéricamente frente a los tres rivales en ambos niveles. Se excedió el VaR en el 13,19 % y 3,47 % de las barras. La muestra es corta y la inferencia asintótica al 99 % requiere especial cautela. No hubo superioridad significativa tras Holm en ninguno de los dos periodos adicionales.

Se reportan por separado los valores p individuales de calibración, sin ajuste conjunto. [Cobertura completa](results/coverage.csv) · [Estabilidad por año, régimen, día y hora](results/subgroups.csv)

## Qué aportan los componentes

En la [ablación](results/ablation.csv), retirar el perfil horario y semanal elevó la pérdida original al 95 % en 0,74302 pb y al 99 % en 0,01115 pb. Al retirar las variables intradía adicionales, aumentó 0,05163 y 0,03255 pb. El control sin amortiguación obtuvo pérdidas ligeramente menores en los dos niveles. Estos resultados descriptivos se conservan sin elegir otro modelo tras la prueba.

El desglose señala una debilidad del 99 %. En las 594 barras históricas que comenzaron a las 04 UTC se registraron 14 excedencias frente a 5,94 esperadas. Los sábados hubo 10 en 510 frente a 5,10 esperadas. Son cortes exploratorios que se superponen. El resultado debe verificarse con nuevas observaciones antes de modificar la regla. Las reducciones de pérdida miden precisión y no equivalen a beneficios financieros.

## Reproducción

[Cuaderno](E19.ipynb) · [Código del modelo](model.py) · [Auditoría independiente](independent.py) · [Pronósticos](results/forecasts.parquet) · [Controles](results/controls.parquet) · [Figura vectorial](results/gains.pdf)

Desde la raíz del proyecto, con las [dependencias fijadas](../environment-lock.txt), se pueden ejecutar los siguientes comandos.

```bash
python -m e19.lock
python -m e19.run --out .local/e19_replica
python -m e19.run --from-prices --out .local/e19_prices
python -m e19.independent
python -m e19.check_formula
```

El primer modo de ejecución usa el [prefijo de desarrollo](development.parquet) y las [barras posteriores](inputs). El segundo vuelve a obtener las entradas de E19 a partir de 47 ZIP mensuales y 24 diarios de cinco minutos. Se cotejan sus SHA-256 con los manifiestos del [estudio base](../audit/sources_5m.csv), la [extensión](../e17/results/extension_sources.csv) y [diciembre](../e17/results/daily_sources.csv). Las entradas se indexan por apertura y solo se conocen al cierre. Los rivales proceden de los paneles publicados de E17 y E18. Sus cuadernos permiten reconstruirlos.

La [prueba de causalidad](results/prefix.csv) truncó el historial en nueve orígenes y sustituyó simultáneamente los datos de la barra objetivo. El cambio máximo fue inferior a 0,000000001 pb. La verificación directa de las ecuaciones reprodujo los 8.508 pronósticos con error máximo inferior a 1,60 × 10⁻¹² pb. El [registro de tiempos](timings.json) corresponde a una corrida local. La comprobación opcional de igualdad binaria se ejecuta con `python -m e19.audit` en el entorno de referencia. El [generador de PDF](report.py) requiere ReportLab, pypdf, Lato y fontconfig.

El [registro de reproducción](reproduction.json) documenta la réplica desde precios con caché verificada y las cinco celdas ejecutadas en Python local aislado desde un [clon público](https://github.com/jassan-bit/modelos_econometricos/commit/e2bf33b27fda7cf6ffba3ffd18edeb58fd8c39e4). Ambas reprodujeron los 11 archivos de resultados byte por byte. No se ejecutó en la infraestructura alojada de Colab.
