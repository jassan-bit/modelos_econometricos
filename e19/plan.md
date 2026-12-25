# E19 · Diseño del 25 de diciembre de 2026

El objetivo es reducir la pérdida cuantílica de BTCUSDT spot de Binance a cuatro horas respecto a E18, E17 y E16-EQ al 95 % y 99 %. El calendario de prueba ya se utilizó al diseñar E18. E19 será una comparación retrospectiva. Su cierre en GitHub antes de puntuar el candidato evita ajustar sus coeficientes a la prueba. No recupera una muestra prospectiva.

## Modelo propuesto y validación

Se usa una variante propia de HAR sobre la logvolatilidad realizada, con periodicidad semanal y cuantiles de pérdidas estandarizadas. La motivación es el [HAR de Corsi](https://doi.org/10.1093/jjfinec/nbp001) y el estudio de [Hansen, Kim y Kimbrough](https://doi.org/10.1093/jjfinec/nbac034) sobre periodicidad en criptomonedas. La agrupación y la rejilla son decisiones de este ejercicio. En desarrollo se exploraron patrones horarios y especificaciones HAR de referencia. Los datos de 2025 y 2026 quedan excluidos del cálculo de la regla de selección y la estimación.

Cada barra comienza en $t$ y termina cuatro horas después. La pérdida $L_t$ es el negativo de su retorno logarítmico en puntos básicos. El instante de emisión es la apertura UTC. Las seis horas de origen son 00, 04, 08, 12, 16 y 20. Se cruzan con tres tipos de día (lunes a viernes, sábado y domingo) para formar 18 celdas. Sea $x_t=\log\sqrt{RV_t}$ para la suma de cuadrados de 48 retornos de cinco minutos. Se aplica también esta transformación a las sumas de los últimos 12 y 6 retornos de cada barra, con mínimo de $10^{-8}$ pb² antes de tomar logaritmos.

En cada ajuste se calcula el perfil $a_g=\bar x_g-\bar x$ por celda y por serie. Para una intensidad $h$, se modela $z_t=x_t-h a_{g(t)}$ mediante mínimos cuadrados con intercepto y medias de los 1, 6 y 42 valores anteriores de $z$. Se requiere continuidad de las 42 barras. La especificación HF añade, solo de la barra anterior, los dos logaritmos de escala de los últimos 60 y 30 minutos ajustados por sus propios perfiles, la proporción de semivarianza negativa menos 0,5, el retorno dividido por la raíz de RV y $\max(0,1-BPV/RV)$, acotado a uno. Se usa $BPV=(\pi/2)(48/47)\sum_{i=2}^{48}|r_i r_{i-1}|$. El único dato contemporáneo del predictor es la celda del calendario.

La escala prevista y el cuantil son

$$
s_t=\exp\{\bar x+\lambda(\widehat z_t-\bar x)+h a_{g(t)}\},\qquad
\widehat q_{c,t}=s_t Q_c(L/s).
$$

Se estima el cuantil de las pérdidas estandarizadas del ajuste con una t simétrica de ubicación cero (escala libre, grados de libertad entre 2,1 y 80), el cuantil empírico lineal o el promedio de ambos cuantiles. Se comparte la distribución entre las celdas para evitar estimar colas con pocas observaciones. La máxima verosimilitud t usa L-BFGS-B con dos inicios, grados 4 y 10, logescala inicial cero y cota de −4 a 4. Se conserva el óptimo convergente de menor pérdida logarítmica negativa. Sin convergencia o sin rango completo se interrumpe la réplica.

Se comparan 36 configuraciones por nivel, dos conjuntos de predictores (HAR y HF), $h$ en 0,75, 1 y 1,25, $\lambda$ en 0,8 y 1 y tres métodos de cola. Se elige por nivel la mínima pérdida pinball media sin redondear en los 2.154 pronósticos de los [seis bloques de 2024](../docs/plan.md), antes del ordenamiento. Los empates exactos se resuelven con el primer índice de la rejilla. La validación sirve para seleccionar y no para afirmar superioridad. Se reestima una vez con las 3.960 barras del calendario de ajuste hasta el 24 de diciembre de 2024 y se congelan los parámetros. Los márgenes solo alimentan los rezagos. Se ordenan los dos cuantiles ante cruces y se conservan los valores originales. Se calculan controles descriptivos sin estacionalidad, sin predictores HF y sin amortiguación, reestimados en el mismo periodo. Se conserva el elegido incluso si pierde.

## Contrastes

El periodo principal comprende 3.564 orígenes del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Se puntúan por separado septiembre–noviembre de 2026 (546) y el 1–24 de diciembre (144). Nunca se solapan las barras. La última etiqueta vence el 25 de diciembre a las 00 UTC.

Para cada rival y nivel, $d_t=S_{rival,t}-S_{19,t}$ con la [pérdida y la inferencia originales](../docs/infer.md). Se usa Diebold–Mariano unilateral HAC Bartlett de 41 rezagos físicos para contrastar $H_0:E[d_t]\le0$ contra mejora. Se aplica Holm al 5 % sobre las seis comparaciones de cada muestra. **La meta exige seis ganancias positivas y seis rechazos ajustados en el periodo principal.** E18 repite a E17 al 95 % y a E16-EQ al 99 %. Por eso se reportan también las cuatro trayectorias distintas con Holm, y una sensibilidad bilateral sobre seis. Ninguna sensibilidad sustituye el criterio principal.

Se informan los intervalos puntuales del 95 % de la mejora con 4.999 réplicas circulares emparejadas de 42 barras y sensibilidad a 18 y 84, semilla 42. Se incluyen clasificación completa, habilidad frente a E0, conjunto de confianza de modelos, excedencias y diagnósticos de Kupiec, independencia y cobertura condicional de Christoffersen, y DQ. La calibración se examina por separado. El análisis es condicional a los modelos ajustados y la selección histórica limita las inferencias.
