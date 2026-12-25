# E21 — calibración específica por nivel del VaR BTCUSDT 4 h

**Estado, 25 de diciembre de 2026:** réplica retrospectiva desde barras archivadas de E19, no validación prospectiva. Arquitectura sin reajuste: 95 % GPD estática; 99 % GPD con memoria de frecuencia y semivida 6 barras, intensidad 0.30, sin gravedad. El estado se inicia el 25/12/2024 00:00 UTC y avanza por todas las barras, incluidas las no puntuadas. Se combina el par crudo y se ordena posteriormente.

Referencias: protocolo maestro `prompts/Prompt_Paper5_E21_VaR_Bitcoin.md`, commit E20 54e594b8853f35bacf3b9b811ffe30dc50a90942 y entrada cc61834e9ae4f56a59f213c8cb4738940c689b1e. Comparación: solo el prompt E21, su entrada en el manifiesto y model.py/run.py se añadieron después del commit E20. Ningún resultado de E0–E20 fue sobrescrito. 41 archivos del manifiesto recuperados y verificados por SHA-256; no es una verificación de todos los archivos del repositorio.

## Reproducción
Desde la raíz de un clon, instalar dependencias compatibles (numpy, pandas, scipy, pyarrow, statsmodels, matplotlib y requirements.txt). No se necesitan GPU ni Drive.
```bash
python -m e21.model
python -m e21.run
python -m e21.analyze
python -m e21.audit
python -m e21.power
python -m e21.plot
```
La ruta por defecto usa el archivo de desarrollo y tres archivos de barras de cuatro horas archivados. La opción --from-prices reutiliza la reconstrucción de E19 y requiere red hacia Binance y todos los ZIP fijados. No pudo ejecutarse en esta sesión. El resultado no es una auditoría independiente de los precios originales de cinco minutos.

### Reconstrucción de trayectorias
3.960 barras de ajuste, 3.876 residuos elegibles por nivel, 291 y 485 excesos POT. Parámetros E19 y E20 coinciden; se verificaron umbrales, soporte, deltas y se reestimó la GPD en el conjunto de ajuste únicamente como comprobación (no se usaron los nuevos ajustes para emitir pronósticos). 4.380 barras posteriores al ajuste, incluyendo márgenes. 4.254 puntuadas, 8.508 cuantiles. Error máximo de control 2.2737367544323206e-13 pb; nueve pruebas de prefijo con cambio cero; prueba sintética aprobada. E21/ E19 al 95 % antes de ordenar es 0.9943505751982 constante, por lo que el abarcamiento no es identificable y no hay nueva dinámica.

### Resultados descriptivos
| Muestra | N | Nivel | Pinball E21 | Rango de 23 |
|---|---:|---:|---:|---:|
| Histórica | 3564 | 95% | 10.09478678 | 1 |
| Histórica | 3564 | 99% | 3.22189835 | 1 |
| Extensión | 546 | 95% | 9.93666326 | 1 |
| Extensión | 546 | 99% | 3.60864734 | 4 |
| Diciembre | 144 | 95% | 27.89440419 | 22 |
| Diciembre | 144 | 99% | 8.90012929 | 20 |

El ranking incorpora las medias originales de E0–E20 publicadas en e20/results/ranking.csv; se verificaron las medias de E18–E20 contra sus trayectorias. No se pudo recuperar el panel completo E17 (archivos figuraban con tamaño 0 en el conector); por ello no se recalculó un MCS de 23 procedimientos. E16-EQ al 95 % de diciembre también está ausente; el contraste secundario de esa muestra es incompleto y no se aplica Holm parcial. Histórica y extensión sí incluyen seis contrastes secundarios y sensibilidad de cuatro contrastes distintos.

### Inferencia primaria (histórica)
| Rival | c | Ganancia pb | Ganancia % | p unilateral | Holm | IC95% puntual pb (bloque 42) |
|---|---:|---:|---:|---:|---:|---|
| E19 | .95 | .000518 | .005135 | .429343 | .567840 | [-.005350, .006119] |
| E19 | .99 | .018943 | .584497 | .283920 | .567840 | [-.035433, .093654] |
| E20 | .95 | .024745 | .244530 | .024217 | .072652 | [-.000225, .048540] |
| E20 | .99 | .041502 | 1.271731 | .017056 | .068223 | [.004204, .080798] |

