# Inferencia sobre el VaR de Bitcoin

El módulo [infer.py](../infer.py) consume el panel de prueba después de fijar los modelos y los pesos. El calendario, los dos niveles y las familias de contrastes se definieron en el [plan](plan.md). Todas las diferencias de puntuación se expresan en puntos básicos (pb). Una reducción de 0,10 pb en el promedio de la pérdida cuantílica mide precisión predictiva. No representa una ganancia de una estrategia de inversión.

## Panel y escala

Cada fila está indexada por la apertura UTC de la barra pronosticada. Se comprueba que el índice pertenezca a la rejilla de cuatro horas y sea estrictamente creciente. La pérdida realizada $L_t$ cubre las cuatro horas que empiezan en $t$. Las columnas de pronóstico son E0–E15, con niveles $c=0{,}95$ y $0{,}99$ en ese orden. Se exige que los cuantiles ya estén ordenados. Una trayectoria parcialmente ausente detiene el proceso para que la inclusión se resuelva en el calendario común auditado. Un modelo totalmente ausente conserva su posición, sin prueba válida.

La puntuación y el indicador de excedencia son

$$
S_{i,t}=(L_t-v_{i,t})\big(c-\mathbf1\{L_t<v_{i,t}\}\big),
\qquad H_{i,t}=\mathbf1\{L_t>v_{i,t}\}.
$$

Una igualdad exacta tiene puntuación cero y no es excedencia. Todos los cálculos se hacen por nivel. Los contrastes de superioridad usan las puntuaciones de todos los orígenes disponibles. Los recuentos de excedencias se reservan para estudiar calibración.

## T07 · Cobertura y dinámica

Se denota por $p=1-c$ la probabilidad nominal de excedencia y por $K$ la suma de los indicadores en $N$ barras. La tabla registra $K$, $Np$, $K/N$, la media del VaR, el intervalo exacto de Clopper–Pearson al 95 % y el contraste binomial bilateral. La interpretación binomial exacta presupone indicadores independientes con probabilidad constante bajo la hipótesis nula.

