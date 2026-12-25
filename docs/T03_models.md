# Tabla 3. Procedimientos para pronosticar el VaR de Bitcoin a cuatro horas

[Plan de evaluación](plan.md) · [Modelos de escala y régimen](vol.md) · [Cuantiles y valores extremos](tails.md)

Cada fila produce dos cuantiles de la pérdida de una posición larga en BTCUSDT al contado. Para la barra $t$, la pérdida es $L_t=-r_t$, donde $r_t$ es el rendimiento logarítmico en puntos básicos (pb). El VaR es $q_{t,c}=Q_c(L_t\mid\mathcal F_{t-1})$ para $c\in\{0.95,0.99\}$. La información disponible termina en la barra $t-1$. Las referencias enlazan a los métodos de origen. La última columna indica las restricciones y adaptaciones del estudio.

**Lectura de las ecuaciones.** La tercera columna da $q_{t,c}$ en pb. Dentro de la tabla, $r,y,h,f,z,q$ sin índice temporal corresponden a la barra anterior. Se normaliza el retorno mediante $y=r/s$, donde $s$ es la raíz del segundo momento de los retornos de entrenamiento. La varianza condicional de $y$ es $h$, con $f=\log h$ y $z=y/\sqrt h$. Los coeficientes son específicos de cada modelo y, para los cuantiles directos, de cada nivel.

En los modelos de escala con media cero se usa una t de Student de varianza unitaria. Si $T_\nu$ es la función de distribución t ordinaria, la transformación de una varianza predictiva $H$ al VaR es

$$
\mathcal V_c(H)=s\sqrt H\,a_\nu T_\nu^{-1}(c),
\qquad a_\nu=\sqrt{(\nu-2)/\nu},
\qquad 2.1\le\nu\le80.
$$

