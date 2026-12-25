# Paper 5 · Modelos de escala y varianza realizada

[Implementación en Python](../vol.py) · [Filtros numéricos](../vol.cpp) · [Plan de evaluación](plan.md)

## Convención, unidades y ajuste

Una llamada a **fit_predict(model, r, rv, n)** usa exactamente las primeras $n$ barras para estimar los parámetros. Las demás barras sirven para actualizar el estado del filtro una vez observadas. La fila $t-n$ del pronóstico se construye antes de incorporar la barra $t$. El calendario de cortes está definido en el plan. El módulo opera sobre la secuencia de barras elegibles suministrada por el programa principal.

Se divide el retorno en puntos básicos por la raíz de su segundo momento de entrenamiento $s=\sqrt{n^{-1}\sum_{i=0}^{n-1}r_i^2}$. En las ecuaciones, $y_t=r_t/s$, $h_t$ es la varianza condicional de $y_t$, $f_t=\log h_t$ y $z_t=y_t/\sqrt{h_t}$. La media condicional es cero. E13 utiliza además $x_t=\log(RV_t/s^2)$ con $RV_t$ en puntos básicos al cuadrado. Se exige $RV_t>0$. Las estimaciones de los parámetros se guardan en estas unidades normalizadas junto con **train_rms_bp** para recuperar la escala original.

Sea $T_\nu$ la distribución t de Student ordinaria y $a_\nu=\sqrt{(\nu-2)/\nu}$. Cada innovación tiene la distribución de $a_\nu T_\nu$ y varianza unitaria. Para los modelos de un solo estado, el VaR de la pérdida $-r_t$ en puntos básicos es

$$
q_{c,t}=s\sqrt{h_t}\,a_\nu T_\nu^{-1}(c),\qquad c\in\{0.95,0.99\}.
$$

Se aprovecha la simetría de la t. La varianza inicial vale uno, salvo las excepciones E5 y E6. La escala predictiva de E0 se entrega para todos los índices como **extra['sigma']** en puntos básicos, de modo que E10 pueda construir $-r_t/(s\sqrt{h_t})$. Los residuos de entrenamiento utilizan parámetros estimados sobre ese mismo tramo y son residuos internos. Solo los cuantiles posteriores al ajuste constituyen predicciones fuera de muestra.

La función objetivo de cada candidato es la media de la logverosimilitud negativa en unidades normalizadas. Se incluye la primera observación condicionada en la inicialización. E6 mezcla densidades y E13 añade la densidad de medición. El valor de este objetivo sirve para escoger la inicialización de cada modelo y no para clasificar modelos con observaciones de distinta dimensión.

### Búsqueda predefinida

- **L-BFGS-B** de SciPy con tres arranques deterministas. Se inicia $\nu$ en 5, 9 y 3,5 respectivamente. Los vectores completos están en la función **_setup** y las versiones en parámetros naturales quedan registradas en **attempts**.
- Máximo 350 iteraciones y presupuesto de 12.000 evaluaciones de función por arranque, con diferencias finitas de paso $10^{-6}$, hasta 50 pasos de búsqueda lineal, tolerancias funcional $10^{-11}$ y de gradiente proyectado $2\times10^{-6}$. El cálculo de gradientes numéricos puede requerir evaluaciones adicionales.
- Se retiene el mínimo entre los intentos con éxito declarado por el optimizador y objetivo finito admisible. En empate exacto se prefiere el primer arranque. La penalización para trayectorias inválidas es $10^{12}$ y se descartan objetivos de $10^{11}$ o más. Sin intentos válidos se declara fallo. Las trayectorias deben generar cuantiles finitos, positivos y ordenados.
- Se registran el intento elegido, iteraciones, número de evaluaciones de cada intento, tiempo, parámetros y diagnósticos. **bounded_coordinates** lista los índices desde cero de coordenadas a distancia máxima $10^{-5}$ de los límites. Un óptimo en el borde requiere cautela, en particular al interpretar la persistencia, los estados o la forma de la cola. La convergencia numérica no acredita un máximo global.

