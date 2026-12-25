# E18 · ¿Mejora el VaR de Bitcoin si se elige un modelo para cada nivel?

[Pruebas de significación](significancia/README.md) · [Informe de dos páginas](E18.pdf) · [Especificación matemática](plan.md) · [Abrir en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e18/E18.ipynb) · [8.508 pronósticos](results/forecasts.parquet) · [Auditoría](results/verification.json)

**E18 compartió el primer puesto en ambos niveles del calendario original. La ventaja no se mantuvo en los dos periodos posteriores.** Al 95 % reproduce a E17 y al 99 % a E16-EQ. La ventaja de usar el par completo frente a mantener uno solo de esos procedimientos en ambos niveles fue pequeña y estadísticamente inconclusa.

La regla se propuso después de conocer las clasificaciones de [E17](../e17/README.md) y [E16-EQ](../e16/README.md). Los pronósticos originales se generaron sin usar respuestas futuras. La **selección por nivel es retrospectiva** en los tres periodos. Ni el remuestreo ni la corrección por multiplicidad resuelven ese sesgo de selección.

## Qué pronostica E18

Se mantienen BTCUSDT al contado en Binance, barras de cuatro horas sin solapamiento y seis orígenes diarios a partir de las 00 UTC. Se pronostica el cuantil superior de la pérdida logarítmica de una posición larga en puntos básicos (pb). Los dos procedimientos usan HAR-QREG (E14), Realized GARCH (E13) y CAViaR-AS (E9).

| VaR | Procedimiento | Regla | HAR-QREG | Realized GARCH | CAViaR-AS |
|---|---|---|---:|---:|---:|
| 95 % | E17 | Volatilidad baja | 16,03 % | 67,95 % | 16,03 % |
| 95 % | E17 | Intermedia | 8,57 % | 51,80 % | 39,62 % |
| 95 % | E17 | Alta | 13,79 % | 27,38 % | 58,83 % |
| 99 % | E16-EQ | Todos los regímenes | 1/3 | 1/3 | 1/3 |

Las cifras se redondean solo para presentación. E17 usa la raíz de la media de la varianza realizada de las seis barras anteriores, calculadas con retornos de cinco minutos. Los puntos de corte proceden del ajuste inicial de 2023 y los [pesos completos](../e17/weights.csv) de la validación cronológica de 2024. E18 no vuelve a estimarlos. En **4.254 orígenes** el VaR al 99 % siempre superó al del 95 %. La separación mínima fue de 53,98 pb.

## Resultado principal por nivel

Se comparan 20 procedimientos en la misma clasificación. Cada puesto es compartido con la fuente de E18. Un valor positivo en la columna de mejora señala menor pérdida frente a E0, GARCH(1,1)-t. Las dos últimas columnas cuentan victorias frente a los 18 pronósticos distintos. El orden se calcula con las pérdidas sin redondear.

| Muestra | Orígenes | Nivel | Pérdida E18 (pb) | Puesto | Mejora vs. E0 | Menor pérdida | Con Holm |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 3.564 | 95 % | 10,93653 | 1.º | +2,986 % | 18/18 | 12/18 |
| Original | 3.564 | 99 % | 3,36017 | 1.º | +6,826 % | 18/18 | 9/18 |
| Sep.–nov. 2026 | 546 | 95 % | 10,73184 | 4.º | +2,435 % | 15/18 | 0/18 |
| Sep.–nov. 2026 | 546 | 99 % | 3,63387 | 7.º | +1,310 % | 12/18 | 0/18 |
| 1–24 dic. 2026 | 144 | 95 % | 24,48601 | 6.º | −0,208 % | 13/18 | 0/18 |
| 1–24 dic. 2026 | 144 | 99 % | 7,16263 | 14.º | −9,649 % | 5/18 | 0/18 |

El calendario original comprende del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026, inclusive. De los 19 rivales, E18 superó numéricamente a **17 en los dos niveles**. Frente a E17 empató al 95 % y mejoró el 1,099 % al 99 % (p ajustado de 0,4609). Frente a E16-EQ mejoró el 0,062 % al 95 % (p ajustado de 1) y empató al 99 %. Los dos empates se verificaron pronóstico por pronóstico.

