# E17 · Protocolo del 25 de diciembre de 2026

La pregunta principal es si adaptar los pesos al nivel de volatilidad reduce la pérdida cuantílica frente al promedio E16-EQ de los tres mismos componentes. También se contrasta E17 con cada rival E0–E16. Se conserva el [estudio anterior](https://github.com/jassan-bit/modelos_econometricos/tree/ceac6130373d900372f8671511be042b645b9d7b), sus estimadores, costos en puntos básicos (pb), cortes bimestrales de validación, semilla 42 y zona horaria UTC. E17 es una especificación propia de combinación de cuantiles. Como antecedente de combinación de VaR, véase [Taylor, 2020](https://doi.org/10.1016/j.ijforecast.2019.05.014).

## Información disponible y pesos

Se pronostica la pérdida logarítmica de una posición larga de BTCUSDT al contado a cuatro horas sin solapamiento. Sea $t$ la apertura de la barra objetivo. El indicador de volatilidad es

$$
s_t=\sqrt{\frac{1}{6}\sum_{k=1}^6 RV_{t-k}},\qquad
RV_u=\sum_{i=1}^{48} r_{u,i}^2 .
$$

Los retornos de cinco minutos están en pb. Las seis barras ya cerradas abarcan las 24 horas previas. Solo se usan datos anteriores a la respuesta. Los umbrales se heredan de [la congelación original](../frozen/blend.json), mediana y percentil 90 del ajuste de V1 en 2023. El régimen bajo corresponde a $s_t<a$, el intermedio a $a\le s_t<b$ y el alto a $s_t\ge b$. Se verifica el indicador contra los valores archivados y, en la réplica completa, contra los retornos de cinco minutos.

Sea $x_{c,t}$ el vector de los cuantiles ordenados E14 (HAR-QREG), E13 (Realized GARCH) y E9 (CAViaR-AS), en ese orden. Para cada régimen $g$ y nivel $c$ se estima el vector $u_{g,c}$ que minimiza la pérdida pinball en validación bajo pesos no negativos con suma uno. Se emplea el mismo programa lineal de E16, se contrasta la solución primal con la dual y se respeta el orden de columnas. Si el régimen aún no tiene observaciones, se usa el promedio uniforme.

Para moderar la inestabilidad de los cuantiles extremos en muestras pequeñas se contraen los pesos hacia $e=(1/3,1/3,1/3)$ usando el número nominal de excedencias en la muestra de ajuste de cada régimen.

$$
m_{g,c}=n_g(1-c),\qquad
w_{g,c}=\frac{m_{g,c}}{m_{g,c}+k_c}u_{g,c}
       +\frac{k_c}{m_{g,c}+k_c}e,\qquad
q^*_{17,c,t}=w_{g(t),c}^{\mathsf T}x_{c,t}.
$$

La constante $k_c$ se elige por nivel entre 1, 2, 5, 10 y 20, en unidades de excedencias esperadas. Es una regularización determinista, sin interpretación como cantidad de excesos observados. Para cada bloque V2–V6 se ajusta sobre todos los bloques anteriores de la validación de 2024 y se predice el siguiente. V1 inicializa el procedimiento. Se elige el valor que minimiza la pérdida media de los pronósticos concatenados, sin redondear y antes de ordenar niveles. Un empate exacto favorece al mayor $k_c$. Al terminar, se reestiman los seis vectores con los 2.154 orígenes de 2024 y se fijan. Los pesos cambian al cambiar el régimen, sin optimización en la prueba. Si los dos cuantiles se cruzan, se ordenan y se conserva el par original. Se registran dos controles auxiliares sin reselección, la versión sin contracción y una combinación de régimen único con la misma fórmula y el mismo $k_c$.

## Calendarios separados

| Identificador | Orígenes | Función |
|---|---:|---|
| historical | 3.564 | Fechas originales de 2025 y enero–agosto de 2026. Análisis retrospectivo de los tres componentes elegidos tras ver la clasificación. |
| extension | 546 | 1 de septiembre a 30 de noviembre de 2026. Los resultados de E16 en este tramo ya se conocían al proponer E17. También es retrospectivo. |
| december | 144 | 1 al 24 de diciembre de 2026 inclusive. Periodo histórico adicional sin resultados previos de este estudio. Se verificó la disponibilidad de los 48 archivos de sumas de comprobación antes de fijar E17. Se abrirán los ZIP de precios después de fijarlo. |

Las fechas omitidas del calendario previo solo actualizan estados cuando existen datos válidos. En diciembre se exige cobertura íntegra, continuidad con el cierre anterior, concordancia de archivos diarios spot de cinco minutos y cuatro horas, comprobación SHA-256 y etiquetas a cuatro horas. La última respuesta vence el 25 de diciembre a las 00 UTC. Las tres muestras se puntúan por separado. Diciembre ya era pasado en la fecha de este protocolo y no constituye seguimiento prospectivo. Solo se esperan 7,2 y 1,44 excedencias al 95 % y 99 %.

## Criterio estadístico

Se usa la [inferencia del proyecto](../docs/infer.md) por nivel. Se incluyen **19 procedimientos** en una única clasificación, sin redondear las pérdidas. Para cada rival se mide $d_t=S_{rival,t}-S_{17,t}$. Una diferencia positiva favorece a E17. El contraste de Diebold–Mariano unilateral con HAC Bartlett a 41 rezagos físicos examina $H_0:E[d_t]\le 0$. Se aplica Holm al 5 % dentro de cada muestra en dos conjuntos declarados.

- Comparación específica frente a E16-EQ, dos contrastes. Se requiere mejora con rechazo ajustado en ambos niveles para afirmar una ventaja sobre el promedio en ambos.
- Comparación completa con los 18 rivales, 36 contrastes conjuntos. Solo se declarará superioridad general si los 36 son positivos y significativos después de Holm. Se informa aparte el contraste inverso como diagnóstico de deterioro.

Se calculan intervalos puntuales del 95 % por bootstrap circular emparejado con 4.999 réplicas, bloques de 42 barras y sensibilidad a 18 y 84. Se acompaña la clasificación con QSS frente a E0, excedencias, tasas, error de cobertura, Kupiec, independencia y cobertura condicional de Christoffersen, DQ y conjunto de confianza de modelos. Se reportan el desglose anual original, los regímenes y las ablaciones como diagnósticos descriptivos. La multiplicidad no corrige la selección histórica. Los contrastes en diciembre son especialmente frágiles por la breve duración y la escasez de eventos.
