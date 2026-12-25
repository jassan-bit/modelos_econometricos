# Cuantiles, extremos y medidas realizadas

[Implementación en Python](../tails.py) · [Calendario y criterios comunes](plan.md)

## Unidades y orden de cálculo

En la barra de cuatro horas con índice $t$, la pérdida de la posición larga es $L_t=-r_t$, con rendimientos logarítmicos en puntos básicos (pb). El objetivo es $q_{t,c}=Q_c(L_t\mid\mathcal F_{t-1})$ para $c=0.95,0.99$. El último rendimiento observable al emitir el pronóstico es $r_{t-1}$. Una excedencia del VaR ocurre cuando $L_t>q_{t,c}$.

La función recibe una secuencia de barras admitidas por la auditoría. Cada llamada estima los parámetros con los índices $0,\ldots,n-1$ y devuelve dos columnas para $t=n,\ldots,T-1$. En validación se hace una llamada por trimestre con muestra expansiva. En prueba se usa un solo ajuste previo. El horizonte de los rezagos corresponde al tiempo de barras válidas. Los controles de continuidad de las barras en evaluación se aplican en el proceso común. Cada función devuelve los cuantiles originales y el proceso común registra y ordena los cruces.

Para las estimaciones por cuantil, el criterio es la media de $\rho_c(L_t-q_{t,c})$, donde $\rho_c(x)=x(c-\mathbf 1_{\{x<0\}})$. El error de aproximación se mide en pb una vez deshecha cualquier normalización.

## E1 · Simulación histórica

Se actualiza el cuantil empírico de las $W=\min(n,2190)$ pérdidas inmediatamente anteriores a cada barra. Con seis barras diarias, la ventana completa representa 365 días de historia continua. La interpolación lineal de tipo 7 usa $a=(W-1)c$, $j=\lfloor a\rfloor$ e índices ordenados desde cero.

$$
q_{t,c}=(1-a+j)L_{(j)}+(a-j)L_{(j+1)}.
$$