Las coordenadas de la búsqueda son las de la tabla, precedidas en todos los casos por $\log(\nu-2)$ con $\nu\in[2.1,80]$. Para abreviar se usan $\ell\in[-5,4]$, $\rho\in[0.01,0.9999]$ y $b\in[0.0001,0.9999]$. Los límites y las inicializaciones son elecciones del presente estudio.

| ID | Coordenadas tras la de grados de libertad, en orden |
|---|---|
| E0 | $\ell,\rho,b$ |
| E2 | $\lambda\in[0.01,0.9999]$, $\eta\in[-2,2]$ |
| E3 | $\ell,\rho,b$, $k\in[-0.999,0.999]$ |
| E4 | $\ell$, $\alpha\in[0,1.5]$, $\beta\in[0.01,0.9999]$, $\gamma\in[-1.5,1.5]$ |
| E5 | $a\in[-11,1]$, $d\in[0.001,0.999]$, $b_1,b_2$ en el dominio de $b$, $\delta\in[0.5,2.5]$, $\gamma\in[-0.98,0.98]$ |
| E6 | $\ell,\rho_1,b_1$, $g\in[0.001,8]$, $\rho_2,b_2$, $p_{11},p_{22}\in[0.01,0.9999]$ |
| E7 | $\ell$, $\alpha\in[0.0001,1]$, $\beta\in[0.01,0.9999]$ |
| E13 | $\ell,\rho,b$, $m\in[-12,10]$, $\phi\in[0.1,2.5]$, $\tau_1\in[-2,2]$, $\tau_2\in[-1,2]$ |

## E0 · GARCH(1,1)-t

$$
h_{t+1}=\omega+\alpha y_t^2+\beta h_t,\qquad
\omega=(1-\rho)e^\ell,\quad \alpha=\rho b,\quad\beta=\rho(1-b).
$$

