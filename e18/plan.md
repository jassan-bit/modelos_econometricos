# E18 · Un procedimiento para cada nivel de VaR

**Especificación retrospectiva del 25 de diciembre de 2026.** La regla fue propuesta después de conocer los resultados de [E17 y E16-EQ](https://github.com/jassan-bit/modelos_econometricos/tree/826927076261295a87fd4aa70c6ce164224d6990/e17). Se conserva el calendario de esos experimentos y se documenta la selección. Este documento no constituye un prerregistro de la prueba.

## Definición

Sea $x_{t,c}$ el vector de pronósticos finales de HAR-QREG, Realized GARCH y CAViaR-AS en ese orden. Para la pérdida logarítmica a cuatro horas de BTCUSDT spot en Binance, expresada en puntos básicos (pb), se usa el par

$$
(q^{18}_{t,0.95}, q^{18}_{t,0.99}) =
(q^{17}_{t,0.95},q^{16\text{-EQ}}_{t,0.99}).
$$

El primer componente usa los [pesos de E17](../e17/weights.csv) del régimen conocido en el origen. Se clasifica la raíz de la media de seis varianzas realizadas de cuatro horas previas, cada una con 48 retornos de cinco minutos. Los umbrales originales del ajuste inicial son 73,14309 y 121,90827 pb. Al 99 % se usa la media de los tres cuantiles con pesos de un tercio. La [validación de E17](../e17/plan.md) empleó los seis bloques de 2024. E18 no estima parámetros nuevos. El código toma los cuantiles finales ya ordenados de cada procedimiento, registra su procedencia y comprueba la reconstrucción desde los tres modelos base. Comprueba la desigualdad $q_{t,0.95}^{18}\le q_{t,0.99}^{18}$ y se detiene ante un cruce para evitar cambiar la regla o eliminar observaciones de forma silenciosa.

| Muestra | Fechas de los orígenes en UTC, extremos incluidos | Orígenes |
|---|---|---:|
| historical | 1 ene.–24 dic. 2025 y 1 ene.–24 ago. 2026 | 3.564 |
| extension | 1 sep.–30 nov. 2026 | 546 |
| december | 1–24 dic. 2026 | 144 |

Se evalúan por separado las tres muestras sobre las mismas barras no solapadas de cuatro horas para todos los modelos. Se mantiene el hueco del calendario original. La última respuesta vence el 25 de diciembre de 2026 a las 00 UTC. Todas las muestras se habían consultado con anterioridad. Los pronósticos fuente se calcularon de forma causal, pero la elección del procedimiento por nivel se hizo después de observar sus resultados. Se necesitarán observaciones nuevas con E18 ya fijado para una prueba confirmatoria.

## Evaluación principal por nivel

Se conserva la [inferencia del estudio](../docs/infer.md) y la pérdida cuantílica $S_{t,c}(q)=(L_t-q)(c-\mathbf{1}\{L_t<q\})$. Una excedencia ocurre si $L_t>q$. Se ordena por pérdida media sin redondear. El puesto es uno más el número de modelos con pérdida estrictamente menor. E18 comparte exactamente el puesto de su fuente. Para la tasa de aciertos comparativos se reportan por separado victorias, empates y derrotas frente a los 19 rivales del panel E0–E17, incluida la variante E16-EQ.

El diferencial $d_t=S_{t,c}(q^j)-S_{t,c}(q^{18})$ es positivo en favor de E18. La mejora porcentual es $100\bar d/\bar S_j$. De las 38 comparaciones por muestra, dos son identidades estructurales con diferencia siempre cero. Se identifican con `identical`, sin estadístico ni valor p, y se excluyen del ajuste de Holm. Para las 36 comparaciones restantes se usa Diebold–Mariano unilateral con HAC Bartlett a 41 rezagos de calendario, alternativa $E[d_t]>0$, y Holm al 5 % con ambos niveles juntos. La dirección inversa se ajusta en una familia diagnóstica separada. Los intervalos puntuales del 95 % usan 4.999 réplicas circulares emparejadas con bloques de 42 barras y sensibilidad a 18 y 84, semilla 42. Se computan el conjunto de confianza de modelos (MCS) agrupando duplicados, la cobertura de Kupiec, la independencia y cobertura condicional de Christoffersen y la prueba DQ. Los diagnósticos de calibración se presentan sin corrección de multiplicidad.

La superioridad estricta sobre los 19 rivales en cada nivel es imposible por construcción. Para afirmar que supera a un rival distinto en ambos niveles se exigen dos diferencias positivas con rechazo ajustado favorable en la misma muestra. Se desglosa la estabilidad por año y por régimen como análisis descriptivo.

## Evaluación secundaria de los dos pronósticos juntos

Como complemento exploratorio se usa la media aritmética de las dos pérdidas por origen, $J_t=(S_{t,0.95}+S_{t,0.99})/2$. La elección de pesos iguales es nuestra. Ambos términos se expresan en pb y pueden tener escalas distintas. No se promedian los VaR ni sus porcentajes de mejora. Esta medida permite comparar el par de pronósticos con usar un mismo procedimiento en ambos niveles. Una suma con pesos positivos conserva la minimización esperada de cada pérdida en su respectivo cuantil, por linealidad de la esperanza. Véase [Gneiting, Making and Evaluating Point Forecasts](https://arxiv.org/abs/0912.0902) para el principio de puntuación consistente.

Se aplican los mismos contrastes a las diferencias de $J_t$ con una familia separada de Holm de 19 pruebas por muestra. Se conserva el emparejamiento de los dos niveles en cada réplica. Para examinar sensibilidad, se intersectan en $a\in[0,1]$ las 19 desigualdades $a\bar d_{0.95}+(1-a)\bar d_{0.99}\ge0$. Esto da todos los pesos del 95 % para los cuales E18 alcanza el mínimo del criterio ponderado, incluidos empates. El diagnóstico no afecta a la regla de pronóstico.

Los valores p y los intervalos condicionan en procedimientos fijos. Holm limita la multiplicidad en cada familia indicada, sin corregir la selección histórica del modelo ni el examen de varios periodos. Una reducción de la pérdida cuantílica no cuantifica rentabilidad ni garantiza cobertura.
