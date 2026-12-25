# Paper 5 · Pronóstico econométrico del VaR de Bitcoin al 95 % y al 99 %

Actúa como investigador en econometría financiera, estadística de extremos y evaluación de pronósticos. Diseña, implementa, ejecuta y audita un estudio reproducible de Bitcoin. Escribe en español los informes técnicos y conserva los identificadores E0–E14 en todo el código, los pronósticos y las tablas.

Trabaja en [jassan-bit/modelos_econometricos](https://github.com/jassan-bit/modelos_econometricos). Lee primero el README, el catálogo y la bibliografía de la carpeta literatura. Comprueba las fuentes originales, enlaza sus DOI y distingue las especificaciones publicadas de las adaptaciones propias. Construye datos, modelos y resultados desde cero. Prescinde de pronósticos y artefactos de otros proyectos del autor.

## 1. Preguntas y alcance

1. ¿Qué procedimiento estima con menor pérdida cuantílica el VaR de una posición larga en Bitcoin al 95 % y al 99 %?
2. ¿Qué aportan la asimetría, la memoria larga, los cambios de régimen, los cuantiles dinámicos, las colas extremas y las medidas realizadas frente a una referencia GARCH(1,1)-t?
3. ¿Puede un único procedimiento de combinación E15 mejorar frente a diez rivales previamente definidos y mantener una cobertura adecuada?

El estudio tiene dos fases. Primero estima y valida los quince procedimientos E0–E14. Después construye E15 a partir de pronósticos históricos de validación. Mantén cerrada la prueba final hasta congelar los dieciséis procedimientos. No selecciones el retador después de ver la clasificación de prueba.

## 2. Objetivo y datos

Como diseño inicial configurable, usa BTCUSDT al contado de Binance y barras de cuatro horas no solapadas, con cierres en 00, 04, 08, 12, 16 y 20 UTC. Obtén velas de cinco minutos de una fuente oficial para construir las barras y las medidas realizadas, o coteja las barras de cuatro horas con la misma fuente. Registra el mercado, la procedencia, las unidades de las marcas de tiempo y la fecha exacta de descarga. Trabaja solo con intervalos completos y cerrados.

Para el precio de cierre P_t observable en t, define la pérdida logarítmica de las cuatro horas siguientes en puntos básicos mediante

$$
L_{t,4h}=-10^4\log(P_{t+4h}/P_t),\qquad
v_{c,t}=Q_c(L_{t,4h}\mid\mathcal F_t),\quad c\in\{0.95,0.99\}.
$$

La excedencia es el evento $L_{t,4h}>v_{c,t}$. Sus frecuencias nominales son 5 % y 1 %. Para un modelo de rendimientos en puntos básicos con media y escala condicionales, calcula $v_{c,t}=-\mu_t-\sigma_t F^{-1}_{Z,t}(1-c)$. Estandariza las innovaciones t si la escala representa la desviación estándar. Deja explícita la convención de signos para cada implementación.

- Audita duplicados, huecos, cambios de unidad temporal, precios inválidos y disponibilidad intradía. Evita rellenar artificialmente rendimientos extremos o intervalos incompletos. Registra una máscara de elegibilidad antes de ajustar modelos.
- Para E13 y E14 calcula la varianza realizada sumando los cuadrados de los 48 retornos de cinco minutos de cada barra completa, usando el cierre anterior al inicio de la barra. Comprueba que ninguna medida incluya observaciones posteriores a la emisión.
- Registra los conjuntos de información. E13 y E14 usan una frecuencia adicional. Incluye un control que permita distinguir el efecto de los datos intradía del efecto del estimador.
- Antes de consultar resultados, fija el último mes completo y el calendario en un archivo de configuración. Usa como propuesta los últimos 24 meses completos como prueba, los 12 anteriores como validación móvil y toda la historia previa apta para estimación. Si la historia es insuficiente, documenta un ajuste basado en disponibilidad y tamaño de muestra antes de comparar pérdidas. Informa fechas, número de orígenes y excedencias esperadas por nivel. Si el periodo ya se usó para tomar decisiones de diseño, etiqueta la evidencia histórica como exploratoria.

## 3. Quince procedimientos obligatorios

| ID | Procedimiento | Especificación que debes implementar y comprobar |
|:---|:---|:---|
| E0 | GARCH(1,1)-t | Referencia con t estandarizada, grados de libertad estimados y varianza positiva. |
| E1 | Historical Simulation | Cuantil empírico móvil de la pérdida realizada. Fija ventana e interpolación. |
| E2 | AEWMA-t | Varianza exponencial con respuesta asimétrica y cuantiles t. Documenta parámetros de decaimiento y asimetría. |
| E3 | GJR-GARCH-t | Término adicional para choques negativos. Conserva la distribución de E0. |
| E4 | EGARCH-t | Modela la logvarianza con la magnitud y el signo de la innovación. |
| E5 | FIAPARCH | Memoria fraccionaria, potencia y asimetría. Documenta ley de innovaciones, truncamiento e inicialización. |
| E6 | MS-GARCH-t | Empieza con dos regímenes. Usa probabilidades predictivas obtenidas por filtrado y calcula el cuantil de la mezcla invirtiendo su distribución. Evita promediar los cuantiles de los estados. |
| E7 | GAS-t | Actualiza la escala mediante el gradiente de la log-verosimilitud t. Especifica enlace, escalamiento y restricciones. |
| E8 | CAViaR-SAV | Ajusta directamente cada cuantil mediante su rezago y el retorno absoluto anterior. |
| E9 | CAViaR-AS | Estima pendientes distintas para alzas y caídas. Mantén comparable el ajuste con E8. |
| E10 | GARCH-EVT | Usa el filtro de escala de E0 y una Pareto generalizada para los excesos de pérdidas estandarizadas. Devuelve el cuantil a puntos básicos. |
| E11 | Dynamic POT | Implementa una especificación publicada de excedencias con dinámica temporal explícita. Detalla qué parámetros varían y cómo se actualizan. |
| E12 | CAViaR-EVT | Ajusta un cuantil intermedio dinámico y extrapola la cola de los excesos con el procedimiento documentado en la literatura. |
| E13 | Realized GARCH | Vincula varianza condicional y medida realizada mediante una ecuación de medición. Especifica la distribución predictiva para obtener el VaR. |
| E14 | HAR-QREG | Regresión cuantílica con medidas realizadas en varias escalas. Como propuesta inicial usa 1, 6 y 42 barras cerradas, equivalentes a 4 horas, 1 día y 1 semana. |

Los diez comparadores principales propuestos para E15 son **E0, E1, E2, E3, E4, E6, E7, E8, E9 y E10**. Cubren métodos históricos, modelos de escala, regímenes, actualización por puntuación, cuantiles directos y extremos, con información de barras de cuatro horas. Los cinco adicionales son **E5, E11, E12, E13 y E14**. Inclúyelos en ambas clasificaciones y conserva la distinción sin cambiar su papel según los resultados.

Para E10–E12 el umbral de pérdidas debe quedar por debajo del cuantil a extrapolar. Para estudiar ambos niveles con un umbral común, considera únicamente probabilidades de exceso superiores al 5 %. Evalúa estabilidad del parámetro de forma, soporte, sensibilidad al umbral y número de excesos efectivos en entrenamiento y validación. Fija de antemano las condiciones de ajuste válido.

## 4. Validación y reproducibilidad

- Genera pronósticos de validación avanzando cronológicamente. Para cada origen solo usa objetivos ya realizados. Separa ventanas de ajuste y predicción, purga etiquetas que crucen los límites y conserva suficiente historia para los rezagos.
- Define ventanas, frecuencia de reestimación, ecuación de media, inicializaciones, límites de parámetros, presupuesto de búsqueda y tratamiento de fallos antes de la prueba. Distingue actualización del estado, reestimación de parámetros y selección de hiperparámetros. La prueba solo admite las actualizaciones causales predefinidas.
- Usa semilla 42 cuando haya aleatoriedad. Registra versiones, convergencia, intentos y tiempos. Valida las ecuaciones con datos sintéticos antes de usar datos reales. Comprueba causalidad truncando la serie en varios orígenes y verificando que los pronósticos históricos coincidan.
- Usa el mismo calendario de evaluación para todos los modelos. Reporta fallos, fechas omitidas y cobertura operativa por modelo. Si falta una implementación exacta, indícalo y sigue con las demás. No cambies una familia por otra bajo su mismo ID. Un rival ausente impide declarar que se superó a todo el grupo.
- Verifica que el VaR al 99 % sea al menos el del 95 %. Predefine una regla común de ordenación ante cruces. Conserva pronósticos originales y corregidos, y reporta la tasa de cruces.

## 5. Construcción de un único retador E15

Propongo una combinación convexa de E0, E3, E6, E9 y E10. La hipótesis es que persistencia, asimetría, cambios de régimen, cuantiles directos y extremos pueden producir errores complementarios. Esta es una hipótesis que debe contrastarse.

$$
\widehat v_{15,c,t}=\sum_{j\in\{0,3,6,9,10\}}w_{j,c}\widehat v_{j,c,t},
\qquad w_{j,c}\geq 0,\qquad\sum_jw_{j,c}=1.
$$

Para cada nivel estima los pesos minimizando la pérdida cuantílica media sobre predicciones históricas de validación fuera de muestra. Si regularizas hacia pesos iguales, elige la penalización mediante particiones temporales internas de la validación. Predetermina la solución en caso de empate. Congela los pesos antes de la prueba. Reporta el peso de cada componente por nivel, su estabilidad y el efecto de la regla de ordenación.

Como controles auxiliares calcula la combinación equiponderada y el mejor modelo individual seleccionado solo en validación. Haz ablaciones retirando un componente cada vez y reestimando los pesos únicamente sobre validación. Mantenlas separadas del contraste principal. Esta combinación es una propuesta de evaluación cuya originalidad debe verificarse en literatura primaria.

## 6. Evaluación

La métrica principal es la pérdida cuantílica media en puntos básicos. Para $u=L_{t,4h}-\widehat v_{j,c,t}$ aplica

$$
\rho_c(u)=u\left(c-\mathbf 1_{\{u<0\}}\right),\qquad
\overline S_{j,c}=N^{-1}\sum_t\rho_c(u_{j,c,t}).
$$

La mejora porcentual de A frente a B es $100(1-\overline S_{A,c}/\overline S_{B,c})$. Un valor positivo favorece a A. Calcula por separado los resultados al 95 % y al 99 % y ordena por pérdida sin redondear.

1. Informa media del VaR, tasa y número de excedencias observadas y esperadas, cobertura de Kupiec, independencia y cobertura condicional de Christoffersen y prueba de cuantiles dinámicos DQ. Advierte cuando la escasez de episodios limite la inferencia. Una frecuencia de excedencias baja puede reflejar sobreestimación del riesgo.
2. Define $d_{j,c,t}=\rho_c(u_{j,c,t})-\rho_c(u_{15,c,t})$. Estima la ganancia media emparejada y un intervalo de confianza al 95 % por bloques temporales. Fija la longitud de bloque usando validación y reporta sensibilidad. Usa métodos de inferencia compatibles con la dependencia y el esquema de estimación, justificando la validez de Diebold–Mariano con HAC o de una alternativa apropiada si hay anidamiento o degeneración.
3. Para los diez rivales principales contrasta $H_0:E[d_{j,c,t}]\leq0$ frente a $H_1:E[d_{j,c,t}]>0$. Corrige con Holm al 5 % los 20 contrastes predefinidos en una sola familia. Presenta resultados favorables, adversos o inconclusos. Afirma superioridad frente a los diez en ambos niveles únicamente con 20 ganancias positivas y los 20 contrastes ajustados favorables. Reporta por separado los resultados ante los otros cinco rivales y los fallos de calibración.
4. Para investigar aporte incremental sobre E0, compara una regresión cuantílica de recalibración de E0 con la misma regresión ampliada por el pronóstico de cada E1–E14. Estima ambas en validación y evalúalas en prueba. Considera el contraste de abarcamiento de Giacomini y Komunjer bajo sus supuestos. Trata estos 28 contrastes como una familia separada y corrige la multiplicidad. Distingue el valor de transformar los mismos datos del aporte de información intradía adicional.
5. Reporta los resultados por subperiodos predefinidos y el conjunto de confianza de modelos como análisis complementario cuando sea viable. No reoptimices tras consultar la prueba final. Si el retador pierde, conserva ese resultado.

## 7. Entregables y cierre

- Guarda en GitHub el protocolo fechado antes de evaluar, el código reproducible, el entorno, las pruebas, un cuaderno ejecutable en Colab y las instrucciones para replicar desde cero. Evita dependencias de Drive. El repositorio es público. Excluye secretos y datos que no se puedan redistribuir. Si hay restricciones, conserva los scripts de descarga, los metadatos y las sumas de verificación.
- Guarda pronósticos por origen con fecha UTC de emisión, fecha objetivo, modelo, nivel, pérdida realizada, VaR, pérdida cuantílica, indicador de excedencia, partición y estado de ajuste. Registra las configuraciones, pesos y fallos.
- Genera dos tablas completas de clasificación y una tabla de los 20 contrastes principales con diferencias, intervalos y valores p originales y ajustados. Incluye una tabla independiente de aporte incremental sobre E0.
- Produce figuras de pérdidas y VaR con excedencias, cobertura, ganancias acumuladas y pesos de E15. Usa una paleta pastel legible y exporta en PDF vectorial y PNG.
- Recalcula las tablas a partir de los pronósticos guardados y verifica conteos, unidades, alineación temporal y reglas de decisión. Devuelve enlaces reales a los archivos y al commit verificado, junto con una conclusión científica en español.

Empieza por auditar el repositorio y la disponibilidad de datos. Deja el protocolo documentado antes de ejecutar la comparación, continúa por etapas y verifica los entregables. No inventes métricas, ganadores, referencias, ejecuciones ni enlaces.
