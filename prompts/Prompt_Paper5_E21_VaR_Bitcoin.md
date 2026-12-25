# Prompt para Paper 5 · E21 y la calibración de las colas del VaR de Bitcoin

**Estado del documento.** Propuesta de experimento preparada el 25 de diciembre de 2026. La publicación de este prompt no constituye un prerregistro, una ejecución de E21 ni una reserva retroactiva de datos.

## Encargo

Actúa como investigador sénior en econometría financiera, teoría de valores extremos, pronósticos de cuantiles e inferencia para series dependientes. Implementa y audita un solo candidato E21. La meta es determinar si especializar la calibración por nivel de riesgo mejora la precisión frente a E19 y E20, y si la respuesta a excedencias previas añade información al 99 %. Conserva cualquier resultado contrario a esas hipótesis.

Trabaja en [jassan-bit/modelos_econometricos](https://github.com/jassan-bit/modelos_econometricos). Lee el [protocolo maestro](Prompt_Paper5_VaR_Bitcoin_E0_E14.md), el [calendario](../config/design.json), la [inferencia](../docs/infer.md), el [modelo E19](../e19/plan.md), el [diseño de E20](../e20/plan.md), su [código](../e20/model.py), los [parámetros congelados](../e20/freeze.json) y los [resultados de ablación](../e20/results/ablation.csv). Verifica la [versión de referencia](https://github.com/jassan-bit/modelos_econometricos/commit/54e594b8853f35bacf3b9b811ffe30dc50a90942) y sus sumas SHA-256. Si la rama actual cambió, documenta las diferencias antes de ejecutar. Mantén intactos los experimentos anteriores. Guarda lo nuevo en la carpeta e21 del repositorio público. No uses Google Drive ni publiques credenciales.

## 1. Especificación única de E21

Utiliza BTCUSDT al contado de Binance, barras UTC no solapadas de cuatro horas y 48 retornos de cinco minutos por barra. El objetivo es la pérdida de una posición larga en puntos básicos, $L_t=-10^4\log(P_{t+4h}/P_t)$. El pronóstico se emite en el origen $t$ con la información disponible hasta ese instante. Semilla 42.

Hereda por nivel la escala positiva $s_{c,t}$ de E19 y el ajuste Pareto de E20 para $Z_{c,t}=L_t/s_{c,t}$. Lee los parámetros a precisión completa. Quedan fijos los coeficientes de escala, el umbral $u_c$, la proporción de excesos $p_c$, la forma $\xi_c$ y la escala $\beta_c$. Define

$$
D_c=\frac{\beta_c}{\xi_c}\left[\left(\frac{p_c}{1-c}\right)^{\xi_c}-1\right].
$$

Para forma cero utiliza $D_c=\beta_c\log[p_c/(1-c)]$. Comprueba el soporte y la positividad. Aplica estas dos reglas predeterminadas.

| Nivel | Procedimiento | Regla previa a la ordenación |
|---|---|---|
| 95 % | Pareto estática de E20, umbral de orden 0,925 | $q_{95,t}=s_{95,t}(u_{95}+D_{95})$ |
| 99 % | Pareto de E20, umbral de orden 0,875, solo frecuencia | $q_{99,t}=s_{99,t}(u_{99}+D_{99}\exp(x_t))$ |

En el 99 %, después del cierre de la barra, actualiza

$$
x_{t+1}=\operatorname{clip}_{[-0.70,0.70]}\left[2^{-1/6}x_t+0.30\left(\mathbf1\{L_t>q_{99,t}\}-0.01\right)\right].
$$

Usa el indicador de la propia trayectoria del 99 % antes de ordenar. Inicia $x=0$ el 25 de diciembre de 2024 a las 00:00 UTC. Avanza sin reinicios por todas las barras válidas, incluidos los márgenes sin puntuación. La semivida es de 24 horas. Valida la actualización en series sintéticas, incluso en la frontera de la GPD de forma cero. En varios cortes modifica la barra objetivo y elimina el futuro. El pronóstico en el origen y los anteriores deben permanecer inalterados. Se anula exclusivamente la respuesta directa a la gravedad de los excesos. Actualizar el estado tras un cierre forma parte del pronóstico. No reestimes ni busques hiperparámetros adicionales.

Reconstruye los cuantiles desde los precios y las ecuaciones. Compara con las columnas **static_raw_bp** al 95 % y **hits_only_raw_bp** al 99 % del [archivo de controles](../e20/results/controls.parquet). Combina primero ambas columnas originales y ordena solo después el par específico de E21. Guarda las dos versiones, los cruces y su efecto. Exige discrepancia máxima menor que $10^{-8}$ pb, o explica y corrige la causa antes de puntuar.

## 2. Identificación del mecanismo

**Al 95 % se estudia recalibración.** Verifica, antes de ordenar, que $q_{21,95,t}/q_{19,95,t}=(u_{95}+D_{95})/Q_{19,95}\approx0.9943505752$. Es un multiplicador constante de la misma escala. Un menor error en este nivel no demuestra que el predictor capture una señal temporal nueva. Si los pronósticos son colineales, declara el abarcamiento no identificable.

**Al 99 % se estudia la utilidad de la memoria de excedencias.** Compara E21 con la GPD estática del mismo nivel y con $a_c q_{19,c,t}$. Para este último control estima un factor positivo por nivel minimizando la suma de pérdidas pinball en los 2.154 pronósticos de validación de E19 de 2024, con desempate por el menor minimizador. Congélalo antes de la evaluación. Informa el cociente variable entre el VaR de E21 y el de E19, sus cuantiles y su variación temporal. Atribuye los resultados a transformaciones de la misma información de mercado.

Conserva E19, E19 recalibrado, GPD estática, solo frecuencia, solo gravedad y E20 completo. Evalúa los controles por nivel en sus pares originales y verifica si la ordenación cambia la interpretación. Una identidad exacta es un empate estructural, sin estadístico DM ni valor p artificial. Si la varianza del diferencial es degenerada, señala que la prueba no es válida y no declares una victoria.

## 3. Dos etapas con funciones diferentes

### A. Réplica retrospectiva y auditoría

Respeta las fechas del proyecto. Usa el ajuste desde el 29 de enero de 2023, con las exclusiones originales, las seis ventanas expansivas de 2024 y el ajuste final hasta el 24 de diciembre de 2024. Verifica las 3.960 barras de ajuste y los 3.876 residuos elegibles. Audita duplicados, huecos, unidades de tiempo, cierres, continuidad de rezagos, integridad de los ZIP y fechas efectivas de disponibilidad de cada predictor.

Reproduce por separado las tres muestras conocidas.

| Muestra | Orígenes UTC incluidos | N |
|---|---|---:|
| Histórica | 1 ene.–24 dic. 2025 y 1 ene.–24 ago. 2026 | 3.564 |
| Extensión | 1 sep.–30 nov. 2026 | 546 |
| Diciembre | 1–24 dic. 2026 | 144 |

Los valores 10,09478678 pb al 95 % y 3,22189835 pb al 99 % pertenecen a controles de E20 ya examinados. Úsalos como referencias de reproducción de la muestra histórica, sujetas a la verificación de cruces. Calcula todo desde las trayectorias individuales. No emplees esos valores como evidencia independiente de E21.

Reporta los resultados históricos favorables y desfavorables, incluidas las tres ventanas y las comparaciones con los 22 procedimientos previos. No elijas de nuevo la variante, los años, los regímenes ni la familia de pruebas. Una nueva división de fechas ya examinadas sigue siendo retrospectiva.

### B. Confirmación con datos nuevos

Antes de acceder a pérdidas futuras, publica un protocolo fechado, configuración, código, parámetros, versiones, hashes, tamaño de muestra, fecha de inicio y final, tratamiento de faltantes, contrastes y reglas de decisión. Registra el SHA verificable del cierre. Propón el 1 de enero de 2027 a las 00:00 UTC como primer origen **solo si** el cierre y la puesta en operación ocurrieron antes, y esas pérdidas permanecen sin examinar. De lo contrario usa el siguiente inicio de mes UTC estrictamente posterior a ambos hitos. No rellenes retrospectivamente pronósticos como si se hubiesen emitido en vivo.

Mantén los estados durante el intervalo previo al inicio. Separa el registro de predicciones del archivo de resultados. Documenta instante de emisión, disponibilidad real de datos, latencia, versión y sello de integridad antes de incorporar la pérdida de cada barra. Si únicamente puedes hacer una evaluación futura por lotes sobre datos que permanecieron cerrados, identifícala de ese modo. No afirmes que hubo emisión en vivo sin registro verificable.

Fija el calendario antes del inicio. Aplica la misma máscara de calidad a todos, sin imputar retornos ni omitir pérdidas extremas. Exige cierre anterior y 42 rezagos válidos. Si falta un dato necesario para un estado, recupera y valida la fuente oficial antes de continuar la trayectoria. Si no es posible, documenta la ruptura y suspende la declaración confirmatoria afectada. No prolongues el calendario en función de las pérdidas, excedencias o valores p. Una vez iniciado el periodo, no consultes métricas intermedias para tomar decisiones. Permite únicamente auditorías operativas de integridad.

## 4. Potencia antes de cerrar el diseño

Trabaja solo con los datos históricos ya disponibles. Evalúa 52, 104, 156, 208 y 260 semanas completas a seis barras diarias. Para cada duración muestra orígenes, eventos esperados al 1 % y 5 %, potencia marginal y conjunta, y mejora mínima detectable al 80 %. Informa por separado la incertidumbre en la frecuencia de excedencias.

Realiza al menos 5.000 simulaciones por escenario, semilla 42. Remuestrea en bloques conjuntos el vector temporal de los cuatro diferenciales principales, manteniendo dependencia entre modelos, niveles y fechas. Conserva la estructura de los tramos y huecos. Centra bajo la hipótesis nula para evaluar tamaño empírico. Simula alternativas con el 50 % y el 100 % de la ventaja histórica de E21 sobre el mejor de E19 y E20 por nivel en los 3.564 orígenes, además de reducciones relativas de 0,25 %, 0,5 % y 1 % frente a esa misma referencia. Fija las dos medias históricas de los rivales y deriva ambos diferenciales a partir de una única media hipotética de E21 por nivel. Mantén las desviaciones emparejadas remuestreadas. Si la ventaja histórica frente al mejor rival es nula o negativa, indícalo sin invertir su signo. Repite la prueba y Holm dentro de cada réplica. Reporta incertidumbre Monte Carlo y sensibilidad a los bloques.

Como regla propuesta, elige el menor horizonte que alcance potencia conjunta estimada del 80 % en el escenario del 50 % de la ventaja histórica frente al mejor rival por nivel. Si ninguno resulta suficiente, informa explícitamente la insuficiencia, fija 260 semanas como máximo de observación y reporta el efecto detectable. Cuando ni siquiera ese horizonte resulte viable, deja documentado el límite operativo y la potencia que permite. No prometas potencia ni amplíes hasta lograr significancia. Los escenarios son condicionales a datos seleccionados. Advierte que una diferencia de apenas 0,005 % al 95 % frente a E19 puede limitar la hipótesis conjunta.

## 5. Contrastes y criterio de éxito

Usa $S_{m,c,t}=(L_t-q_{m,c,t})(c-\mathbf1\{L_t<q_{m,c,t}\})$ en pb. Define $d_{j,c,t}=S_{j,c,t}-S_{21,c,t}$ y la mejora relativa como $100(1-\bar S_{21,c}/\bar S_{j,c})$. Ordena por las medias sin redondear.

| Familia | Comparaciones | Decisión |
|---|---|---|
| Primaria | E21 frente a E19 y E20 en los dos niveles | Cuatro contrastes unilaterales, Holm al 5 % en conjunto |
| Mecanismo al 99 % | E21 frente a GPD estática y E19 recalibrado | Dos contrastes con Holm al 5 %, separados de la familia primaria |
| Secundaria | E21 frente a E18, E17 y E16-EQ en ambos niveles | Seis contrastes con Holm y sensibilidad sobre los cuatro distintos |

Para cada par contrasta $H_0:E[d]\le0$ frente a $H_1:E[d]>0$ mediante Diebold–Mariano con HAC Bartlett a 41 rezagos de calendario. Verifica supuestos, dependencia y degeneración. Añade versiones bilaterales como sensibilidad. Presenta estadístico, p original, p ajustado y diferencias absolutas y porcentuales. Calcula IC puntuales del 95 % mediante 4.999 réplicas emparejadas de bloques de 42 barras, con sensibilidades de 18 y 84. Documenta que E18 replica a E17 al 95 % y a E16-EQ al 99 %. Asigna un resultado no rechazado a las hipótesis estructuralmente empatadas al contabilizar el tamaño de la familia. No reduzcas el número de contrastes de la familia principal. No sumes éxitos entre familias o ventanas.

- **Superioridad conjunta frente a E19 y E20** exige cuatro ganancias positivas y cuatro valores p ajustados como máximo de 0,05 en la muestra nueva. Si solo se cumplen dos del mismo nivel, limita la conclusión a ese nivel.
- **Valor dinámico adicional al 99 %** requiere superar los dos controles de mecanismo con el ajuste previsto. Comprueba que la mejora persista antes de ordenar. Si solo aparece después, atribúyela a la corrección de cruces. Examina el abarcamiento de Giacomini–Komunjer como diagnóstico separado si hay identificación y se satisfacen los supuestos.
- **Precisión numérica** se reconoce con una pérdida media menor, incluso cuando la inferencia es inconclusa. Las muestras conocidas solo admiten conclusiones exploratorias.
- **Relevancia práctica** se discute con la diferencia absoluta, su intervalo y la referencia descriptiva de 0,10 pb del proyecto. No traduzcas una ganancia en pérdida pinball a rentabilidad, ahorro de capital o utilidad sin una función económica explícita.

## 6. Cobertura y estabilidad

Informa VaR medio, excedencias observadas y esperadas, tasa, error respecto al objetivo, Kupiec, independencia y cobertura condicional de Christoffersen, DQ con cuatro rezagos, QSS frente a E0 y conjunto de confianza de modelos. Reporta limitaciones de inferencia con pocos eventos. Separa el análisis por año y por regímenes de volatilidad usando los cortes congelados de E17.

Para evaluar si el pronóstico se acerca a la tasa nominal, registra las excedencias comunes y discordantes de E21 con cada referente. Calcula la diferencia de tasas y la reducción de error absoluto de cobertura. Usa remuestreo emparejado por bloques para la diferencia de tasas. Define la mejora como el error absoluto del referente menos el de E21 respecto a la tasa objetivo. Para el error absoluto construye una región conjunta de confianza para las tasas y proyecta sus límites, con cautela cerca de la tasa nominal. Usa bandas simultáneas del 95 % para las seis tasas de los tres procedimientos en los dos niveles, con el máximo de las desviaciones estandarizadas en cada réplica. Si la escasez de eventos impide estimar la incertidumbre, deja la conclusión indeterminada. Declara una mejora comparativa de cobertura únicamente con incertidumbre favorable y control de multiplicidad para los cuatro pares. Un valor p de Kupiec mayor que 0,05 no prueba calibración. Una tasa menor puede deberse a un VaR excesivamente alto.

## 7. Entregables y cierre

Guarda el protocolo, la simulación de potencia, código, registros de ajuste y estados, datos redistribuibles o descargadores, pronósticos, pruebas sintéticas de causalidad, auditoría independiente y cuaderno de Colab. Exporta gráficas pastel en PDF vectorial y PNG. Genera tablas de clasificación por nivel, contrastes, cobertura, ablación, regímenes, potencia y disponibilidad. Verifica las cifras a partir de los pronósticos guardados y compara la réplica desde un clon limpio. Proporciona enlaces públicos a los archivos y commits comprobados.

**Ejecuta en este orden.** Primero audita y reproduce las tres muestras históricas. Después calcula potencia, fija las hipótesis y prepara el protocolo prospectivo. Si los datos nuevos aún no existen, entrega el análisis retrospectivo, el código de registro y el calendario previsto. Identifica la confirmación como pendiente. No inventes observaciones futuras, resultados, referencias, automatizaciones activas ni victorias. Cierra con una respuesta separada para precisión, calibración, utilidad de la dinámica al 99 % y limitaciones.
