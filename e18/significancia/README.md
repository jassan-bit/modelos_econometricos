# Significación estadística de E18

[Informe en PDF](Significancia_E18.pdf) · [Abrir en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e18/significancia/Significancia_E18.ipynb) · [Valores p e intervalos](contrastes.csv) · [Resumen](resumen.csv) · [Cobertura](cobertura.csv) · [Todos los pares](todos_los_pares.csv)

**E18 no acreditó una ventaja significativa sobre E17 ni sobre E16-EQ.** En la muestra original de 3.564 orígenes, la prueba unilateral del protocolo detectó una reducción de la pérdida en ambos niveles frente a nueve rivales. La prueba bilateral, añadida como análisis de sensibilidad, detectó una diferencia en favor de E18 en ambos niveles frente a dos rivales. Los resultados corresponden a la regla E17 al 95 % y E16-EQ al 99 %. En cada nivel se excluye del contraste el pronóstico idéntico al de E18.

## Prueba principal y sensibilidad bilateral

El análisis mantiene el [diseño de E18](../plan.md). Para cada rival se calcula la diferencia de pérdidas cuantílicas en los mismos orígenes, $d_t=S_{rival,t}-S_{E18,t}$. Un valor positivo favorece a E18. El contraste de [Diebold y Mariano (1995)](https://doi.org/10.1080/07350015.1995.10524599) usa el estimador HAC de Bartlett con 41 rezagos de cuatro horas de calendario. Se respeta el hueco entre los tramos de la muestra original. Se usa el umbral del 5 % después del ajuste de [Holm (1979)](https://www.jstor.org/stable/4615733).

- **Unilateral del protocolo.** La hipótesis nula es $E[d_t]\le0$ y la alternativa es $E[d_t]>0$. En el histórico hay ventajas en ambos niveles sobre E0, E3, E4, E5, E6, E7, E10, E11 y E12.
- **Bilateral complementaria.** La hipótesis nula es $E[d_t]=0$ y la alternativa es $E[d_t]\ne0$. Se revisa el signo de la diferencia tras el ajuste. En ambos niveles se mantienen los resultados favorables frente a EGARCH-t (E4) y GAS-t (E7).
- **Media de las dos pérdidas.** Se promedian ambas pérdidas por origen antes de comparar. Esta prueba secundaria puede detectar una ventaja concentrada en un único nivel. Se ajustan 19 pruebas, separadas de la familia principal de 36. La significación de la media no implica significación en ambos niveles.

### Resultados seleccionados del calendario original

Los valores p de las dos últimas columnas incluyen Holm. Los intervalos del 95 % son puntuales, obtenidos con 4.999 réplicas emparejadas de bloques circulares de 42 barras, semilla 42. Un intervalo puntual puede excluir cero aunque la prueba ajustada no rechace.

| Rival | Criterio | Mejora | IC 95 % de la mejora | p unilateral | p bilateral |
|---|---|---:|---:|---:|---:|
| E0 | VaR 95 % | +2,986 % | [1,539 %, 4,400 %] | 0,00370 | 0,00740 |
| E0 | VaR 99 % | +6,826 % | [2,537 %, 11,293 %] | 0,04963 | 0,09926 |
| E4 | VaR 95 % | +2,654 % | [1,318 %, 3,995 %] | 0,00573 | 0,01147 |
| E4 | VaR 99 % | +7,702 % | [4,464 %, 11,024 %] | 0,00017 | 0,00035 |
| E7 | VaR 95 % | +2,915 % | [1,518 %, 4,253 %] | 0,00257 | 0,00515 |
| E7 | VaR 99 % | +8,768 % | [5,529 %, 11,653 %] | <0,00001 | <0,00001 |
| E16-EQ | VaR 95 % | +0,062 % | [−0,387 %, 0,510 %] | 1,00000 | 1,00000 |
| E17 | VaR 99 % | +1,099 % | [−0,221 %, 2,489 %] | 0,46094 | 0,92188 |
| E16-EQ | Media | +0,047 % | [−0,295 %, 0,391 %] | 0,73604 | 1,00000 |
| E17 | Media | +0,260 % | [−0,051 %, 0,594 %] | 0,25329 | 0,50657 |

La muestra original de BTCUSDT spot de Binance abarca del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026 (UTC). En septiembre–noviembre de 2026 (546 orígenes) y del 1 al 24 de diciembre (144), ninguna diferencia de precisión de E18 respecto de sus rivales alcanzó significación después de Holm. El tamaño reducido de estas muestras limita la capacidad de detectar diferencias.

## Cuánto cambia la conclusión con la multiplicidad

Las columnas de recuentos siempre se refieren al calendario original. Se conservan las pruebas del protocolo y se agregan verificaciones de sensibilidad. Las correcciones ampliadas se aplican por separado. Ninguna de ellas equivale a una evaluación prospectiva.

| Familia | VaR 95 % | VaR 99 % | Rivales superados en ambos | Media |
|---|---:|---:|---:|---:|
| Unilateral, 36 pruebas por periodo | 12/18 | 9/18 | 9 | 14/19 |
| Bilateral, 36 pruebas por periodo | 7/18 | 3/18 | 2 | 14/19 |
| Unilateral, 108 pruebas de los tres periodos | 6/18 | 3/18 | 2 | 11/19 |
| Bilateral, 108 pruebas de los tres periodos | 5/18 | 3/18 | 2 | 9/19 |
| Bilateral, 342 comparaciones entre todos los pares por periodo | 1/18 | 2/18 | 0 | 6/19 |

La última fila considera la posibilidad de haber destacado cualquier procedimiento observado. Tras agrupar pronósticos idénticos hay 19 trayectorias distintas por nivel. Las 171 parejas por nivel forman una familia bilateral de 342. E18 supera a E1 al 95 % y a E4 y E7 al 99 %. Frente a E7 al 95 % se obtiene p ajustado de 0,05148. En la columna de la media se usan familias separadas de 19, 57 o 190 pruebas, respectivamente. Esta sensibilidad solo abarca los modelos efectivamente comparados. La elección retrospectiva de E18 tras conocer los resultados requiere confirmación en datos nuevos.

## Calibración

La [tabla de cobertura](cobertura.csv) añade Holm sobre los ocho diagnósticos por periodo, dos niveles por cuatro pruebas. Se conservan los valores p sin ajustar del análisis original. Ni el calendario original ni septiembre–noviembre presentan rechazos al 5 %. En diciembre el VaR al 95 % registró 18 excedencias en 144 barras (12,5 % frente al 5 % nominal). Con el ajuste de ocho pruebas rechazan Kupiec (0,00324), cobertura condicional (0,01064) y DQ (0,00377). Al 99 % las dos excedencias fueron consecutivas. Rechazan independencia (0,04597) y DQ (<0,00001). La inferencia asintótica es especialmente frágil con 1,44 excesos esperados.

## Reproducción

Desde la raíz del proyecto con las [dependencias fijadas](../../environment-lock.txt), ejecutar `python -m e18.significance`. El [código](../significance.py) reconstruye la pérdida desde los pronósticos almacenados, contrasta los estadísticos HAC con sumas por rezago, compara dos implementaciones de Holm y verifica los cuatro CSV. Se conserva también el [informe original del modelo](../README.md). El generador del PDF usa ReportLab, Lato y fontconfig.

La réplica del [cuaderno](Significancia_E18.ipynb) se ejecutó en Python 3.12 local, con un entorno aislado y un [clon público](https://github.com/jassan-bit/modelos_econometricos/commit/c567bc2fe4ae31387b9592a19bd35c8275131fec). El ZIP pasó la verificación de integridad y las cuatro tablas coincidieron byte por byte. No se ejecutó en la infraestructura alojada de Colab.