Cero de cuatro contrastes primarios significativos tras Holm, en las tres muestras. Los IC puntuales no son simultáneos. Ninguna de las cuatro ganancias históricas supera la referencia descriptiva de 0.10 pb. Los secundarios históricos al 95 % favorecen E21 frente a E18/E17 y E16-EQ tras Holm; al 99 % no. El hallazgo no equivale a superioridad frente a E19, ni es confirmatorio.

### Mecanismo al 99 %
En la muestra histórica, mejora 0.188258 % respecto a GPD estática y 0.759502 % respecto a E19 recalibrado (factor de 2024: 0.9894563906691497). Ambos Holm p=0.506484, antes y después de ordenar. No se establece valor dinámico incremental. La transformación no introduce información externa. Al 95 %, factor de recalibración E19 en validación 1.0838334755698562; E21 equivale a un multiplicador fijo de E19.
En diciembre el E21 pierde contra E20 en ambos niveles. Cobertura E21 histórica: 181/3564 (5.0786 %) y 42/3564 (1.1785 %); en diciembre, 19/144 y 4/144. Las bandas simultáneas no demuestran mejora comparativa de cobertura. No confundir p de Kupiec no significativo con prueba de calibración.

### Potencia condicional
5.000 réplicas por horizonte y longitud de bloque; 42, 18 y 84 barras. Se muestrean conjuntamente bloques completos dentro de tramos históricos sin atravesar huecos; los horizontes simulados son calendarios futuros completos. Esta elección evita tratar el hueco histórico como adyacencia y supone disponibilidad futura de todas las barras. Se centra el diferencial bajo nula global; en alternativas se preservan medias rivales y una única media hipotética E21 por nivel. Se recalcula HAC y Holm por réplica. No equivale a potencia real ante cambios de régimen. Para potencia cero observada en 5.000 réplicas, el límite binomial unilateral 95 % es aproximadamente 0.06 %; no implica probabilidad exactamente cero. Para el horizonte 260 semanas, bloque 42: 0/5000 en mitad de ventaja histórica, 5/5000 con ventaja completa, 2764/5000 con mejora común 1 %. MDE común conjunta al 80 %: 1.2872 % (sensibilidades: 1.2446 % y 1.2717 %). Nulo global: 3.56 % de réplicas con al menos un rechazo y 0 % con cuatro. La potencia conjunta prevista no llega al 80 % para la mitad de ventaja histórica aun a cinco años. No se recomienda extender automáticamente hasta obtener significancia. Los eventos esperados son tasas nominales por N, no garantías; la dependencia hace que la incertidumbre binomial ideal sea solo ilustrativa.

### Decisión científica
E21 es el mejor candidato descriptivo histórico por pérdida pinball; E19 permanece como referencia principal. E21 no supera estadísticamente E19/E20, ni la GPD estática y el control recalibrado al 99 %. No afirmar que las colas óptimas sean dinámicas a distinto nivel ni iniciar E22 seleccionando resultados del test. Las muestras ya inspeccionadas son retrospectivas. El protocolo prospectivo es borrador condicionado a cierre y puesta en operación; **no existe emisión en vivo ni prerregistro confirmado**.

### Archivos y limitaciones
- results/forecasts.parquet, states.parquet, audit.csv, verification.json
- results/pairs.csv e inference.csv: diferencias, DM, Holm, intervalos de 4999 réplicas (18/42/84 barras).
- results/ranking.csv, ablation.csv, coverage.csv, coverage_comparisons.csv, subgroups.csv, ratios.csv
- results/power.csv: escenarios, potencia marginal/conjunta, error tipo I, MDE, incertidumbre Monte Carlo.
- figures/: PDF vectorial y PNG pastel.
- Falta ejecutar desde los ZIP originales, recuperar panel E17 completo para MCS y completar diciembre E16-EQ, contrastar el abarcamiento al 99 % si identificable, y una réplica desde un clon limpio con dependencias congeladas. El análisis se basa en archivos originales transferidos y verificados, no en una ejecución de todos los modelos previos. No se consultaron nuevas pérdidas.