La simulación histórica figura entre los controles de [Michaelides y Poudyal (2025)](https://doi.org/10.1111/irfi.70029). Aquí se adaptan frecuencia, ventana e interpolación.

## E8 y E9 · CAViaR

Se usan las recursiones SAV y AS de [Engle y Manganelli (2004)](https://doi.org/10.1198/073500104000000370), bajo la convención de pérdidas positivas. Véase el [manuscrito de los autores](https://pages.stern.nyu.edu/rengle/CAVIAR.pdf). Se define $x^+=\max(x,0)$ y $x^-=\max(-x,0)$. Cada nivel tiene sus propios coeficientes.

$$
\begin{aligned}
q^{\mathrm{SAV}}_{t,c}&=a_c+b_c q^{\mathrm{SAV}}_{t-1,c}+d_c|r_{t-1}|,\\
q^{\mathrm{AS}}_{t,c}&=a_c+b_c q^{\mathrm{AS}}_{t-1,c}
+d^+_c r^+_{t-1}+d^-_c r^-_{t-1}.
\end{aligned}
$$

Las siguientes decisiones numéricas son propias del estudio.

- Se divide el rendimiento por la media de su valor absoluto en entrenamiento. Se exige escala positiva. El estado inicial es el cuantil empírico de las primeras 42 pérdidas normalizadas, con piso de $10^{-8}$. Se recorren esas 42 barras antes de puntuar la primera observación de ajuste. El intercepto se devuelve en pb.
- En unidades normalizadas se restringe $a_c\ge10^{-10}$, $0\le b_c\le0.999$ y las pendientes de magnitud a valores no negativos. La respuesta asimétrica permite pendientes distintas y las dos pueden alcanzar cero.
- Se ensayan tres persistencias iniciales $b\in\{0.45,0.85,0.97\}$. Para cada una se calcula $k=(1-b)\max(10^{-8},Q_c(L/\text{escala}))$ con el entrenamiento. El intercepto inicial es $0.4k$ y cada pendiente inicial es $0.6k$.

La optimización local por múltiples arranques puede converger a distintos mínimos. El informe guarda el valor de cada intento. E11 y E12 comparten los ajustes SAV por corte y cuantil intermedio. La memoria caché se identifica mediante los retornos de entrenamiento, el cuantil y la variante de CAViaR.

## E10 a E12 · Excesos sobre un umbral

El nivel intermedio $p$ es 0.90 en la especificación principal. Los niveles 0.875 y 0.925 se estiman por separado para estudiar sensibilidad. En cada caso $\kappa$ denota la probabilidad de exceder el umbral. Se exige $\kappa>0.05$, al menos 100 excesos estrictos de entrenamiento y un umbral positivo. Estos requisitos permiten extrapolar ambos cuantiles por encima del umbral. No garantizan que la aproximación de valores extremos sea precisa, en particular cuando el nivel objetivo es 95 %.

### E10 · GARCH-EVT

Se sigue el estimador de cola de [McNeil y Frey (2000)](https://doi.org/10.1016/S0927-5398\(00\)00012-8), ecuaciones 9 y 10 del [manuscrito](https://www.sfu.ca/~rjones/econ811/readings/mcneilfrey00.pdf). El filtro se adapta al caso de media cero y desviación condicional $\sigma_t$ de E0. Sus parámetros proceden del mismo corte de entrenamiento. La escala de una barra se calcula antes de realizar su pérdida.

Con $z_t=L_t/\sigma_t$, se estima $u=Q_p(z)$ por interpolación lineal en los $n$ valores de entrenamiento y $\kappa=\#\{z_t>u\}/n$. Se ajusta una Pareto generalizada (GPD) a $y_t=z_t-u>0$. Para forma $\xi$ y escala $\beta$ se define

$$
D_c(\xi,\beta,\kappa)=
\begin{cases}
\frac{\beta}{\xi}\left[\left(\frac{\kappa}{1-c}\right)^\xi-1\right], & \xi\ne0,\\
\beta\log\left(\frac{\kappa}{1-c}\right), & \xi=0.
\end{cases}
$$

El VaR en pb es $q_{t,c}=\sigma_t[u+D_c]$. En la evaluación se actualiza $\sigma_t$ y se mantienen fijos $u,\xi,\beta,\kappa$.

### E11 · POT con forma dinámica integrada

Se implementan las ecuaciones 1 a 5 de [D’Innocenzo, Lucas, Schwaab y Zhang (2026)](https://doi.org/10.1080/07350015.2026.2619541), según el [manuscrito de los autores, sección 2](https://www.berndschwaab.eu/papers/DLSZ2_Sep2025.pdf). La adaptación usa como umbral $u_t=q^{\mathrm{SAV}}_{t,p}$ y $\kappa=1-p$. Los autores usan el modelo de Patton y colaboradores para el umbral en su aplicación y extrapolan a otros niveles.

Sea $t_i$ la barra del exceso número $i$, con $y_i=L_{t_i}/u_{t_i}-1>0$. La supervivencia condicional para el exceso relativo es $(1+y)^{-1/f_i}$ con $f_i>0$. En unidades relativas esta GPD tiene forma y escala iguales a $f_i$. La logverosimilitud por exceso y la recursión publicada son

$$
\ell_i=-\log f_i-(1+1/f_i)\log(1+y_i),
\qquad
f_{i+1}=\omega+(1-\alpha)f_i+\alpha\log(1+y_i).
$$

El estado que se usa en la barra $t$ corresponde a $i(t)=1+\sum_{s=42}^{t-1}\mathbf1_{\{L_s>u_s\}}$. El pronóstico es

$$
q_{t,c}=u_t\left(\frac{\kappa}{1-c}\right)^{f_{i(t)}}.
$$

Así, el exceso actual solo afecta a la forma disponible desde la próxima barra. La forma se mantiene entre excesos y el umbral SAV se actualiza en cada barra.

Se inicializa $f_1$ con la media de $\log(1+y_i)$ en el entrenamiento y se minimiza el negativo de la media de $\ell_i$. Se acotan $\omega\in[10^{-9},5]$ y $\alpha\in[10^{-6},0.999]$. Se optimiza $\log\omega$ con puntos de inicio $(\omega,\alpha)$ iguales a $(10^{-5},0.005)$, $(10^{-4},0.04)$ y $(0.001,0.2)$. Estos límites, arranques e inicialización se fijan para el estudio. Si el ajuste queda cerca del mínimo de $\alpha$, la reacción a nuevos excesos será débil.

### E12 · CAViaR-EVT

El procedimiento sigue la sección 2.7 de [Trucíos y Taylor (2023)](https://doi.org/10.1002/for.2929), disponible en el [texto de los autores](https://users.ox.ac.uk/~mast0315/ImprovingCrypto_JF.pdf). Con el mismo $u_t=q^{\mathrm{SAV}}_{t,p}$ y $\kappa=1-p$ de E11, se ajustan dos parámetros constantes a los excesos positivos $y_t=L_t/u_t-1$. El VaR queda en pb mediante

$$
q_{t,c}=u_t[1+D_c(\xi,\beta,\kappa)].
$$

La aplicación original emplea 7,5 % de masa de cola y pronósticos diarios al 95 % y 97,5 %. La aplicación presente incluye su umbral como sensibilidad y evalúa 95 % y 99 % a cuatro horas. E11 y E12 comparten el filtro intermedio. Difieren tanto en la evolución de la forma como en la restricción de escala y forma de la GPD.

### Ajuste GPD y auditoría de extremos

Para E10 y E12, con localización cero, se minimiza la media de

$$
\log\beta+(1+1/\xi)\log(1+\xi y/\beta)
$$

con límite $\log\beta+y/\beta$ si $\xi=0$. Se estima $\xi\in[-0.49,3]$ y $\log(\beta/\bar y)\in[-12,12]$. En los tres puntos iniciales $\xi$ vale 0.01, 0.20 o 0.50 y $\beta=\bar y(1-\xi)$. Se requiere $\beta>0$ y $1+\xi y/\beta>0$ en los excesos de entrenamiento y en los excesos pronosticados. En E11 el factor de soporte es $1+y$. Todas las extrapolaciones deben ser finitas y superar el umbral.

Las formas se estiman de nuevo en cada corte de ajuste. Para cada umbral quedan registrados los números de barras y de excesos usados en ajuste y observados después, además del margen mínimo de soporte. Las pérdidas posteriores que superen un extremo finito se contabilizan y se conservan para la puntuación. No hay reestimación en respuesta a ellas. La estabilidad se revisa mediante la variación de la forma entre umbrales y cortes. En E11 se informan medias y rangos de los estados por barra para cada segmento. La marca de frontera registra estimaciones que alcanzan o rozan las cotas.

El fallo del ajuste principal se propaga al proceso común. Si falla una sensibilidad, se conserva el motivo y se omite solo esa alternativa. Los umbrales auxiliares no participan en la selección de E15.

## E14 y E14C · HAR-QREG

[Haugom y colaboradores (2016)](https://doi.org/10.1016/j.frl.2015.12.006) usan medidas de volatilidad diaria, semanal y mensual para el VaR del día siguiente. Aquí se adaptan la agregación y las escalas a Bitcoin. Sea $V_s$ la suma de los 48 rendimientos logarítmicos de cinco minutos al cuadrado en la barra $s$, en pb². En el control E14C se sustituye únicamente $V_s$ por $r_s^2$, con la misma matriz de rezagos y el mismo método de estimación.

$$
x_{t,k}=\sqrt{\frac1k\sum_{j=1}^k V_{t-j}},
\qquad
q_{t,c}=a_c+\sum_{k\in\{1,6,42\}}b_{c,k}x_{t,k}.
$$

Se estima una regresión cuantílica lineal sin penalización, desde $t=42$ hasta $n-1$. Con la matriz $X$ que incluye el intercepto, la respuesta $L$ y un vector $\mathbf1$ de unos, el programa dual maximiza $L^\top(z-(1-c)\mathbf1)$ sujeto a $X^\top z=(1-c)X^\top\mathbf1$ y $0\le z\le1$. Se escala cada columna por su raíz cuadrática media y se recuperan los coeficientes en unidades originales de los multiplicadores de igualdad. Se exige rango completo. HiGHS usa simplex dual, hasta 100.000 iteraciones y tolerancias de factibilidad de $10^{-8}$. Se verifica que la brecha entre el objetivo medio primal $P$ y el dual sea a lo sumo $10^{-7}\max(1,|P|)$.

## Convergencia y comprobación independiente

Los ajustes no lineales de CAViaR y de cola usan Nelder–Mead acotado con hasta 1.500 iteraciones por arranque, tolerancia de parámetros de $10^{-8}$ y tolerancia de objetivo de $10^{-10}$. Se elige el menor objetivo admisible entre los intentos convergentes. En empate se conserva el primer arranque. Los totales principales de E11 y E12 incluyen el ajuste SAV que se reutiliza. Cada sensibilidad detalla su propio costo lógico.

Ejecutar desde la raíz del repositorio

~~~bash
python tails.py
~~~

La prueba genera 2.840 observaciones sintéticas con semilla 42 y reserva las últimas 240. Comprueba de forma independiente las recursiones, los cuantiles empíricos, la extrapolación con la inversa de supervivencia de SciPy, el límite exponencial de la GPD y los regresores de varias escalas. En tres cortes elimina el futuro y sustituye el rendimiento y la varianza de la última barra incluida por valores extremos. Exige igualdad exacta de los pronósticos hasta esa barra, incluidos los umbrales alternativos.
