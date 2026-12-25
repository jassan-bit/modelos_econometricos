# Estadística descriptiva y auditoría de la estimación

[Calendario bimestral](plan.md) · [Ecuaciones de los 16 procedimientos](T03_models.md) · [Escala y regímenes](vol.md) · [Cuantiles y colas](tails.md)

Las cuatro tablas se reconstruyen con [summary_fits.py](../summary_fits.py) una vez que [forecast.py](../forecast.py) registra la igualdad entre los parámetros congelados y los reproducidos. El programa de resumen utiliza los registros del ajuste y las barras ya preparadas. No ejecuta optimizadores. Para repetir el resumen desde la raíz del repositorio con los paneles locales disponibles, ejecutar

~~~bash
python -B summary_fits.py
~~~

La función `generate(directory)` admite una carpeta alternativa para verificar archivos sin sobrescribir los originales. La comparación de parámetros abarca los quince procedimientos individuales y el control E14C. La combinación E15 se verifica por separado a partir de sus pesos y las brechas de dualidad de los dos problemas lineales.

## Tabla 1. Distribuciones y cobertura temporal

[T01_descriptive.csv](../tables/T01_descriptive.csv) describe barras de cuatro horas. La columna `n` cuenta observaciones y `n_days` cuenta fechas de apertura UTC. `last_target` es el cierre de la última barra objetivo. La columna `interruptions` cuenta saltos de duración distinta de cuatro horas entre filas consecutivas de ese subconjunto. Un salto puede deberse a una exclusión del calendario. Su duración y procedencia se contrastan con [las particiones](../audit/T02_partitions.csv) y [la máscara](../audit/eligibility.csv.gz).

| Filas | Observaciones | Cómo interpretarlas |
|---|---:|---|
| train_initial | 1.644 | Ajuste anterior a V1. Se excluye la ventana histórica definida en el plan. |
| train_final | 3.960 | Ajuste final hasta el 24 de diciembre de 2024. Incluye la validación. |
| validation | 2.154 | Orígenes puntuados del 1 de enero al 24 de diciembre de 2024. Las filas V1 a V6 los desglosan. |
| test2025 | 2.148 | 358 días puntuados en 2025. |
| test2026 | 1.416 | 236 días puntuados en 2026. |
| test | 3.564 | Unión de las dos filas anuales, sin el margen de diciembre de 2025. |
| all_retained | 7.608 | Total de barras retenidas, incluidas las que solo sirven para actualizar estados en algún tramo. |

Las filas contienen agregados solapados. Por ejemplo, sumar train_final y validation duplicaría las 2.154 barras de validación. Las variables con prefijo `r_` describen retornos logarítmicos en pb, salvo la proporción de retornos negativos, la asimetría y el exceso de curtosis, que son adimensionales. Se utiliza la desviación estándar muestral y los coeficientes de asimetría y exceso de curtosis corregidos de pandas. Los percentiles emplean interpolación lineal.

Los campos `loss_p95_bp` y `loss_p99_bp` son los cuantiles empíricos incondicionales de la pérdida en cada tramo, equivalentes a cambiar el signo de los percentiles 5 y 1 del retorno. Sirven para describir la cola observada. La precisión predictiva se calcula con los pronósticos emitidos antes de cada pérdida. La varianza realizada se expresa en pb². `sqrt_rv_mean_bp` promedia la raíz de la varianza de cada barra.

## Tabla 4. Parámetros y configuraciones

[T04_parameters.csv](../tables/T04_parameters.csv) presenta una fila por término. Las columnas `phase`, `model`, `level` y `parameter` localizan cada valor. Un nivel vacío identifica términos compartidos por ambos cuantiles. Los textos, como la interpolación de E1, aparecen en `text_value`. La columna `kind` distingue parámetros, decisiones de configuración, normalización, condiciones iniciales, probabilidades de cola, diagnósticos y pesos.

En V1 a V6, `n_fit` es el número de barras disponibles para el ajuste expansivo. En las estimaciones directas y en los umbrales SAV, las primeras 42 inicializan el filtro o los rezagos. La fila de cada término en `replay` contiene su versión final y reproduce [los parámetros congelados](../frozen/parameters.json). Para E15, `blend` identifica el ajuste con los 2.154 pronósticos históricos de validación y los diez pesos del procedimiento principal, cinco por nivel. Los prefijos y las ablaciones se conservan en [T10_weights.csv](../tables/T10_weights.csv).

En los modelos de escala, `train_rms_bp` permite pasar de retornos normalizados a pb. En E6, las duraciones de los estados se expresan en barras. En E10 el umbral es adimensional porque opera sobre pérdidas divididas por la desviación condicional de E0. Los términos `sav.` corresponden al cuantil intermedio de E11 y E12.

