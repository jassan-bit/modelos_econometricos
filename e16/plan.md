# E16 · Protocolo de la extensión del 25 de diciembre de 2026

La referencia es el [cierre del estudio E0–E15](https://github.com/jassan-bit/modelos_econometricos/tree/ecb89ebd5e1fc1bb494841871fdddad36099d98d). Se mantiene su convención de pérdidas logarítmicas de BTCUSDT al contado de Binance, en puntos básicos (pb), en seis ventanas no solapadas de cuatro horas por día UTC. El VaR al nivel c es el cuantil c de las pérdidas en las cuatro horas posteriores a la emisión.

## Un candidato y dos niveles

Los tres componentes solicitados corresponden a los tres primeros clasificados individuales del estudio histórico en ambos niveles. HAR-QREG (E14) usa varias frecuencias de la varianza realizada, Realized GARCH (E13) incorpora una ecuación de medición y CAViaR-AS (E9) permite respuestas diferentes ante subidas y caídas. Su complementariedad es una hipótesis.

Para cada $c$ en $\{0.95,0.99\}$ la predicción sin ordenar es

$$
q^*_{16,c,t} = w_{14,c} q_{14,c,t} + w_{13,c} q_{13,c,t} + w_{9,c} q_{9,c,t}.
$$

Se elige $w_c$ minimizando la media de $\rho_c(L_t-q^*_{16,c,t})$ sobre las 2.154 observaciones de validación de 2024, con $\rho_c(u)=u(c-\mathbf{1}_{u<0})$. Los pesos son no negativos y suman uno. Se conserva el programa lineal de E15 sin intercepto ni penalización, con el orden de columnas E14, E13, E9 y el desempate del solver HiGHS de símplex dual. Se aceptan pesos cero. Se combinan los cuantiles ya ordenados de cada componente. Si los niveles resultantes se cruzan se ordenan y se guardan ambos valores originales. Los cinco primeros prefijos bimestrales, el promedio simple y las tres exclusiones con pesos reestimados en validación sirven únicamente como controles.

## Calendarios separados

1. **Comparación histórica solicitada.** Del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Son los mismos 3.564 orígenes del estudio anterior. Elegir la terna tras observar ese resultado introduce selección retrospectiva. Esta muestra solo puede proporcionar evidencia exploratoria sobre E16. Holm corrige las comparaciones especificadas, sin corregir esa selección.
2. **Comprobación temporal suplementaria.** Del 1 de septiembre al 30 de noviembre de 2026 inclusive, 546 orígenes. Estos tres meses completos estaban archivados y habían pasado controles de datos. Sus pérdidas predictivas no se usaron para seleccionar los tres componentes. La semana del 25 al 31 de agosto actualiza estados y queda fuera de puntuación. Se conservan los parámetros del estudio anterior, incluida la regla de E15, y los pesos congelados de E16. Se exige reproducir los pronósticos históricos de E0–E15 antes de aceptar el tramo adicional. No se unen las muestras para estimar efectos ni decidir significancia. Esta reserva histórica no equivale a una prueba prospectiva.

Los parámetros de E0–E14 se estiman únicamente con las 3.960 barras de ajuste del estudio inicial. El avance a los demás orígenes solo actualiza estados. Una discrepancia de parámetros, de calendario común, de integridad financiera o de cobertura de pronósticos detiene el análisis. La incertidumbre por reestimación y selección queda fuera de la inferencia condicional.

## Decisión

Se ordenan los 17 modelos por pérdida pinball media sin redondear. Para cada rival y nivel se evalúa la diferencia emparejada $d_t=S_{j,t}-S_{16,t}$. Un promedio positivo favorece a E16. Se informa la reducción porcentual respecto de la pérdida del rival, el error de cobertura, Kupiec, independencia y cobertura condicional de Christoffersen, DQ, QSS frente a E0 y el conjunto de confianza de modelos. Se conservan los diagnósticos del [protocolo de inferencia](../docs/infer.md) y la semilla 42.

Se contrasta $H_0:E[d_t]\leq 0$ frente a mejora mediante Diebold–Mariano unilateral con HAC Bartlett a 41 rezagos de tiempo físico. Se aplica Holm al 5 % en **una familia de 32** por muestra, dieciséis rivales por dos niveles. Se informa el contraste inverso como diagnóstico separado. La superioridad global requiere las 32 ganancias positivas y 32 rechazos ajustados favorables en la muestra correspondiente. Ni el primer lugar ni la ausencia de rechazo en cobertura bastan para demostrarla. Se publican intervalos puntuales del 95 % por bootstrap circular emparejado de 4.999 réplicas con bloques de 42 barras y sensibilidad a 18 y 84. La reserva suplementaria solo tiene 5,46 excedencias esperadas al 99 %, por lo que hay que interpretar con cautela tanto los contrastes como su potencia.