Sea $\ell(k,n;r)=k\log r+(n-k)\log(1-r)$, con $0\log 0=0$, y $\ell^*(k,n)=\ell(k,n;k/n)$. La prueba de [Kupiec (1995)](https://doi.org/10.3905/jod.1995.407942) usa

$$
LR_{uc}=2[\ell^*(K,N)-\ell(K,N;p)].
$$

Para [Christoffersen (1998)](https://doi.org/10.2307/2527341), $n_{ab}$ cuenta transiciones de $a$ a $b$ separadas exactamente por cuatro horas. Sean $n_a=n_{a0}+n_{a1}$ y $k'=n_{01}+n_{11}$. Se usa la convención aditiva habitual con cobertura calculada sobre las $N$ observaciones e independencia condicionada a los inicios de tramos consecutivos.

$$
LR_{ind}=2\left[\ell^*(n_{01},n_0)+\ell^*(n_{11},n_1)
 -\ell^*(k',n_0+n_1)\right],\qquad LR_{cc}=LR_{uc}+LR_{ind}.
$$

Los estadísticos se comparan con distribuciones $\chi^2$ de 1, 1 y 2 grados de libertad, respectivamente. Se omiten independencia y cobertura condicional si faltan estados de origen o destino. La columna `rare_pairs` advierte cuando $(n_0+n_1)p^2<5$. Al 99 %, con las 3.564 barras y 3.562 transiciones admisibles se esperan 35,64 excedencias y solo 0,3562 pares consecutivos bajo independencia. La aproximación asintótica puede ser deficiente, en particular con celdas en cero.

La prueba DQ fuera de muestra de [Engle y Manganelli (2004)](https://doi.org/10.1198/073500104000000370) usa $z_t=H_t-p$ y filas $X_t=(1,z_{t-1},z_{t-2},z_{t-3},z_{t-4},v_t)$ donde los cuatro rezagos deben ser consecutivos. El programa calcula por mínimos cuadrados

$$
DQ=\frac{\|X\widehat\beta\|^2}{p(1-p)},\qquad
\widehat\beta=\arg\min_b\|z-Xb\|^2.
$$

Con rango completo se usa $\chi^2_6$. Si el rango es menor o no hay más de seis filas válidas, el valor p queda vacío. Centrar el VaR y normalizar las columnas durante el cálculo conserva el espacio de proyección. Estos diagnósticos se presentan sin ajuste conjunto y deben leerse junto con los recuentos. La falta de rechazo no confirma por sí sola la calibración.

## T08 y T12 · Comparaciones emparejadas

En T08 se contrasta $d_t=S_{i,t}-S_{j,t}$ para los 120 pares de cada nivel. Un valor positivo favorece al segundo modelo. En T12 el segundo modelo es siempre E15, por lo que $\bar d>0$ favorece al retador. Su mejora porcentual frente al rival $j$ es $100\bar d/\bar S_j$ si $\bar S_j>0$.

Para [Diebold y Mariano (1995)](https://doi.org/10.1080/07350015.1995.10524599) se calcula la covarianza de largo plazo con el estimador de [Newey y West](https://doi.org/10.3386/t0055) y núcleo de Bartlett. Los desfases son físicos. Si faltan barras, los productos cruzados solo incluyen parejas observadas al desfase indicado.

$$
\widehat\gamma_k=\frac1N\sum_{t,\,t-k\ \mathrm{observados}}
(d_t-\bar d)(d_{t-k}-\bar d),\qquad
\widehat V=\widehat\gamma_0+2\sum_{k=1}^{41}(1-k/42)\widehat\gamma_k,
\qquad DM=\frac{\sqrt N\bar d}{\sqrt{\widehat V}}.
$$

La implementación suma productos de ventanas móviles de 42 barras con ceros en las **contribuciones centradas** ausentes y en los extremos. Esta operación reproduce los pesos anteriores sin imputar precios o pérdidas. Las pruebas usan la referencia normal asintótica. Un empate idéntico da $DM=0$ y $p=1$ en ambas direcciones. Para $N\le42$, trayectorias ausentes o $\widehat V\le10^{-14}\overline{d^2}$ sin empate, la prueba queda indeterminada.

La corrección de [Holm (1979)](https://www.jstor.org/stable/4615733) se aplica con familias fijas. Una prueba inválida conserva su lugar en el tamaño de la familia y queda sin valor ajustado.

| Archivo | Hipótesis alternativa | Familia |
|---|---|---|
| T08 | $E[d]\ne 0$ | 120 pares por nivel por separado |
| T12 principal | $E[d]>0$ | 20 pruebas conjuntas, E0, E1, E2, E3, E4, E6, E7, E8, E9 y E10 en ambos niveles |
| T12 adicional | $E[d]>0$ | 10 pruebas conjuntas, E5, E11, E12, E13 y E14 en ambos niveles |
| T12 inversa | $E[d]<0$ | Diagnóstico de deterioro en dos familias separadas de 20 y 10 |
| GK | Restricciones conjuntas sobre pendientes | 28 pruebas exploratorias, separadas de la evaluación incremental de T09 |

El resultado `favorable` exige ganancia estrictamente positiva y $p_{Holm}\le0{,}05$ en la dirección principal. La etiqueta `adverse` exige pérdida con rechazo en dirección inversa. El ajuste inverso es independiente del ajuste principal y no ofrece una garantía simultánea entre las dos direcciones. Los demás casos se etiquetan `inconclusive` y se consulta `status` para distinguir un fallo. Una afirmación de superioridad frente a los diez rivales en ambos niveles requiere los veinte resultados favorables y todas sus series disponibles. La evaluación de cobertura se comunica aparte.

### Intervalos temporales

El remuestreo circular de [Politis y Romano](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data) extrae bloques de 42 barras, equivalentes a siete días. Se repite con 18 y 84 barras para comprobar sensibilidad. Los comienzos son uniformes con reemplazo sobre la rejilla completa y el último bloque se trunca a la longitud de calendario original. Cada réplica comparte posiciones entre modelos y niveles. La máscara de observación se remuestrea con las pérdidas y cada promedio divide por el número efectivo de barras presentes. No se conectan artificialmente observaciones a ambos lados de un hueco interior.

Se reinicia `numpy.random.default_rng(42)` para cada longitud y nivel. Con 4.999 réplicas se toman percentiles 2,5 y 97,5 de la ganancia media y de la mejora porcentual recalculada en cada réplica. Los intervalos son puntuales. Los sufijos `_18` y `_84` identifican sensibilidades. La longitud principal se fijó por el ciclo semanal UTC del protocolo. No se eligió buscando el intervalo más conveniente.

### Conjunto de confianza de modelos

Se aplica el procedimiento de [Hansen, Lunde y Nason (2011)](https://doi.org/10.3982/ECTA5771) por nivel con las réplicas de 42 barras. Para cada pareja se calcula $t_{ij}=\bar d_{ij}/\hat s_{ij}$, con $\hat s_{ij}^2=B^{-1}\sum_b(\bar d^*_{ij,b}-\bar d_{ij})^2$. Sobre el conjunto activo $M$ se evalúa

$$
T_{R,M}=\max_{i,j\in M}|t_{ij}|,\qquad
e_{R,M}=\arg\max_{i\in M}\max_{j\in M}t_{ij}.
$$

En cada réplica la estadística utiliza diferencias recentradas bajo igualdad de precisión y los mismos denominadores. El valor p de etapa es $(1+\#\{T_R^*\ge T_R\})/(B+1)$. Se elimina $e_{R,M}$ y se sigue hasta un único grupo para registrar el máximo acumulado de los valores p de etapa. El último recibe 1. La pertenencia a los conjuntos del 95 % y 90 % exige valores acumulados mayores que 0,05 y 0,10. Trayectorias idénticas se tratan como un solo grupo. Si otra pareja no admite estandarización, el conjunto queda sin estimar y se marca en `status`. La pertenencia al conjunto indica que el procedimiento no descartó al modelo.

## GK · Abarcamiento condicional exploratorio

Se examina si el cuantil de E0 abarca al pronóstico de cada E1–E14 en la clase de combinaciones lineales. El contraste de [Giacomini y Komunjer (2005)](https://doi.org/10.1198/073500105000000018) se implementa siguiendo la formulación GMM de [Chronopoulos, Raftapostolos y Kapetanios (2024), sección 3.3.3](https://doi.org/10.1093/jjfinec/nbad014). El intercepto es libre y se contrastan conjuntamente $H_0:(b_0,b_j)=(1,0)$. Un rechazo también puede deberse a una pendiente mal calibrada de E0. Para aislar la contribución del segundo pronóstico se utiliza, por separado, la comparación entre regresiones de T09 ajustadas en validación.

Sean $X_t=(1,v_{0,t},v_{j,t})$, $Z_t=(1,v_{0,t},v_{j,t},L_{t-1})$ y $u_t=L_t-X_t\theta$. Se exige que la pérdida rezagada corresponda a las cuatro horas inmediatamente anteriores al origen. Se descartan en este diagnóstico el primer origen y los que siguen a un hueco. Se estandarizan las tres columnas no constantes de los instrumentos y se divide la variable dependiente por su desviación típica. Las pendientes, el intercepto y su covarianza se devuelven a las unidades originales antes del contraste.

La aproximación exponencial del momento cuantílico usa

$$
g_t(\theta)= Z_t^\top\left[c-1+\exp\{\min(u_t/\eta,0)\}\right].
$$

El ancho $\eta=n^{-1/3}$ sobre pérdidas estandarizadas es una adaptación numérica propia fijada con simulaciones antes de evaluar. Un ancho de 0,005 desviaciones típicas produjo derivadas inestables en la simulación inicial con 4.380 observaciones. Para facilitar la optimización se reemplaza $\min(x,0)$ por $-10^{-6}\log(1+\exp(-10^6 x))$, con error absoluto acotado por $10^{-6}\log 2$. La primera etapa minimiza $\bar g^\top\bar g$ y la segunda $\bar g^\top W\bar g$, con $W$ igual a la inversa HAC de la primera. Se usa BFGS con gradiente analítico y tres arranques por combinación, dos individuales y uno equiponderado. En la primera etapa se inicializa con ancho $3\eta$. La segunda añade como arranque la primera solución. Solo se admiten soluciones convergentes al ancho definitivo. Se conserva la de menor objetivo en cada etapa.

Con $D=\partial\bar g/\partial\theta$ y $A=(D^\top WD)^{-1}D^\top W$, se usa la covarianza $A\widehat S_2 A^\top/n$ con HAC de segunda etapa. El estadístico de Wald de las dos pendientes se compara con $\chi^2_2$. Se registra también el diagnóstico de sobreidentificación $J=n\bar g^\top W\bar g$ frente a $\chi^2_1$. Una incompatibilidad de los momentos debilita la interpretación del Wald. Colinealidad, ajuste fallido, derivadas débiles o covarianzas singulares dejan el valor p vacío. Las tolerancias se encuentran en `_cqfe`.

El GMM se calcula con el panel de evaluación solo para diagnosticar abarcamiento. No genera pesos de pronóstico. La validez formal requiere identificación, momentos correctamente especificados, densidad regular en el cuantil, dependencia temporal suficientemente débil y condiciones adecuadas sobre la estimación de los pronósticos. El desarrollo con ventanas expansivas, el ancho adaptado y la escasez de cola motivan la etiqueta exploratoria.

## Alcance y comprobaciones

La inferencia DM, los intervalos y el MCS condicionan en los procedimientos ya ajustados. El remuestreo no repite la selección de modelos ni la estimación de pesos. La reutilización de componentes puede producir diferencias casi degeneradas. Las aproximaciones requieren una variación de largo plazo identificable, dependencia débil y estabilidad suficiente. Un cambio de régimen o memoria más larga que los bloques puede afectar las conclusiones. Los intervalos de sensibilidad y el desglose temporal ayudan a evaluar esta limitación.

Desde la raíz se ejecuta `python infer.py` para comprobar exclusivamente datos sintéticos. La prueba verifica HAC contra la suma directa por desfases, el remuestreo contra índices explícitos, DQ con huecos, Holm, empates, ausencias, las dimensiones de las cinco tablas, la monotonicidad del MCS, pronósticos duplicados y colinealidad en GK. Las tablas de prueba se escriben en una carpeta temporal y se eliminan al terminar. Estos controles verifican el cálculo, sin estimar el tamaño o la potencia de los contrastes.