![Mejora de E18 por modelo, periodo y nivel de VaR](results/comparison.png)

En la muestra original, nueve rivales tuvieron mayor pérdida en los dos niveles con evidencia favorable a E18 tras Holm. Fueron E0, E3, E4, E5, E6, E7, E10, E11 y E12. Los valores p ajustados frente a E0 fueron 0,00370 y 0,04963. En cambio, las ventajas respecto a los mejores modelos individuales fueron de apenas 0,019 % frente a HAR-QREG al 95 % y 0,073 % frente a Realized GARCH al 99 %, ambas con p ajustado de 1.

Se aplicó Diebold–Mariano unilateral con HAC Bartlett a 41 rezagos de calendario. La familia de Holm incluye 36 contrastes por periodo, después de excluir las dos identidades. Los intervalos de confianza puntuales del 95 % usan 4.999 réplicas de bloques circulares de 42 barras y semilla 42. Se incluyen sensibilidades a 18 y 84 barras, los contrastes inversos y el conjunto de confianza de modelos (MCS) con las trayectorias idénticas agrupadas. [Figura vectorial](results/comparison.pdf) · [Detalles de inferencia](../docs/infer.md)

## Evaluación secundaria del par de pronósticos

Para comparar E18 con un procedimiento que suministra ambos cuantiles, calculamos la media de las dos pérdidas por origen, con igual peso. Esta decisión de análisis mantiene la escala en pb y permite que una mejora en un nivel compense una pérdida en el otro. Holm se aplica aquí a 19 pruebas por periodo. Las columnas de mejora indican el cambio relativo frente a cada componente utilizado en ambos niveles.

| Periodo | Pérdida media (pb) | Puesto de E18 | Primero | Vs. E16-EQ | p Holm | Vs. E17 | p Holm | Con Holm |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Original | 7,14835 | 1.º | E18 | +0,047 % | 0,7360 | +0,260 % | 0,2533 | 14/19 |
| Sep.–nov. 2026 | 7,18285 | 5.º | E17 | −0,249 % | 1,0000 | −0,829 % | 1,0000 | 0/19 |
| 1–24 dic. 2026 | 15,82432 | 10.º | E10 | +0,521 % | 1,0000 | −0,748 % | 1,0000 | 0/19 |

En la muestra original, el intervalo del 95 % del cambio frente a E16-EQ fue de −0,295 % a +0,391 %. Frente a E17 fue de −0,051 % a +0,594 %. Ambos incluyen el cero. El incremento de precisión sobre sus componentes sigue siendo incierto.

**Sensibilidad a los pesos de evaluación.** E18 queda primero en el calendario original para cualquier ponderación estrictamente positiva de ambas pérdidas. Al asignar todo el peso a un único nivel reaparece el empate. En septiembre–noviembre, E14 y E16 superan numéricamente a E18 en los dos niveles. En diciembre lo hacen E0, E3, E9, E10 y E15. Por tanto, ninguna ponderación no negativa con suma uno coloca a E18 primero en esos dos periodos. [Cálculo de los intervalos de pesos](results/sensitivity.json)

## Cobertura del riesgo

| Muestra | Nivel | Excedencias | Esperadas | Tasa | p Kupiec | p independencia | p cobertura condicional | p DQ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 95 % | 186 | 178,20 | 5,22 % | 0,5516 | 0,2874 | 0,4756 | 0,6195 |
| Original | 99 % | 32 | 35,64 | 0,90 % | 0,5329 | 0,4462 | 0,6160 | 0,9554 |
| Sep.–nov. | 95 % | 29 | 27,30 | 5,31 % | 0,7409 | 0,0709 | 0,1854 | 0,4176 |
| Sep.–nov. | 99 % | 4 | 5,46 | 0,73 % | 0,5097 | 0,8078 | 0,7812 | 0,9975 |
| Diciembre | 95 % | 18 | 7,20 | 12,50 % | 0,00046 | 0,8376 | 0,0021 | 0,00063 |
| Diciembre | 99 % | 2 | 1,44 | 1,39 % | 0,6578 | 0,0115 | 0,0372 | <0,0001 |

