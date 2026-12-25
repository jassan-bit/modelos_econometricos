# Modelos econométricos para el VaR de Bitcoin al 95 % y al 99 %

**Paper 5 · Revisión de literatura y propuesta de comparación · 25 de diciembre de 2026**

¿Qué mejora la predicción de pérdidas de Bitcoin una vez modelada la volatilidad con colas pesadas? Para responder interesa distinguir tres mecanismos. La volatilidad puede reaccionar de forma distinta ante caídas y subidas, el cuantil puede tener una dinámica propia y la distribución de pérdidas extremas puede cambiar con el tiempo.

[Tabla de 35 modelos y variantes en CSV](modelos_var_bitcoin.csv) · [Registro de 30 referencias en CSV](estudios_var_bitcoin.csv)

## Qué muestran dos comparaciones en Bitcoin

**A una hora.** [Alexander y Dakos (2023)](https://doi.org/10.1080/14697688.2022.2159505) evaluaron 1.465 pronósticos de una posición larga entre el 1 de mayo y el 1 de julio de 2021. Las tablas 14 y A3 permiten comparar dos modelos en las mismas horas. La tasa que aparece entre paréntesis se calculó dividiendo el número publicado de excedencias entre 1.465.

| VaR | Excedencias esperadas | GARCH-t | AEWMA-t con λ = 0,925 y η = 0,7 % | Tasa más próxima a la nominal entre los dos |
|:---|---:|---:|---:|:---|
| 95 % | 73,25 (5 %) | 85 (5,80 %) | 56 (3,82 %) | GARCH-t |
| 99 % | 14,65 (1 %) | 23 (1,57 %) | 15 (1,02 %) | AEWMA-t |

El orden cambia al cambiar el nivel de confianza. Para determinar cuál tuvo menor pérdida cuantílica harían falta los pronósticos y las pérdidas de cada hora, o una tabla de esa métrica.

**A un día.** [Li et al. (2022)](https://doi.org/10.1080/1540496X.2021.1873127) reservaron 300 observaciones de BTC/CNY. En la tabla 1, las tasas de excedencia de CAViaR-SAV y CAViaR-AS fueron 5,00 % y 4,67 % para el VaR al 95 %. Al 99 %, ambas fueron 1,33 %, equivalentes a cuatro excedencias frente a tres esperadas. Con tan pocos episodios, las diferencias pequeñas de cobertura son difíciles de interpretar.

## Definición y unidades

Se considera una posición larga y un horizonte $h$ que se debe fijar antes de evaluar. Si $P_t$ es el precio de Bitcoin, se expresa la pérdida logarítmica en puntos básicos como

$$
L_{t,h}=-10^4\log(P_{t+h}/P_t),\qquad
v_{c,t}=Q_c(L_{t,h}\mid\mathcal F_t),\quad c\in\{0.95,0.99\}.
$$

Una excedencia ocurre cuando $L_{t,h}>v_{c,t}$. Con una distribución continua bien calibrada, la probabilidad condicional de excedencia es $1-c$. Los cuantiles inferiores del 5 % y del 1 % de los rendimientos corresponden, cambiando el signo, al VaR del 95 % y del 99 % de las pérdidas.

Si el modelo de **rendimientos** en las mismas unidades y al mismo horizonte es $R_{t,h}=\mu_{t,h}+\sigma_{t,h}Z_{t,h}$, con escala positiva, se obtiene

$$
v_{c,t}=-\mu_{t,h}-\sigma_{t,h}F^{-1}_{Z\mid\mathcal F_t}(1-c).
$$

Una estimación de volatilidad necesita, además, el cuantil de la innovación. Para interpretar la escala como desviación estándar se deben estandarizar las innovaciones. En cambio, CAViaR y la regresión cuantílica ajustan el cuantil directamente. Si se utilizan varios pasos hay que modelar la distribución acumulada del horizonte o estimar directamente la pérdida acumulada.

## Catálogo de modelos

Las filas son modelos, variantes y controles estadísticos. Varios pertenecen a una misma familia. La última columna remite a los números del registro bibliográfico e incluye enlaces directos. El catálogo propone aplicaciones a ambos niveles, con la salvedad de que la extrapolación de cola exige un umbral adecuado.

| Modelo o variante | Vía de estimación | Cómo obtiene el VaR | Qué permite evaluar | Referencias |
| :--- | :--- | :--- | :--- | :--- |
| 01 · **Simulación histórica (HS)** | Empírica | Calcula el percentil de las pérdidas pasadas en una ventana móvil. | Referencia sencilla. Al 99 % importan mucho la ventana y el número de pérdidas extremas. | [04](https://doi.org/10.1111/irfi.70029) |
| 02 · **EWMA / RiskMetrics** | Escala | Pondera más los rendimientos recientes al actualizar la varianza. Requiere un cuantil de innovación. | Control de volatilidad de bajo coste. Fijar distribución y factor de decaimiento con datos previos. | [04](https://doi.org/10.1111/irfi.70029) · [06](https://doi.org/10.1016/j.ribaf.2020.101259) |
| 03 · **AEWMA-t** | Escala | Permite que la respuesta de la volatilidad difiera según el signo del choque y usa innovaciones t. | Aísla el valor de la asimetría si también se estima EWMA-t simétrica. | [01](https://doi.org/10.1080/14697688.2022.2159505) |
| 04 · **GARCH(1,1) normal** | Escala | Combina la última innovación al cuadrado con la varianza previa. Usa cuantiles normales. | Control para medir el coste de asumir colas gaussianas. | [04](https://doi.org/10.1111/irfi.70029) · [13](https://doi.org/10.1080/13504851.2023.2208824) |
| 05 · **GARCH(1,1)-t** | Escala | Sustituye la normal por una t de Student estandarizada. | Referencia propuesta para medir mejoras con el mismo horizonte y la misma información. | [01](https://doi.org/10.1080/14697688.2022.2159505) · [04](https://doi.org/10.1111/irfi.70029) · [16](https://doi.org/10.1515/jtse-2023-0039) |
| 06 · **GARCH con t asimétrica** | Escala | Permite que la distribución de los choques tenga distinta masa en cada cola. | Comparar con GARCH-t manteniendo la ecuación de varianza. | [13](https://doi.org/10.1080/13504851.2023.2208824) · [20](https://doi.org/10.1002/for.2929) |
| 07 · **GJR-GARCH** | Escala | Añade un efecto del signo del choque al término cuadrático de la varianza. | Comparar con GARCH bajo la misma ley de innovaciones. Estimar el signo del efecto. | [03](https://doi.org/10.1016/j.frl.2018.08.009) · [13](https://doi.org/10.1080/13504851.2023.2208824) · [20](https://doi.org/10.1002/for.2929) |
| 08 · **EGARCH** | Escala | Actualiza el logaritmo de la varianza con el signo y el tamaño de los choques estandarizados. | Comprueba si la respuesta logarítmica ayuda frente a GARCH-t. | [01](https://doi.org/10.1080/14697688.2022.2159505) · [09](https://doi.org/10.1177/22785337221148878) · [13](https://doi.org/10.1080/13504851.2023.2208824) |
| 09 · **TGARCH de Zakoïan** | Escala | Introduce el umbral de signo en la desviación estándar. | Especificar la ecuación para distinguir esta variante de la convención que llama TGARCH al GJR. | [13](https://doi.org/10.1080/13504851.2023.2208824) |
| 10 · **APARCH** | Escala | Estima una potencia de la volatilidad y permite efectos diferentes para alzas y caídas. | Contrastar si la potencia libre compensa los parámetros adicionales. | [09](https://doi.org/10.1177/22785337221148878) |
| 11 · **CGARCH** | Escala | Separa la varianza en un componente persistente y una desviación transitoria. | Estudiar si distinguir tendencias largas de episodios breves mejora la calibración. | [09](https://doi.org/10.1177/22785337221148878) |
| 12 · **FIGARCH / HYGARCH** | Escala | Representan memoria larga mediante un decaimiento lento de los efectos pasados. | Comprobar fuera de muestra el valor de la memoria frente a la persistencia de GARCH. | [14](https://doi.org/10.3390/jrfm13060107) |
| 13 · **FIAPARCH** | Escala | Combina memoria fraccionaria, potencia flexible y respuesta asimétrica. | Contrastar con APARCH para estudiar qué añade la memoria. | [15](https://doi.org/10.3389/fams.2025.1567626) |
| 14 · **GARCH robusto** | Escala | Limita la influencia de observaciones atípicas al actualizar la volatilidad o estimar parámetros. | Evaluar con las pérdidas íntegras, incluidas las más extremas. | [21](https://doi.org/10.1016/j.ijforecast.2019.01.003) |
| 15 · **MS-GARCH** | Distribución | Filtra la probabilidad de cada régimen, mezcla las distribuciones predictivas e invierte la distribución resultante. | Comparar uno, dos o tres estados. Evitar promediar cuantiles o usar probabilidades suavizadas con datos futuros. | [03](https://doi.org/10.1016/j.frl.2018.08.009) · [23](https://doi.org/10.1016/j.ribaf.2018.12.009) |
| 16 · **t-StAR** | Distribución | Utiliza una estructura autorregresiva t de Student con varianza condicional heterogénea en el tiempo. | Contrastar su flexibilidad temporal frente a GARCH-t. | [04](https://doi.org/10.1111/irfi.70029) |
| 17 · **GAS / modelos de puntuación** | Distribución | Actualiza parámetros mediante el gradiente de la log-verosimilitud condicional. El VaR se obtiene de la distribución actualizada. | Distinguir cambios en escala, asimetría y forma de cola. Controlar la ley de innovaciones. | [05](https://doi.org/10.1016/j.frl.2018.09.014) · [06](https://doi.org/10.1016/j.ribaf.2020.101259) |
| 18 · **Volatilidad estocástica (SV, SV-t)** | Distribución | Integra la incertidumbre sobre la volatilidad latente en la distribución predictiva. | Comparar SV-t y GARCH-t con el mismo horizonte. | [16](https://doi.org/10.1515/jtse-2023-0039) |
| 19 · **SV con saltos correlacionados (SVCJ)** | Distribución | Simula la distribución de rentabilidades con saltos en precio y varianza. | Contrastar el aporte de los saltos frente a SV sin saltos. | [17](https://doi.org/10.1016/j.frl.2025.108528) |
| 20 · **Realized GARCH** | Distribución | Usa una ecuación de medición para vincular la varianza latente con medidas realizadas intradía. | Necesita datos de mayor frecuencia que el periodo de agregación. Fijar una ley predictiva. | [13](https://doi.org/10.1080/13504851.2023.2208824) · [19](https://doi.org/10.1016/j.econmod.2026.107615) |
| 21 · **Realized GARCH con saltos** | Distribución | Incorpora una intensidad de saltos que varía en el tiempo. | Aislar el componente de saltos frente a Realized GARCH con las mismas mediciones. | [19](https://doi.org/10.1016/j.econmod.2026.107615) |
| 22 · **Simulación histórica filtrada (GARCH-FHS)** | Semiparamétrica | Reutiliza la distribución empírica de choques estandarizados y restituye la escala pronosticada. | Comparar con GARCH-t para evaluar la forma de los residuos sin imponer una t. | [22](https://doi.org/10.48550/arXiv.1708.09343) |
| 23 · **POT-GPD** | Extremos | Ajusta una Pareto generalizada a los excesos sobre un umbral de pérdidas. | El cuantil buscado debe quedar por encima del umbral. Documentar estabilidad y número de excesos. | [07](https://doi.org/10.1002/hf2.10032) · [25](https://doi.org/10.1016/S0927-5398(00)00012-8) |
| 24 · **GARCH-EVT** | Extremos | Filtra la escala con GARCH, ajusta una cola GPD a pérdidas estandarizadas y vuelve a las unidades originales. | Especialmente informativo para 99 %. Contrastar con GARCH-t y GARCH-FHS. | [08](https://doi.org/10.1016/j.frl.2022.103086) · [09](https://doi.org/10.1177/22785337221148878) · [25](https://doi.org/10.1016/S0927-5398(00)00012-8) |
| 25 · **POT dinámico / EVT dinámica** | Extremos | Permite que los parámetros de la cola cambien con el tiempo. | Probar la dinámica bajo un umbral comparable. Distinguir la probabilidad del umbral del nivel del VaR. | [08](https://doi.org/10.1016/j.frl.2022.103086) · [10](https://doi.org/10.1080/07350015.2026.2619541) |
| 26 · **Regresión cuantílica** | Cuantil directo | Estima el cuantil condicional como función de predictores disponibles al emitir el pronóstico. | Contrastar variables de mercado y medidas realizadas con la misma estructura. | [18](https://doi.org/10.1016/j.frl.2023.103843) · [28](https://doi.org/10.1016/j.ijforecast.2009.12.015) |
| 27 · **HAR-QREG** | Cuantil directo | Relaciona el cuantil con volatilidades observadas en varias escalas temporales. | Separar el efecto de usar más historia del efecto de cambiar el estimador. Adaptar las escalas al horizonte. | [26](https://doi.org/10.1016/j.frl.2015.12.006) · [18](https://doi.org/10.1016/j.frl.2023.103843) |
| 28 · **CAViaR-SAV** | Cuantil directo | Actualiza el cuantil con su rezago y el valor absoluto del retorno pasado. | Modelo sencillo de persistencia del cuantil. | [02](https://doi.org/10.1080/1540496X.2021.1873127) · [12](https://doi.org/10.1186/s40854-021-00297-3) · [24](https://doi.org/10.1198/073500104000000370) |
| 29 · **CAViaR-AS** | Cuantil directo | Permite pendientes distintas para rendimientos positivos y negativos. | Comparar con SAV para probar la asimetría directamente en la cola. | [02](https://doi.org/10.1080/1540496X.2021.1873127) · [12](https://doi.org/10.1186/s40854-021-00297-3) · [24](https://doi.org/10.1198/073500104000000370) |
| 30 · **CAViaR-IG** | Cuantil directo | Impone una recursión de tipo GARCH en el cuantil al cuadrado. | Se ajusta por pérdida cuantílica y permite contrastar el papel de imponer una distribución. | [02](https://doi.org/10.1080/1540496X.2021.1873127) · [24](https://doi.org/10.1198/073500104000000370) |
| 31 · **CAViaR adaptativo** | Cuantil directo | Ajusta el umbral según las excedencias observadas frente a la tasa objetivo. | Evaluar su velocidad de reacción y estabilidad en el 99 %. | [02](https://doi.org/10.1080/1540496X.2021.1873127) · [24](https://doi.org/10.1198/073500104000000370) |
| 32 · **CAViaR-X** | Cuantil directo | Añade variables observables a la recursión del cuantil. | Comparar con la misma versión sin la variable para medir aporte incremental. | [12](https://doi.org/10.1186/s40854-021-00297-3) |
| 33 · **CAViaR-EVT** | Cuantil y extremos | Usa un cuantil intermedio dinámico y extrapola con teoría de extremos. | Contrastar con CAViaR al nivel final. Exige suficientes excesos. | [20](https://doi.org/10.1002/for.2929) |
| 34 · **ES-CAViaR / MS-CAViaR** | VaR y ES conjuntos | Estima el cuantil y la pérdida media más allá de ese umbral, con uno o varios regímenes. | Puntuar el VaR por separado y usar una pérdida conjunta solo para el par VaR–ES. | [11](https://doi.org/10.1016/j.frl.2022.102826) · [20](https://doi.org/10.1002/for.2929) |
| 35 · **Regresión de expectiles calibrada** | Conversión | Estima un expectil y calibra su nivel para recuperar el cuantil de interés. | El expectil 0,99 no equivale en general al cuantil 0,99. Verificar la correspondencia fuera de muestra. | [27](https://doi.org/10.1093/jjfinec/nbn001) |

## Cómo evaluar información incremental

**Propuesta de diseño independiente.** El activo es Bitcoin. Quedan por fijar el par de cotización, el mercado, el horizonte, la muestra, la frecuencia de emisión y las reglas de reestimación. La referencia propuesta es GARCH(1,1)-t. La comparación inicial incluye también HS, AEWMA-t, GJR-GARCH-t, CAViaR-SAV, CAViaR-AS, MS-GARCH-t y GARCH-EVT. Es una selección por mecanismos y viabilidad. No se ha realizado un experimento propio.

| Pregunta | Comparación controlada | Interpretación |
|:---|:---|:---|
| ¿Importa la distribución de los choques? | GARCH normal, GARCH-t y GARCH con t asimétrica | Mantener orden, media, ventana y política de ajuste. |
| ¿Importa el signo del último movimiento? | GARCH-t frente a GJR-GARCH-t y, por separado, CAViaR-SAV frente a CAViaR-AS | Distinguir la asimetría de la volatilidad de la del cuantil. |
| ¿Ayuda modelar los extremos? | GARCH-t frente a GARCH-FHS y GARCH-EVT | Fijar el mismo filtro de escala y variar el método para obtener el cuantil del residuo. |
| ¿Hay información útil en los regímenes? | GARCH-t frente a MS-GARCH-t | Mantener la misma ley de innovación por estado y escoger el número de estados en validación. |
| ¿Es útil un segundo pronóstico incluso si por sí solo no gana? | Referencia recalibrada frente a la misma referencia recalibrada más el segundo pronóstico | Comparar sobre datos posteriores y complementar con el contraste de [Giacomini y Komunjer (2005)](https://doi.org/10.1198/073500105000000018). |

1. **Separación temporal.** Construir datos y predicciones desde cero. Ajustar únicamente con información disponible al emitir cada pronóstico. Usar validación cronológica para elegir variantes, distribuciones y umbrales. Reservar un periodo final intacto. En los límites de cada bloque excluir los objetivos que aún no se hayan realizado.
2. **Precisión.** Calcular en cada origen la pérdida cuantílica $\rho_c(u)=u(c-\mathbf{1}_{\{u<0\}})$, con $u=L_{t,h}-v_{c,t}$. Una media menor indica mayor precisión. Comparar en las mismas fechas y por separado al 95 % y al 99 %.
3. **Calibración.** Informar el número de excedencias, la tasa observada, la nominal y los agrupamientos. Usar pruebas de Kupiec, Christoffersen y cuantiles dinámicos (DQ) cuando correspondan. Si las pérdidas se solapan, evaluar también secuencias sin solapamiento y ajustar la inferencia a la dependencia temporal. La falta de rechazo no acredita por sí sola la calibración.
4. **Aporte adicional.** Generar pronósticos previos fuera de muestra para ajustar dos regresiones cuantílicas por nivel. Comparar $a+bv_{B,t}$ con $a'+b'v_{B,t}+d v_{j,t}$, donde $B$ es la referencia y $j$ el candidato. Las dos ecuaciones se estiman en las mismas fechas previas. Compararlas después, fuera de la muestra de combinación. Esta referencia controla la mejora atribuible a recalibrar.
5. **Inferencia.** Reportar diferencias emparejadas de pérdida, intervalos por bloques y, cuando proceda, el contraste de [Diebold y Mariano (1995)](https://doi.org/10.1080/07350015.1995.10524599). Para la hipótesis de abarcamiento usar [Giacomini y Komunjer (2005)](https://doi.org/10.1198/073500105000000018) respetando sus condiciones. Predefinir los contrastes y ajustar por [Holm (1979)](https://www.jstor.org/stable/4615733) cuando se prueben varios candidatos o cuantiles. Documentar fallos de convergencia y cruces de cuantiles.

Al 99 %, 1.000 pronósticos calibrados producen en promedio diez excedencias. La dependencia entre observaciones puede reducir la información efectiva. Un modelo que sube el umbral puede registrar menos excedencias y empeorar su pérdida cuantílica. Un modelo que transforma los mismos precios puede ofrecer una representación útil sin añadir una fuente de datos externa.

## Registro de estudios con Bitcoin o criptomonedas

Revisión narrativa dirigida. Se buscaron trabajos con los términos Bitcoin, cryptocurrency, value-at-risk, quantile forecasting, GARCH, GAS, CAViaR, extreme value theory, realized volatility e intraday. Se priorizaron estudios originales y se cotejaron tablas o textos de autor cuando estuvieron disponibles. En otros casos el alcance se limita al resumen o extracto editorial. La selección no es una revisión sistemática ni un metaanálisis.

La columna de niveles solo registra los de interés identificados en la fuente. «Por verificar» indica que el dato no se confirmó en el material consultado. «Datos diarios» identifica la frecuencia y no presupone el horizonte. Los resultados de diferentes activos, periodos y reglas de evaluación no forman una clasificación común.

| Estudio | Frecuencia u horizonte | VaR de interés (%) | Modelos | Lectura y límites |
| :--- | :--- | :--- | :--- | :--- |
| 01 · [Alexander y Dakos (2023)](https://doi.org/10.1080/14697688.2022.2159505) | 1 h y 1 día | 95 y 99 | EWMA, AEWMA, GARCH y EGARCH | Tablas 14 y A3. Comparan cobertura de Bitcoin y otras criptomonedas, con resultados diferentes por cuantil. |
| 02 · [Li et al. (2022)](https://doi.org/10.1080/1540496X.2021.1873127) | 1 día | 95 y 99 | Cuatro variantes de CAViaR | Tabla 1. En 300 observaciones de BTC/CNY fuera de muestra, SAV y AS registraron 1,333 % de excedencias al 99 %. |
| 03 · [Ardia, Bluteau y Rüede (2019)](https://doi.org/10.1016/j.frl.2018.08.009) | 1 día | 95 y 99 | GARCH y GJR con hasta tres regímenes | Tabla 4. Evaluaron 1.355 pronósticos. Destacó el modelo de tres regímenes según cobertura condicional y la prueba DQ. |
| 04 · [Michaelides y Poudyal (2025)](https://doi.org/10.1111/irfi.70029) | 1 día | 95 y 99 | HS, EWMA, GARCH normal y t, t-StAR | Análisis de cinco criptomonedas y tres ventanas de estimación. Comparan razones de excedencias y pruebas de cobertura. |
| 05 · [Troster et al. (2019)](https://doi.org/10.1016/j.frl.2018.09.014) | Diario | 99 | GAS y GARCH | Entre 45 especificaciones destacaron los modelos GAS de colas pesadas en cobertura al 1 % de la distribución de rendimientos. |
| 06 · [Liu et al. (2020)](https://doi.org/10.1016/j.ribaf.2020.101259) | 1 día | 95 y 99 | RiskMetrics, EWMA y GAS | Consideran posiciones largas en BTC, ETH y LTC. La variante GAS con distribución de Laplace destacó en varios niveles. |
| 07 · [Zhang, Chan y Nadarajah (2019)](https://doi.org/10.1002/hf2.10032) | Retornos de 1 h y 2 h | 95 y 99 | POT con Pareto generalizada | Analizan la sensibilidad al umbral. Son estimaciones de cola, sin una comparación predictiva fuera de muestra equivalente. |
| 08 · [Ke, Yang y Tan (2022)](https://doi.org/10.1016/j.frl.2022.103086) | Datos diarios | Por verificar | POT dinámico frente a GARCH-EVT | Reportan una ventaja predictiva del POT dinámico en la cola inferior de los rendimientos. No se atribuye a un nivel concreto. |
| 09 · [Roy (2023, en línea)](https://doi.org/10.1177/22785337221148878) | Intradía | Por verificar | ARMA-GARCH-EVT con varias especificaciones | En cuatro criptomonedas, incluido BTC, la t asimétrica resultó favorable frente al filtrado normal y a la EVT incondicional durante 2020–2021. |
| 10 · [D’Innocenzo et al. (2026)](https://doi.org/10.1080/07350015.2026.2619541) | 1 h | 99 | EVT dinámica, GARCH y otros modelos de cola | Tabla 2 del manuscrito de autor. Para BTC/USD, la diferencia de pérdida de VaR frente a GARCH al 99 % no fue significativa al 5 %. |
| 11 · [Gao, Ye y Guo (2022)](https://doi.org/10.1016/j.frl.2022.102826) | Diario | 95 | ES-CAViaR, MS-CAViaR y MS-CAViaR-Bubble | En Bitcoin, la variante con un indicador de burbujas mejoró los pronósticos conjuntos de VaR y ES en su muestra. |
| 12 · [Kwon (2021)](https://doi.org/10.1186/s40854-021-00297-3) | Datos diarios | 95 y 99 | CAViaR con variables explicativas | Estudia factores asociados al VaR y su variación temporal. Es evidencia sobre determinantes y ajuste. |
| 13 · [Chen, Huang y Liang (2024)](https://doi.org/10.1080/13504851.2023.2208824) | Por verificar | Por verificar | GARCH, EGARCH, GJR-GARCH, TGARCH y Realized GARCH | Las innovaciones asimétricas de colas pesadas mejoraron el VaR en su estudio sin mejorar la precisión de la volatilidad. |
| 14 · [Kaya Soylu et al. (2020)](https://doi.org/10.3390/jrfm13060107) | Datos diarios | 95 y 99 | FIGARCH y HYGARCH | La tabla 6 presenta pruebas dentro de muestra. Es un antecedente para estudiar memoria larga. |
| 15 · [Subramoney et al. (2025)](https://doi.org/10.3389/fams.2025.1567626) | Datos diarios | 95 y 99 | FIAPARCH y GAS con memoria larga | En la evaluación de agosto de 2022 a diciembre de 2024 destacó la cobertura de FIAPARCH con distribución hiperbólica generalizada para BTC. |
| 16 · [Prüser (2024)](https://doi.org/10.1515/jtse-2023-0039) | 1 y 10 pasos | 95 y 99 | GARCH, volatilidad estocástica y combinaciones | Compara pérdidas cuantílicas y calibración. Explora innovaciones t, regímenes y combinaciones de modelos en seis criptomonedas. |
| 17 · [Teng, Huang y Shih (2025)](https://doi.org/10.1016/j.frl.2025.108528) | Datos diarios | Por verificar | Volatilidad estocástica con saltos correlacionados | La aplicación a Bitcoin de 2018 a 2024 estudia saltos conjuntos en precios y varianza. |
| 18 · [Kawakami (2023)](https://doi.org/10.1016/j.frl.2023.103843) | 1 día | Cuantiles de rendimiento | Regresión cuantílica con medidas realizadas | La volatilidad realizada rezagada de Bitcoin aporta capacidad predictiva en las colas. No se infiere un resultado al 99 %. |
| 19 · [Raj y Selvaraju (2026)](https://doi.org/10.1016/j.econmod.2026.107615) | Datos intradía y objetivo diario | Por verificar | Realized GARCH con intensidad de saltos | Estudian medidas realizadas y saltos. Las mejoras porcentuales en volatilidad no se trasladan automáticamente al VaR. |
| 20 · [Trucíos y Taylor (2023)](https://doi.org/10.1002/for.2929) | 1 día | 95 | GARCH, GJR, GAS, MSGARCH, CAViaR, EVT y combinaciones | Comparan 95 % y 97,5 %. Excluyen el 99 % por tener 800 días de prueba. Ningún método dominó todas las comparaciones en BTC. |
| 21 · [Trucíos (2019)](https://doi.org/10.1016/j.ijforecast.2019.01.003) | Un paso | Por verificar | Estimación robusta de volatilidad y VaR | Encuentra ventajas al limitar el efecto de observaciones atípicas en el ajuste. Se debe conservar la pérdida observada al evaluar. |
| 22 · [Stavroyiannis (2017, prepublicación)](https://doi.org/10.48550/arXiv.1708.09343) | 10 días | 95 y 99 | Simulación histórica filtrada con GARCH | Aplica el filtrado de volatilidad y la distribución empírica de residuos a BTC, ETH, LTC y XRP. |
| 23 · [Caporale y Zekokh (2019)](https://doi.org/10.1016/j.ribaf.2018.12.009) | Un paso | Por verificar | GARCH asimétricos y de regímenes | Más de mil especificaciones en cuatro criptomonedas. Combinan pruebas de cobertura con conjuntos de confianza para las pérdidas. |

Para facilitar la comprobación de las cifras se pueden consultar las [tablas de Li et al.](https://pure.port.ac.uk/ws/portalfiles/portal/26917731/Re_examining_Bitcoin_volatility.pdf), la [tabla 2 del manuscrito de D’Innocenzo et al.](https://www.berndschwaab.eu/papers/DLSZ2_Sep2025.pdf) y el [estudio de Trucíos y Taylor](https://users.ox.ac.uk/~mast0315/ImprovingCrypto_JF.pdf).

## Fundamentos metodológicos

| Referencia | Método | Aplicación |
| :--- | :--- | :--- |
| 24 · [Engle y Manganelli (2004)](https://doi.org/10.1198/073500104000000370) | CAViaR y prueba de cuantiles dinámicos | Modela el cuantil condicional por recursión y contrasta la predictibilidad de sus excedencias. |
| 25 · [McNeil y Frey (2000)](https://doi.org/10.1016/S0927-5398(00)00012-8) | GARCH-EVT | Filtra la heterocedasticidad y estima la cola de las innovaciones mediante valores extremos. |
| 26 · [Haugom et al. (2016)](https://doi.org/10.1016/j.frl.2015.12.006) | HAR-QREG | Regresión cuantílica con indicadores de volatilidad de distintas escalas para el VaR del día siguiente. |
| 27 · [Taylor (2008)](https://doi.org/10.1093/jjfinec/nbn001) | Expectiles | Estudia el vínculo entre expectiles y cuantiles para estimar VaR y ES. |
| 28 · [Gneiting (2011)](https://doi.org/10.1016/j.ijforecast.2009.12.015) | Evaluación de cuantiles | Fundamenta la elección de una función de pérdida coherente con el cuantil objetivo. |
| 29 · [Giacomini y Komunjer (2005)](https://doi.org/10.1198/073500105000000018) | Contenido informativo de pronósticos | Contraste de abarcamiento de pronósticos cuantílicos y combinación fuera de muestra. |
| 30 · [Diebold y Mariano (1995)](https://doi.org/10.1080/07350015.1995.10524599) | Comparación de precisión predictiva | Compara la media del diferencial de pérdidas considerando la dependencia temporal. |
