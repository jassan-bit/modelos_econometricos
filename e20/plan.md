# E20 · Valores extremos sobre los residuos de E19

Diseño del 25 de diciembre de 2026. Se pretende reducir la pérdida cuantílica de las cuatro referencias E19, E18, E17 y E16-EQ al 95 % y al 99 %. Se mantendrá el candidato elegido en desarrollo aunque la evaluación sea desfavorable.

## Hipótesis y método

La [escala estacional de E19](../e19/plan.md) describe la volatilidad típica a cuatro horas. La magnitud de una pérdida extrema en relación con esa escala podría variar con el tiempo. Se propone un filtro inspirado en la [EVT para innovaciones de McNeil y Frey (2000)](https://doi.org/10.1016/S0927-5398%2800%2900012-8) y en el uso de excedencias pasadas en el [CAViaR adaptativo de Engle y Manganelli (2004)](https://doi.org/10.1198/073500104000000370). Combinar ambas ideas con el filtro HAR estacional, la regla de gravedad y el acotamiento de abajo es una especificación propia. La actualización no garantiza cobertura.

Para cada nivel $c$, $L_t$ es la pérdida de una posición larga en BTCUSDT spot de Binance, en puntos básicos, durante la barra que abre en $t$ UTC. Equivale a $-10^4$ veces el logaritmo del cociente entre el precio final y el último cierre disponible en el origen. Los retornos intradía son de cinco minutos. El residuo estandarizado es $Z_t=L_t/s_{c,t}$, con ubicación cero y la escala positiva pronosticada por E19. Se mantiene una escala por nivel con los hiperparámetros de E19.

En cada ajuste se calculan residuos internos con los coeficientes estimados en esa ventana. Se requieren 42 barras previas contiguas. Se toma el cuantil empírico lineal $u$ de orden $\tau$ y $p$ igual a la fracción observada de $Z_t>u$. Se estima una Pareto generalizada (GPD) sobre $Y_t=Z_t-u>0$, con supervivencia

$$
\bar G(y;\xi,\beta)=(1+\xi y/\beta)^{-1/\xi},\qquad
D_c=\frac{\beta}{\xi}\left[\left(\frac{p}{1-c}\right)^\xi-1\right].
$$

Si $\xi=0$ se usan $\exp(-y/\beta)$ y $\beta\log[p/(1-c)]$. Se exige $u>0$, $p>0{,}05$, al menos 100 excesos, escala positiva y soporte estricto en el ajuste y en el cuantil. Se aplica [máxima verosimilitud GPD](../tails.py) mediante Nelder–Mead sobre la forma entre −0,49 y 3 y el logaritmo de la escala relativa al exceso medio entre −12 y 12. Se ensayan formas iniciales de 0,01, 0,20 y 0,50 con escalas relativas $1-\xi$. Se escoge el mejor inicio convergente. Sin solución válida interior se detiene la ejecución. Se publican todos los intentos y la estabilidad por umbral.

## Calibración dinámica

Para cada nivel se mantiene la forma fija y se corrige la escala de los excesos. La actualización utiliza el error de frecuencia del VaR y, opcionalmente, la gravedad de cada exceso sobre $u$.

$$
\beta_t=\beta\exp(x_t),\quad q_{c,t}=s_{c,t}(u+D_c\exp(x_t)),\quad
A_t=\mathbf1\{Z_t>u\}\big[1-2\bar G(Z_t-u;\xi,\beta_t)\big].
$$

$$
x_{t+1}=\operatorname{clip}_{[-0.70,0.70]}
\left(2^{-1/h} x_t+\eta[\mathbf1\{L_t>q_{c,t}\}-(1-c)+w A_t]\right).
$$

La gravedad $A_t$ vale cero si no hay exceso y se sitúa entre −1 y 1 cuando lo hay. Su esperanza condicional al exceso es cero bajo la GPD correcta. Si la forma es negativa y se rebasa el extremo superior futuro, se asigna supervivencia cero y se registra el caso. El indicador de actualización usa el cuantil propio sin ordenar. Para evaluar se ordena cada par si hay cruce y se conservan ambos valores originales. Este modelo especifica dos cuantiles por separado, sin suponer una distribución conjunta completa.

El estado empieza en cero al terminar cada ajuste. Se emite el pronóstico antes de observar $L_t$. Una vez cerrada la barra se actualiza el estado para la siguiente. Los márgenes temporales alimentan los estados y rezagos, sin entrar en la puntuación ni reestimar parámetros. Tras el cierre de desarrollo, el filtro es continuo entre los tres periodos.

## Selección y controles

Se usa el [calendario común](../config/design.json) de seis ventanas expansivas con 2.154 orígenes de validación de 2024. Se reestiman las dos escalas de E19 en cada corte y se comprueban sus pronósticos contra el archivo de 2024. La inspección de desarrollo no mostró una asociación estable entre la escala prevista y el tamaño del exceso, por lo que se omite esa covariable adicional. Las especificaciones base de E19 y la calibración de E20 comparten la validación. Esta etapa sirve para selección.

La rejilla por nivel cruza $\tau$ en (0,90, 0,875, 0,925), semivida $h$ de 6, 42 o 168 barras, intensidad $\eta$ de 0,04, 0,12 o 0,30 y $w$ de 0 o 0,5. Gana la menor pérdida pinball conjunta de las seis ventanas sin redondear y antes de ordenar, con desempate por primer índice. Se exige una actualización dinámica por diseño. La GPD estática para el mismo umbral, la supresión de la gravedad y la supresión de la respuesta a las excedencias de VaR son controles descriptivos. Si $w=0$, dos de estos controles coinciden con E20 y la variante estática, respectivamente.

El ajuste final emplea 3.960 barras hasta el 24 de diciembre de 2024, con 3.876 residuos elegibles. No se ajustan coeficientes con 2025 ni 2026. El calendario ya fue examinado en el desarrollo de los modelos anteriores. El cierre de E20 antes de puntuar sus resultados deja trazabilidad, pero la evaluación es retrospectiva.

## Regla de decisión

Se mantienen 3.564 orígenes comunes del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026. Se estudian por separado septiembre a noviembre de 2026 (546) y el 1 al 24 de diciembre de 2026 (144). Cada barra cubre cuatro horas sin solapamiento.

En cada periodo se calcula $d_t=S_{rival,t}-S_{20,t}$ con la [pérdida pinball y la inferencia del proyecto](../docs/infer.md). Para contrastar $H_0:E[d_t]\le0$ se usa Diebold–Mariano unilateral con HAC Bartlett a 41 rezagos de calendario y Holm al 5 % en una familia de ocho hipótesis. **La superioridad conjunta exige ocho ganancias positivas y ocho rechazos ajustados en el periodo original.** Se informa como sensibilidad la versión bilateral de ocho, el sentido inverso y Holm sobre seis contrastes distintos, pues E18 copia a E17 al 95 % y a E16-EQ al 99 %. El ajuste no corrige toda la secuencia de investigaciones previas.

Se presentan intervalos puntuales del 95 % con 4.999 réplicas de bloques circulares emparejados de 42 barras, sensibilidad a 18 y 84 y semilla 42. Se calcula la clasificación sin redondear, QSS, conjunto de confianza de modelos y cobertura mediante Kupiec, independencia y cobertura condicional de Christoffersen y DQ. El umbral descriptivo de 0,10 pb de reducción de pérdida cuantílica no mide rentabilidad financiera. La inferencia es condicional al ajuste. Los diagnósticos de cobertura se interpretan aparte y con cautela cuando hay pocos eventos.