En diciembre la frecuencia de excedencias del VaR al 95 % fue 2,5 veces la nominal. La cobertura de Kupiec, la cobertura condicional y DQ rechazan al 5 %. Al 99 %, los dos excesos ocurrieron en barras consecutivas del 3 de diciembre, con orígenes a las 04 y 08 UTC. Las pruebas de independencia, cobertura condicional y DQ rechazan, aunque la inferencia asintótica sobre tan pocos casos es frágil. Se comunican estos diagnósticos sin ajuste conjunto. La falta de rechazo en los otros periodos tampoco prueba calibración perfecta.

La precisión varía dentro de los periodos. En 2025 E18 quedó tercero y segundo por nivel, y en enero–agosto de 2026 primero y segundo. En septiembre–noviembre ocupó el puesto 17 en ambos niveles en volatilidad intermedia. En diciembre 99 de 144 barras pertenecieron al régimen alto y solo una al bajo. Esos subgrupos son descriptivos.

## Tablas y reproducción

| Periodo | Por nivel | 36 pruebas y 2 identidades | Cobertura | Subgrupos | Promedio | 19 pruebas |
|---|---|---|---|---|---|---|
| Original | [Clasificación](results/historical_ranking.csv) | [Pares](results/historical_pairs.csv) | [Pruebas](results/historical_coverage.csv) | [Detalle](results/historical_subgroups.csv) | [Clasificación](results/historical_joint_ranking.csv) | [Pares](results/historical_joint_pairs.csv) |
| Sep.–nov. | [Clasificación](results/extension_ranking.csv) | [Pares](results/extension_pairs.csv) | [Pruebas](results/extension_coverage.csv) | [Detalle](results/extension_subgroups.csv) | [Clasificación](results/extension_joint_ranking.csv) | [Pares](results/extension_joint_pairs.csv) |
| Diciembre | [Clasificación](results/december_ranking.csv) | [Pares](results/december_pairs.csv) | [Pruebas](results/december_coverage.csv) | [Detalle](results/december_subgroups.csv) | [Clasificación](results/december_joint_ranking.csv) | [Pares](results/december_joint_pairs.csv) |

Se leen los [paneles de E17](../e17/results) y se conserva por separado el [archivo de E18](results/forecasts.parquet). La columna `source_model` identifica la fuente. La [auditoría independiente](independent.py) reconstruye las dos reglas desde E14, E13 y E9, comprueba calendario, cruces, pérdidas, tasas, puestos, DM y Holm y verifica el análisis de sensibilidad. Desde la raíz del proyecto con las [dependencias comunes](../requirements.txt) se puede ejecutar lo siguiente.

```bash
python -m e18.run --out .local/e18_offline
python -m e18.run --from-prices --out .local/e18_full
python -m e18.independent
```

Ambos modos validan el ajuste de E17 desde los pronósticos de validación archivados. El segundo reconstruye además los pronósticos de prueba desde precios y exige que coincidan con los paneles originales. El [cuaderno del estudio base](../Paper5.ipynb) regenera la validación desde precios. El [generador opcional del informe](report.py) usa ReportLab 4.4.10, pypdf 6.21.4, Lato y fontconfig.

[Registro de reproducción](reproduction.json) · [Código y resultados auditados](https://github.com/jassan-bit/modelos_econometricos/commit/4b180ce0acacfefe76ad89e7b6246327f4b1070e) · [Cuaderno E18](E18.ipynb). Se probaron las cinco celdas de código en un entorno local aislado desde un clon público. Tanto esa ejecución como la realizada desde precios con los archivos verificados en caché reprodujeron los 23 archivos de resultados byte por byte. No se ejecutó la infraestructura alojada de Colab.