## Tabla 14. Convergencia y límites de la búsqueda

[T14_convergence.csv](../tables/T14_convergence.csv) contiene 129 filas. Cada uno de los seis cortes de validación, el ajuste anterior a la apertura de la prueba (`freeze`) y su reproducción (`replay`) incluyen 15 procedimientos individuales y E14C. La fila de E15 reúne los dos programas lineales del ajuste principal. El ajuste congelado y su réplica usan las mismas observaciones. No constituyen dos experimentos independientes.

- `converged` indica que existe una solución admisible. En E1 se verifica la disponibilidad del procedimiento empírico y se registran cero intentos de optimización.
- `attempts`, `successful_attempts`, `failed_attempts` e `iterations` agregan el trabajo de los arranques de la especificación principal. E11 y E12 incluyen el umbral SAV compartido y su cómputo lógico se repite en ambas filas.
- `wall_s` incluye filtrado y, cuando corresponde, las sensibilidades de cola. En E15 suma los tiempos de los dos programas principales. La compilación inicial, la reutilización de filtros y el paralelismo afectan a los tiempos de una ejecución a otra.
- `mean_nll` se informa para los modelos de verosimilitud de escala. E13 incluye una densidad adicional de medición. `max_gap_bp` registra la mayor brecha primal-dual entre los dos niveles de E14, E14C o E15.
- `boundary_details` identifica las coordenadas de búsqueda indicadas en el [manual de escala](vol.md), numeradas desde cero. En E8 y E9 recoge los términos a distancia de hasta $10^{-7}$ de sus límites. En E10 a E12 se refiere al ajuste de cola. En E15 se señala cualquier peso menor o igual que $10^{-7}$. Un peso nulo es admisible en la combinación convexa.

En el ajuste final de esta ejecución, E0 y E3 alcanzaron el límite superior del nivel logarítmico de largo plazo. E5 se situó en el límite superior de $b_1$ y en el inferior de la potencia $\delta=0.5$. E6 alcanzó el límite superior de $b_1$ en el primer estado. En E11, los coeficientes de actualización quedaron en sus límites inferiores. Estas soluciones convergieron dentro del dominio fijado. Las estimaciones en la frontera requieren cautela al interpretar parámetros y su sensibilidad a las restricciones.

## Diagnóstico complementario de umbrales

[POT_diagnostics.csv](../tables/POT_diagnostics.csv) contiene 63 combinaciones de tres modelos, tres umbrales y siete cortes. `primary` marca el 90 %. Los otros niveles, 87,5 % y 92,5 %, se mantienen como sensibilidades. Cada fila contrasta los conteos de los archivos de ajuste con una reconstrucción de los umbrales a partir de las ecuaciones, parámetros e inicializaciones registrados.

| Campo | Definición |
|---|---|
| n_train, excess_train | Barras de ajuste efectivo y excesos estrictamente positivos sobre el umbral. E11 y E12 descuentan 42 barras de inicialización. |
| n_post, excess_post | Todas las barras posteriores al ajuste hasta el final del tramo y sus excesos. Incluyen el margen que actualiza los estados. |
| n_margin, excess_margin | Barras que actualizan estados sin aportar puntuación al tramo y sus excesos. Un margen de validación puede pertenecer a otro bloque puntuado. |
| n_scored, excess_scored, rate_scored | Conteo de barras evaluadas, número de excesos del umbral intermedio y frecuencia observada. Para acumular V1 a V6 se suman los conteos puntuados y se calcula su cociente. |
| xi_train, xi_scored_mean, xi_scored_min, xi_scored_max | Forma de cola constante en E10 y E12. En E11 se resume el estado dinámico disponible antes de cada pérdida. |
| min_support_train, min_support_scored | Mínimo factor de soporte entre los excesos positivos de cada segmento. En E11 es uno más el exceso relativo. |
| outside_support_post, outside_support_scored | Excesos que quedan fuera del soporte estimado, antes y después de aplicar la máscara de puntuación. |

En la prueba conjunta, al umbral de 90 %, E10 registró 394 excesos sobre 3.564 barras. E11 y E12 compartieron 383 por usar el mismo umbral SAV. En cada procedimiento se excluyeron del cómputo puntuado 12 excesos de los márgenes. Estas cantidades describen el umbral intermedio. Las excepciones frente al VaR final al 95 % y 99 % se evalúan por separado en [T07_coverage.csv](../tables/T07_coverage.csv).

En E11, para ese mismo umbral, $\omega=10^{-9}$ y $\alpha=10^{-6}$ quedaron en los pisos definidos antes del ajuste. La forma media en entrenamiento fue 0,532474. Su reacción a nuevos excesos fue muy pequeña y el umbral SAV continuó variando. La interpretación empírica debe distinguir estas dos fuentes de variación del VaR.