La transformación asegura positividad y $\alpha+\beta<1$. El filtro sigue a [Bollerslev (1986)](https://doi.org/10.1016/0304-4076%2886%2990063-1) con innovaciones t según [Bollerslev (1987)](https://doi.org/10.2307/1925546).

## E2 · AEWMA-t

$$
h_{t+1}=\lambda h_t+(1-\lambda)(y_t-\eta)^2.
$$

Se utiliza la ecuación 4 de [Alexander y Dakos (2023)](https://doi.org/10.1080/14697688.2022.2159505). El desplazamiento $\eta$ permite que dos movimientos de signo opuesto tengan efectos diferentes. Se estima junto con $\lambda$ y $\nu$ para barras de cuatro horas. **eta_bp** equivale a $s\eta$. El desplazamiento opera sobre la actualización de escala y la media del retorno sigue siendo cero. Esta recursión carece de reversión explícita a una varianza de largo plazo y no se asume una varianza incondicional finita.

## E3 · GJR-GARCH-t

$$
h_{t+1}=\omega+(\alpha+\gamma\,\mathbf{1}_{y_t<0})y_t^2+\beta h_t.
$$

Se conservan $\omega$ y $\beta$ de la transformación de E0. Se toman $\alpha=\rho b(1-k)$ y $\gamma=2\rho bk$. Ambas pendientes son positivas y $\alpha+\gamma/2+\beta=\rho$. El signo de $\gamma$ se estima libremente dentro de estas restricciones. Esta versión conserva la respuesta asimétrica de [Glosten, Jagannathan y Runkle (1993)](https://doi.org/10.1111/j.1540-6261.1993.tb05128.x) con una media cero y sin regresores adicionales.

## E4 · EGARCH-t

$$
f_{t+1}=(1-\beta)\ell+\beta f_t+\alpha(|z_t|-m_\nu)+\gamma z_t,\qquad
m_\nu=\frac{2\sqrt{\nu-2}\,\Gamma((\nu+1)/2)}{(\nu-1)\sqrt{\pi}\,\Gamma(\nu/2)}.
$$

Se adapta la logvarianza de [Nelson (1991)](https://doi.org/10.2307/2938260). La magnitud se centra con $E|z_t|$ de la t estandarizada. El signo entra por $\gamma$. Restringir $\beta<1$ estabiliza la dinámica de logvarianza del modelo, sin garantizar todos los momentos de la varianza o la invertibilidad global del filtro.

## E5 · FIAPARCH(1,d,1)-t

La especificación de potencia fraccionaria se basa en [Tse (1998)](https://doi.org/10.1002/%28SICI%291099-1255%28199801%2F02%2913%3A1%3C49%3A%3AAID-JAE459%3E3.0.CO%3B2-O), también disponible en el [repositorio del autor](https://ink.library.smu.edu.sg/soe_research/375/). El filtro usa los primeros mil coeficientes de la expansión en rezagos $L$.

$$
\sum_{j=1}^{\infty}\lambda_j L^j=1-\frac{(1-\phi L)(1-L)^d}{1-\beta L},
\qquad
h_t^{\delta/2}=\frac{\omega}{1-\beta}+\sum_{j=1}^{1000}\lambda_j (|y_{t-j}|-\gamma y_{t-j})^\delta.
$$

Se fija $\phi=(1-d)b_1/2$, $\beta=(d+\phi)b_2$ y $\omega=(1-\beta)e^a$. Con $D_1=d$ y $D_j=D_{j-1}(j-1-d)/j$ se obtiene $\lambda_1=d+\phi-\beta$ y $\lambda_j=\beta\lambda_{j-1}+D_j-\phi D_{j-1}$ para $j\ge2$. Estas restricciones son suficientes para pesos no negativos. Los choques transformados previos a la muestra valen uno. Se usa convolución directa sin renormalizar los pesos ni introducir datos futuros en los extremos. Se informa su suma y mínimo.

El truncamiento, la ley t y los límites son elecciones de implementación. El estudio de [Subramoney et al. (2025)](https://doi.org/10.3389/fams.2025.1567626) utiliza otras leyes de colas pesadas. La versión truncada aproxima la memoria fraccionaria a cuatro horas y no permite identificar dependencia de duración infinita. Si $\delta\ge\nu$, el momento incondicional de orden $\delta$ de la innovación t no existe.

## E6 · MS-GARCH-t de dos estados

Se usan recursiones paralelas como en [Haas, Mittnik y Paolella (2004)](https://doi.org/10.1093/jjfinec/nbh020). Para cada estado $i$ se actualiza su varianza con el mismo retorno observado y su propia varianza anterior.

$$
h_{i,t+1}=\omega_i+\alpha_i y_t^2+\beta_i h_{i,t},\qquad
P=\begin{pmatrix}p_{11}&1-p_{11}\\1-p_{22}&p_{22}\end{pmatrix}.
$$

Se aplica la transformación de E0 por estado, con niveles $\ell_1=\ell$ y $\ell_2=\ell+g$. Esta convención identifica las etiquetas según los niveles iniciales $h_{i,0}=e^{\ell_i}$, sin imponer un orden permanente sobre las varianzas filtradas. Se estima una $\nu$ común. Las probabilidades predictivas iniciales son las estacionarias de $P$, con $\pi_{1,0}=(1-p_{22})/(2-p_{11}-p_{22})$.

Sea $d_{i,t}$ la densidad t condicional de $y_t$ en el estado $i$. Se evalúa la mezcla $D_t=\sum_i\pi_{i,t}d_{i,t}$ mediante logaritmos. Tras observar $y_t$ se filtra $\tilde\pi_{i,t}=\pi_{i,t}d_{i,t}/D_t$ y se calcula $\pi_{t+1}=\tilde\pi_tP$. Se excluye el suavizado con datos futuros.

$$
\sum_{i=1}^{2}\pi_{i,t}\,T_\nu\left(\frac{q_{c,t}}{s\sqrt{h_{i,t}}a_\nu}\right)=c.
$$

La inversión se realiza por 56 pasos de bisección entre los cuantiles de los estados. La escala agregada $s\sqrt{\sum_i\pi_{i,t}h_{i,t}}$ solo se entrega como diagnóstico. Las duraciones $1/(1-p_{ii})$ se expresan en barras. El uso de dos estados y grados de libertad compartidos limita la complejidad respecto de variantes con más regímenes estudiadas por [Ardia et al. (2019)](https://doi.org/10.1016/j.frl.2018.08.009).

## E7 · GAS(1,1)-t

$$
f_{t+1}=(1-\beta)\ell+\beta f_t+\alpha S_t,\qquad
S_t=\frac{\nu+3}{\nu}\left(\frac{(\nu+1)z_t^2}{\nu-2+z_t^2}-1\right).
$$

La actualización usa la derivada de la logdensidad respecto de $f_t$ multiplicada por la inversa de la información de Fisher $2(\nu+3)/\nu$. Para $\nu$ finita el impacto de una innovación individual está acotado. El enlace logarítmico garantiza positividad. Véanse [Creal, Koopman y Lucas (2013)](https://doi.org/10.1002/jae.1279) y sus [ecuaciones para escala t](https://faculty.washington.edu/ezivot/econ589/crealKoopmanLucas2012_univariateVolatility.pdf).

## E13 · Realized GARCH logarítmico

$$
\begin{aligned}
f_{t+1}&=\omega+\beta f_t+\gamma x_t,\\
x_t&=\xi+\phi f_t+\tau_1z_t+\tau_2(z_t^2-1)+u_t,\\
u_t&\sim N(0,\sigma_u^2).
\end{aligned}
$$

La estructura de medición sigue a [Hansen, Huang y Shek (2012)](https://doi.org/10.1002/jae.1234). Se usa t para el retorno y ruido gaussiano independiente para el logaritmo de la varianza realizada. Los dos términos de Hermite vinculan la medición y la innovación contemporánea. $x_t$ entra por primera vez en el pronóstico de $t+1$.

Se toman $\beta=\rho(1-b)$, $\gamma=\rho b/\phi$, $\omega=(1-\beta)\ell-\gamma m$ y $\xi=m-\phi\ell$, así que $\beta+\gamma\phi=\rho<1$. Se perfila $\sigma_u$ con la raíz de la media cuadrática del residuo de medición de entrenamiento y piso $10^{-6}$. Se incluyen ambas densidades en el ajuste. El supuesto de error de medición homocedástico y gaussiano es una aproximación. El control E14C del plan compara fuentes de información dentro de la regresión cuantílica HAR y no constituye una ablación directa de la ecuación de medición de E13.

## Reproducción y pruebas

Se requieren Python, NumPy, SciPy y g++ con C++17 en Linux o Colab. La biblioteca se compila con optimización O3 en un directorio temporal privado y se elimina del disco después de cargarla en el proceso. No se distribuyen binarios.

~~~bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B vol.py
~~~

La prueba usa semilla 42, 1.072 observaciones sintéticas y 1.000 de estimación. Reconstruye de forma independiente la logverosimilitud con SciPy, contrasta las ecuaciones por observación, los pesos fraccionarios por expansión binomial, el gradiente de E7 por diferencias centrales y la inversión de la mezcla E6 por su CDF. Para cada modelo repite el ajuste con prefijos de 1, 25 y 60 barras posteriores al entrenamiento y altera el retorno y la RV de la última barra de cada prefijo. Exige que todos los cuantiles hasta esa barra se mantengan dentro de $10^{-9}$ pb. Estas pruebas verifican las identidades y la causalidad computacional en los escenarios simulados. La calibración empírica se evalúa aparte.
