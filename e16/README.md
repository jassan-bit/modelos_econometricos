# E16 · Combinación de HAR-QREG, Realized GARCH y CAViaR-AS

[Informe de dos páginas](E16.pdf) · [Abrir en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e16/E16.ipynb) · [Protocolo](plan.md) · [Pesos](weights.csv) · [Auditoría independiente](results/verification.json) · [Estudio E0–E15](../README.md)

**Conclusión.** Ninguna de las dos reglas superó a todos los rivales en ambos niveles. El promedio simple de los tres modelos obtuvo el menor error al 99 % en el calendario original. Su ventaja sobre Realized GARCH fue de apenas 0,073 %. En septiembre–noviembre las dos reglas superaron numéricamente a los 16 rivales al 95 %. En ese tramo ningún contraste de superioridad fue significativo tras ajustar por comparaciones múltiples.

## Qué se ajustó

Se utilizaron los 2.154 orígenes de los seis bloques bimestrales de validación de 2024. La combinación optimizada E16 minimiza la pérdida cuantílica media por separado para cada nivel, con pesos no negativos que suman uno. El control E16-EQ mantiene activos los tres componentes. Se fijó la especificación [antes de calcular las comparaciones](https://github.com/jassan-bit/modelos_econometricos/commit/d2c39a0b173f316333b77b17c3170b98c976115b).

| Regla | VaR | E14 · HAR-QREG | E13 · Realized GARCH | E9 · CAViaR-AS |
|---|---:|---:|---:|---:|
| E16 | 95 % | 0 % | 58,1993 % | 41,8007 % |
| E16 | 99 % | 0 % | 38,0440 % | 61,9560 % |
| E16-EQ | Ambos | 1/3 | 1/3 | 1/3 |

La solución del programa lineal quedó en el borde del conjunto de pesos admisibles. Eliminar E14 y volver a estimar reproduce exactamente E16. El peso nulo describe el ajuste conjunto en 2024. No implica que HAR-QREG carezca de valor predictivo. En efecto, fue el líder individual al 95 % en la muestra original. Los [pesos por prefijos](weights.csv) también muestran que su participación al 95 % fue del 42,70 % en los dos primeros bloques acumulados y cayó a cero a partir del tercero. Se verificó el valor objetivo resolviendo el programa primal y el dual.

## Resultados de las dos variantes

Cada variante se compara **por separado** con los mismos 16 rivales, por lo que hay 17 procedimientos en cada clasificación. La pérdida pinball se expresa en puntos básicos (pb) y un valor menor es mejor. La columna Holm cuenta los contrastes favorables dentro de una familia de 32 por variante y muestra. Los puestos se calculan sin redondear.

| Muestra | Nivel | Variante | Puesto | Pérdida | Mejora vs. E0 | Excedencias | Ganó por pérdida | Holm al 5 % |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Original | 95 % | E16 | 2 | 10,96263 | 2,755 % | 184 | 15/16 | 12/16 |
| Original | 95 % | E16-EQ | 2 | 10,94330 | 2,926 % | 184 | 15/16 | 12/16 |
| Original | 99 % | E16 | 3 | 3,40099 | 5,695 % | 31 | 14/16 | 11/16 |
| Original | 99 % | E16-EQ | 1 | 3,36017 | 6,826 % | 32 | 16/16 | 11/16 |
| Reserva | 95 % | E16 | 1 | 10,71356 | 2,601 % | 29 | 16/16 | 0/16 |
| Reserva | 95 % | E16-EQ | 1 | 10,69616 | 2,760 % | 28 | 16/16 | 0/16 |
| Reserva | 99 % | E16 | 5 | 3,62665 | 1,506 % | 4 | 12/16 | 0/16 |
| Reserva | 99 % | E16-EQ | 5 | 3,63387 | 1,310 % | 4 | 12/16 | 0/16 |

**Calendario original.** Son 3.564 orígenes entre el 1 de enero y el 24 de diciembre de 2025 y entre el 1 de enero y el 24 de agosto de 2026. Se conserva el horizonte de cuatro horas UTC sin solapamiento. Los componentes de E16 se eligieron tras ver la clasificación de esta muestra. La evidencia es exploratoria incluso cuando los pesos se estimaron solo con 2024. La corrección de Holm no elimina el efecto de esa selección.

- Al 95 % E14 obtuvo 10,93864 pb. E16-EQ quedó a 0,00466 pb y E16 a 0,02399 pb del primer puesto.
- Al 99 % E16-EQ obtuvo 3,36017 pb frente a 3,36261 de E13. El intervalo puntual del 95 % para la ganancia porcentual fue de −1,93 % a 2,18 % y el valor p ajustado fue 0,9462. El primer puesto numérico no demuestra una ventaja estadística.
- Frente a E15, E16 redujo la pérdida en 1,118 % al 95 % y 3,632 % al 99 %. Los valores p de Holm fueron 0,1920 y 0,0427. La reducción frente a E0 fue significativa en ambos niveles con las 32 comparaciones de E16. Si se consideran las 64 comparaciones de ambas variantes, la diferencia frente a E0 al 99 % deja de alcanzar el umbral del 5 %.
- Con el ajuste de 32 pruebas hubo 23 resultados favorables por variante, 12 al 95 % y 11 al 99 %. La sensibilidad conjunta de 64 pruebas conserva 11 por variante. La [comparación bilateral directa de las variantes](variant_comparison.csv), un diagnóstico adicional con cuatro pruebas, no encontró una diferencia significativa entre ellas.

![Mejoras del modelo optimizado en el calendario original](results/historical_gains.png)

**Reserva histórica adicional.** Se verificaron los archivos de [Binance](https://github.com/binance/binance-public-data) y se continuaron los estados de todos los modelos sin reestimar parámetros con la prueba. Del 25 al 31 de agosto se actualizaron los estados sin puntuar. Se evaluaron los 546 orígenes del 1 de septiembre al 30 de noviembre de 2026. Estos datos ya existían y habían pasado controles de integridad. No se habían usado sus resultados predictivos para elegir los tres componentes. No se trata de una prueba prospectiva. No se mezclan los dos calendarios.

Al 95 % E16 redujo la pérdida frente al mejor rival, E14, en 0,120 % y E16-EQ en 0,282 %. Al 99 % E9 lideró con 3,59042 pb y las dos combinaciones quedaron por detrás de E9, E8, E15 y E14. Ambas registraron cuatro excedencias frente a 5,46 esperadas. El número de eventos limita la precisión de la inferencia. Las diferencias favorables por pérdida fueron 28 de 32 en cada variante, con cero rechazos favorables tras Holm.

**Calibración.** En las dos muestras las pruebas individuales de Kupiec, independencia y cobertura condicional de Christoffersen y DQ no rechazaron al 5 % para E16 ni para E16-EQ. Esto es compatible con la calibración, sin garantizarla. No hubo cruces de cuantiles en las combinaciones en prueba.

**Ablación.** Retirar E14 reproduce E16. En la reserva, retirar E9 elevó la pérdida al 95 % y al 99 % en 0,138 y 0,135 pb. Retirar E13 la redujo en 0,075 y 0,052 pb. Estas son comparaciones auxiliares del [estudio de ablación](results/ablation.csv). Ninguna cambió el modelo seleccionado.

## Evidencia y reproducción

| Muestra y regla | Clasificación y MCS | Contrastes y bootstrap | Cobertura | Figura vectorial |
|---|---|---|---|---|
| Original · E16 | [Puestos](results/historical_ranking.csv) | [32 contrastes](results/historical_pairs.csv) | [Pruebas](results/historical_coverage.csv) | [PDF](results/historical_gains.pdf) |
| Original · E16-EQ | [Puestos](results/historical_equal_ranking.csv) | [32 contrastes](results/historical_equal_pairs.csv) | [Pruebas](results/historical_equal_coverage.csv) | [PDF](results/historical_equal_gains.pdf) |
| Reserva · E16 | [Puestos](results/extension_ranking.csv) | [32 contrastes](results/extension_pairs.csv) | [Pruebas](results/extension_coverage.csv) | [PDF](results/extension_gains.pdf) |
| Reserva · E16-EQ | [Puestos](results/extension_equal_ranking.csv) | [32 contrastes](results/extension_equal_pairs.csv) | [Pruebas](results/extension_equal_coverage.csv) | [PDF](results/extension_equal_gains.pdf) |

Los archivos incluyen p unilateral, p bilateral, Holm, diagnóstico inverso y sensibilidad conjunta de 64 contrastes. Las pruebas Diebold–Mariano emplean HAC Bartlett con 41 rezagos físicos. Los intervalos por contraste se calcularon mediante 4.999 remuestreos emparejados de bloques circulares de 42 barras, con alternativas de 18 y 84 y semilla 42. La comparación por año se conserva para [E16](results/historical_years.csv) y [E16-EQ](results/historical_equal_years.csv). Para las fórmulas y supuestos, véanse el [plan](plan.md) y el [manual de inferencia](../docs/infer.md).

La ejecución completa comprueba que las 3.960 barras de entrenamiento reproducen los parámetros congelados y que el prefijo de 3.564 orígenes reproduce los [pronósticos anteriores](../forecasts/test). La diferencia máxima observada fue cero. Un corte dentro de la reserva, perturbando la respuesta y la RV contemporáneas, tampoco cambió los pronósticos ya emitidos. [Control del prefijo](results/replay.json) · [Integridad de la extensión](results/extension_quality.json) · [Archivos fuente](results/extension_sources.csv).

Desde la raíz del repositorio, con las [dependencias originales](../requirements.txt) y las [versiones de referencia](../environment-lock.txt), se puede ejecutar cualquiera de los dos modos.

```bash
# Verificar los pesos, puntuar y contrastar desde el archivo de pronósticos
python -m e16.run --from-archives --out .local/e16_offline
# Reconstruir el historial y extender los modelos desde los precios
python -m e16.run --out .local/e16_full
# Diagnóstico adicional entre ambas combinaciones
python -m e16.variant_check
```

El [cuaderno](E16.ipynb) usa un entorno temporal sin Drive. La opción predeterminada utiliza los pronósticos conservados. El modo completo obtiene los precios y reconstruye E0–E15 con Python y g++ a partir del ajuste histórico y los pesos congelados. En ambos casos se usan los [pronósticos de validación](../forecasts/validation) para reconstruir los pesos de E16. El [cuaderno base](../Paper5.ipynb) permite regenerar también la validación. El [script de verificación independiente](independent.py) reconstruye puntuaciones, posiciones, excedencias, DM y Holm desde registros por origen. El [generador del resumen PDF](report.py) requiere adicionalmente ReportLab 4.4.10, Lato y fontconfig.


[Registro de reproducción](reproduction.json). Una réplica completa con los archivos mensuales verificados en caché reprodujo los 32 archivos de resultados byte por byte. Las cinco celdas de código del cuaderno se ejecutaron localmente desde un clon público en un entorno aislado. Los 29 archivos comparables del modo de pronósticos archivados fueron idénticos. La interfaz alojada de Colab no se probó.