| ID | Procedimiento y fuente | VaR de la barra siguiente a la última observación | Mecanismo, interpretación y restricciones |
|---|---|---|---|
| E0 | **GARCH(1,1)-t** · [Bollerslev, 1986](https://doi.org/10.1016/0304-4076%2886%2990063-1) y [1987](https://doi.org/10.2307/1925546) | $\mathcal V_c(\omega+\alpha y^2+\beta h)$ | Referencia de escala. Estima persistencia y grosor de cola con $\omega>0$, $\alpha,\beta\ge0$ y $\alpha+\beta<1$. |
| E1 | **Simulación histórica** · [Michaelides y Poudyal, 2025](https://doi.org/10.1111/irfi.70029) | $\widehat Q_c(L_{t-W},\ldots,L_{t-1})$ | El cuantil empírico se mueve con la ventana. Se usan $W=\min(n,2190)$ barras, con $n$ observaciones de ajuste e interpolación lineal de tipo 7. |
| E2 | **AEWMA-t** · [Alexander y Dakos, 2023](https://doi.org/10.1080/14697688.2022.2159505) | $\mathcal V_c(\lambda h+(1-\lambda)(y-\eta)^2)$ | El desplazamiento permite respuestas distintas a subidas y caídas. Se estiman $0<\lambda<1$, $\eta$ y $\nu$. La media del retorno sigue siendo cero. |
| E3 | **GJR-GARCH-t** · [Glosten et al., 1993](https://doi.org/10.1111/j.1540-6261.1993.tb05128.x) | $\mathcal V_c(\omega+(\alpha+\gamma\mathbf1_{\{y<0\}})y^2+\beta h)$ | Una caída cambia la pendiente en $\gamma$. Ambas pendientes son positivas y $\alpha+\gamma/2+\beta<1$. Permite estudiar la asimetría frente a E0. |
| E4 | **EGARCH-t** · [Nelson, 1991](https://doi.org/10.2307/2938260) | $\mathcal V_c(\exp[(1-\beta)\ell+\beta f+\alpha(\lvert z\rvert-m_\nu)+\gamma z])$ | La logvarianza separa magnitud y signo. Se usa $m_\nu=E\lvert z\rvert$ de la t estandarizada y $0<\beta<1$. |
| E5 | **FIAPARCH(1,d,1)-t** · [Tse, 1998](https://doi.org/10.1002/%28SICI%291099-1255%28199801%2F02%2913%3A1%3C49%3A%3AAID-JAE459%3E3.0.CO%3B2-O) | $\mathcal V_c((e^a+\sum_{j=1}^{1000}\lambda_j(\lvert y_{t-j}\rvert-\gamma y_{t-j})^\delta)^{2/\delta})$ | Combina memoria fraccionaria, potencia y signo. Se trunca a 1.000 pesos no negativos, con $0<d<1$, $\delta>0$ y $\lvert\gamma\rvert<1$. |
| E6 | **MS-GARCH-t** · [Haas et al., 2004](https://doi.org/10.1093/jjfinec/nbh020) | $v$ que resuelve $\sum_{i=1}^2\pi_{i,t}T_\nu(v/(s a_\nu\sqrt{h_{i,t}}))=c$ | Dos varianzas GARCH evolucionan en paralelo. Se invierte la distribución de la mezcla con probabilidades predictivas filtradas y $\nu$ común. |
| E7 | **GAS(1,1)-t** · [Creal et al., 2013](https://doi.org/10.1002/jae.1279) | $\mathcal V_c(\exp[(1-\beta)\ell+\beta f+\alpha S(z)])$ | El gradiente de la logdensidad, escalado por la inversa de la información de Fisher, limita el efecto de un choque individual. Se exige $0<\beta<1$. |
| E8 | **CAViaR-SAV** · [Engle y Manganelli, 2004](https://doi.org/10.1198/073500104000000370) | $a+bq+d\lvert r\rvert$ | El cuantil responde a la magnitud del retorno. Ajuste por pérdida cuantílica con $a>0$, $0\le b\le0.999$ y $d\ge0$. |
| E9 | **CAViaR-AS** · [Engle y Manganelli, 2004](https://doi.org/10.1198/073500104000000370) | $a+bq+d^+\max(r,0)+d^-\max(-r,0)$ | Estima pendientes no negativas distintas para ganancias y pérdidas bajo los mismos límites de intercepto y persistencia de E8. |
| E10 | **GARCH-EVT** · [McNeil y Frey, 2000](https://doi.org/10.1016/S0927-5398%2800%2900012-8) | $\sigma_t^{(0)}(u+D_c)$ | Conserva la desviación predictiva en pb de E0. Ajusta una Pareto generalizada a los excesos de $L_t/\sigma_t^{(0)}$ sobre el umbral fijo $u$. |
| E11 | **POT dinámico** · [D’Innocenzo et al., 2026](https://doi.org/10.1080/07350015.2026.2619541) | $u_t(\kappa/(1-c))^{F_t}$ | La forma integrada $F_t$ cambia tras cada exceso. Se adopta un umbral CAViaR-SAV y se igualan forma y escala de la Pareto para excesos relativos. |
| E12 | **CAViaR-EVT** · [Trucíos y Taylor, 2023](https://doi.org/10.1002/for.2929) | $u_t(1+D_c)$ | Usa el mismo umbral SAV de E11. Ajusta forma y escala constantes por tramo a los excesos relativos positivos $L_t/u_t-1$. |
| E13 | **Realized GARCH logarítmico** · [Hansen et al., 2012](https://doi.org/10.1002/jae.1234) | $\mathcal V_c(\exp[\omega+\beta f+\gamma x_{t-1}])$ | Una ecuación de medición vincula $x_t=\log(RV_t/s^2)$ con la varianza latente. Retorno t, error de medición normal y $\beta+\gamma\phi<1$. |
| E14 | **HAR-QREG** · [Haugom et al., 2016](https://doi.org/10.1016/j.frl.2015.12.006) | $a_c+\sum_{k\in\{1,6,42\}}b_{c,k}\sqrt{k^{-1}\sum_{j=1}^{k}RV_{t-j}}$ | Ajusta cada cuantil por regresión lineal sin penalización. Las escalas de 4 horas, 1 día y 1 semana se adaptan al mercado continuo. |
| E15 | **Combinación convexa de cuantiles** · [Taylor, 2020](https://doi.org/10.1016/j.ijforecast.2019.05.014) | $\sum_{j\in J}w_{j,c}q^{(j)}_{t,c}$ | Se estiman pesos por nivel en validación, con $w_{j,c}\ge0$ y $\sum_j w_{j,c}=1$. Los pesos permanecen fijos en prueba. |

## Precisiones para reproducir la tabla

**Actualización de escala.** En E5, $e^a=\omega/(1-\beta)$ y los pesos se obtienen de la expansión fraccionaria que se detalla en el [manual de escala](vol.md). En E6, cada $h_{i,t}$ sigue la ecuación de E0 con parámetros de su estado. Las probabilidades $\pi_{i,t}$ se calculan antes de observar la pérdida de la barra. En E7 se emplea

$$
S(z)=\frac{\nu+3}{\nu}\left(\frac{(\nu+1)z^2}{\nu-2+z^2}-1\right).
$$

**Extrapolación de cola.** E10 a E12 fijan el nivel del umbral en $p=0.90$ con sensibilidades en 0.875 y 0.925. Se exigen 100 excesos de ajuste como mínimo, soporte válido y masa de cola $\kappa>0.05$. En E10, $\kappa$ es la proporción empírica de excesos estandarizados del entrenamiento. E11 y E12 emplean $\kappa=1-p$ y $u_t=q^{\mathrm{SAV}}_{t,p}$. Para E10 y E12, con forma $\xi$ y escala $\beta_{\mathrm{GPD}}>0$, el [manual de extremos](tails.md) desarrolla el incremento

$$
D_c=\frac{\beta_{\mathrm{GPD}}}{\xi}\left[\left(\frac{\kappa}{1-c}\right)^\xi-1\right],
\qquad D_c(0)=\beta_{\mathrm{GPD}}\log\left(\frac{\kappa}{1-c}\right).
$$

En E11, si $L_t>u_t$, la forma siguiente es $F_{t+1}=\omega+(1-\alpha)F_t+\alpha\log(L_t/u_t)$ con $\omega>0$ y $0<\alpha<1$. En otro caso $F_{t+1}=F_t$. La diferencia de E11 frente a E12 refleja tanto la dinámica de la forma como la restricción de escala.

**Información intradía.** E13 y E14 usan $RV_t$, suma de los cuadrados de 48 rendimientos de cinco minutos en pb. Para separar el efecto de la fuente intradía en E14, el control E14C sustituye $RV_{t-j}$ por $r_{t-j}^2$ con idéntica regresión y rezagos. Este control queda fuera de los 16 procedimientos y su alcance se limita a HAR-QREG.

**Combinación y comparación.** [James W. Taylor (2020)](https://doi.org/10.1016/j.ijforecast.2019.05.014) estudió combinaciones para VaR y pérdida esperada en la cola. E15 aplica la idea conocida de combinar pronósticos a los componentes predefinidos $J=\{0,3,6,9,10\}$. El estudio minimiza la pérdida cuantílica media de validación por programación lineal, sin intercepto ni regularización. Los componentes y las reglas de estimación son decisiones del presente diseño. La combinación puede asignar peso cero a un componente y los pesos pueden diferir entre niveles.

El [plan](plan.md) designa como rivales principales de E15 a E0, E1, E2, E3, E4, E6, E7, E8, E9 y E10. E5 y E11 a E14 son comparadores adicionales. El análisis incremental sobre E0 se realiza por separado, comparando su recalibración cuantílica con la misma regresión ampliada por uno de los pronósticos E1 a E14. La regla común conserva los pares de cuantiles originales y ordena los que se crucen antes de evaluar.
