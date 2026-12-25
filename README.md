# Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value

**Paper 5 · Pronóstico del VaR intradía de Bitcoin (4 h).** Título aprobado el 25 de diciembre de 2026. No implica superioridad demostrada.

## E22.1 · Estimación sobre desarrollo (2024)

[Informe y resultados](e22_1/README.md) · [Tabla de pérdidas](e22_1/summary.csv) · [Selección y potencia](e22_1/REPORT.md) · [Plan previo](e22_1/PLAN.md)

A10 (frecuencia dinámica, magnitud estática) seleccionado en ambas escalas. En el desarrollo de 2024, pinball 11.911318 y 3.756893 frente a E19 11.986230 y 3.767955. A11 coincide exactamente con A10 porque el ajuste eligió eta de magnitud cero. Las bandas descriptivas incluyen cero y no hay superioridad confirmada. No se usaron los datos de prueba 2025–2026 en esta estimación. El plan fue guardado antes de ajustar, sin congelar el futuro experimento confirmatorio.

## Brecha científica y E22 — diseño sin entrenamiento

[Auditoría y revisión previa](paper5_research_gap/README.md) · [Validación dirigida y diseño E22](e22_design/README.md) · [Protocolo candidato](e22_design/PROTOCOL.md) · [Potencia exploratoria con controles archivados](e22_design/power_proxy.csv)

Los antecedentes E0–E21 se conservan como resultados históricos. La fase E22.1 de estimación en desarrollo se documenta arriba; E22 aún no ha sido evaluado prospectivamente.


[**Informe en PDF**](docs/Paper5_VaR_Bitcoin.pdf) · [Informe completo](docs/resultados.md) · [Métodos y ecuaciones](docs/T03_models.md) · [Calendario](audit/T02_partitions.csv) · [Cuaderno](Paper5.ipynb) · [Abrir en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/Paper5.ipynb)

## Extensión E20 · Valores extremos y calibración dinámica de la cola

[Resultados de E20](e20/README.md) · [Suplemento PDF](e20/E20.pdf) · [Ocho contrastes](e20/results/pairs.csv) · [Cuaderno](e20/E20.ipynb)

E20 quedó segundo entre 22 procedimientos en ambos niveles. Superó significativamente a E18, E17 y E16-EQ al 95 %. E19 conservó la menor pérdida en ambos niveles. Al 99 % E20 redujo las excedencias de 49 a 42 frente a E19, con 35,64 esperadas. Ninguna de las cuatro comparaciones de precisión al 99 % resultó significativa tras Holm. La evaluación es retrospectiva.

## Extensión E19 · Estacionalidad y riesgo intradía

[Resultados de E19](e19/README.md) · [Suplemento PDF](e19/E19.pdf) · [Seis contrastes](e19/results/pairs.csv) · [Cuaderno](e19/E19.ipynb)

En el calendario original, E19 obtuvo la pérdida más baja de los 21 procedimientos en los dos niveles. Al 95 % superó a E18, E17 y E16-EQ tras Holm. Al 99 % las mejoras no fueron significativas y se registraron 49 excedencias frente a 35,64 esperadas. En los dos periodos posteriores no se verificó superioridad. El estudio es retrospectivo.

## Extensión E18 · Un procedimiento para cada nivel de VaR

[Pruebas de significación](e18/significancia/README.md) · [Resultados de E18](e18/README.md) · [Suplemento PDF](e18/E18.pdf) · [Comparación con los 19 rivales](e18/results/comparison.png) · [Cuaderno](e18/E18.ipynb)

E18 usa E17 al 95 % y E16-EQ al 99 %. Comparte el primer puesto con su fuente en cada nivel del calendario original. Al promediar ambas pérdidas quedó primero en ese calendario, quinto en septiembre–noviembre y décimo del 1 al 24 de diciembre de 2026. La selección es retrospectiva. Las ventajas sobre sus dos componentes en la puntuación conjunta no fueron significativas tras Holm.

## Extensión E17 · Pesos por régimen de volatilidad

[Resultados E17](e17/README.md) · [Suplemento PDF](e17/E17.pdf) · [Contrastes frente a E16-EQ](e17/results/vs_E16_EQ.csv) · [Cuaderno](e17/E17.ipynb)

E17 ocupó el primer puesto al 95 % en el calendario original y al 99 % en septiembre–noviembre de 2026. Mejoró numéricamente frente a E16-EQ en cuatro de las seis comparaciones, sin diferencias significativas tras Holm. Del 1 al 24 de diciembre, ambos modelos registraron 18 excedencias en 144 pronósticos al 95 %, una frecuencia del 12,5 %.

## Extensión E16

[Resultados de E16 y E16-EQ](e16/README.md) · [Suplemento PDF](e16/E16.pdf) · [Cuaderno de reproducción](e16/E16.ipynb)

El promedio de HAR-QREG, Realized GARCH y CAViaR-AS obtuvo el primer puesto al 99 % en la muestra original. La diferencia frente a Realized GARCH fue del 0,073 % y no resultó estadísticamente significativa. En la reserva de septiembre–noviembre de 2026 ambas variantes fueron primeras al 95 % y quintas al 99 %, cada una frente a E0–E15. El estudio base y sus conclusiones se conservan a continuación.

## Estudio original E0–E15

Se comparan quince modelos econométricos y una combinación convexa para una posición larga en BTCUSDT al contado en Binance. El horizonte es de cuatro horas sin solapamiento. La evaluación usa los mismos 3.564 orígenes por modelo y nivel. Las filas de las clasificaciones se ordenan antes de redondear. Se informa la pérdida cuantílica media en puntos básicos (pb). Menor es mejor.

| Nivel | Primer puesto en prueba | Pérdida | Mejora frente a GARCH-t | Excedencias | Puesto de E15 |
|---|---|---:|---:|---:|---:|
| [95 %](tables/T05_rank95.csv) | E14 · HAR-QREG | 10,93864 pb | 2,968 % | 190 de 3.564 | 4 |
| [99 %](tables/T06_rank99.csv) | E13 · Realized GARCH | 3,36261 pb | 6,759 % | 34 de 3.564 | 4 |

**La combinación E15 no demostró superioridad conjunta.** Mejoró en 18 de 20 comparaciones, con dos resultados significativos después de Holm. Los ganadores de cada nivel mantuvieron su primer puesto en los dos periodos. Sus diferencias frente a E0 no alcanzaron significancia tras el ajuste de los 120 pares por nivel.

**Aporte incremental.** Al incluir el pronóstico de CAViaR-AS (E9), Dynamic POT (E11) o CAViaR-EVT (E12) en una recalibración de GARCH-t, disminuyó significativamente la pérdida al 95 %. Al 99 % ninguna ampliación superó la corrección de 28 contrastes. La [tabla incremental](tables/T09_incremental.csv) compara regresiones ajustadas en validación. La [tabla de clasificación](tables/T05_rank95.csv) compara directamente los modelos originales.

![Pronóstico de E15 y pérdidas observadas](figures/F1_var.png)

## Calendario y trazabilidad

| Fase | Fechas de origen UTC | Días | Barras |
|---|---|---:|---:|
| Validación de seis bloques bimestrales | 1 ene – 24 dic 2024 | 359 | 2.154 |
| Ajuste final, incluye validación | 29 ene 2023 – 24 dic 2024, con exclusión documentada | 660 | 3.960 |
| Prueba de 2025 | 1 ene – 24 dic 2025 | 358 | 2.148 |
| Prueba de 2026 | 1 ene – 24 ago 2026 | 236 | 1.416 |

Por solicitud del investigador se conservaron las fechas del proyecto de aprendizaje automático en lugar de los 24 meses propuestos inicialmente. Seis ventanas de cuatro horas corresponden a un día de origen. El [cotejo de fechas](audit/calendar_alignment.csv) registra la igualdad de los seis bloques de ajuste y validación, y de los intervalos de prueba. Solo se compartió el calendario. El proyecto reconstruye sus datos y estimadores a partir de los archivos públicos de [Binance](https://github.com/binance/binance-public-data). La primera barra se emite a las 00 UTC y la última a las 20 UTC.

1. [Protocolo maestro](prompts/Prompt_Paper5_VaR_Bitcoin_E0_E14.md), [enmienda previa a la prueba](https://github.com/jassan-bit/modelos_econometricos/commit/19e7df058d2375996698ca6a2503052cf181d755) y [plan vigente](docs/plan.md). La validación preliminar con fechas diferentes quedó fuera de los resultados.
2. [Auditoría de los datos](audit/quality.json), [reglas de inclusión](prepare.py), [máscara comprimida](audit/eligibility.csv.gz) y [configuración](config/design.json). Los manifiestos a [5 minutos](audit/sources_5m.csv) y [4 horas](audit/sources_4h.csv) incluyen direcciones, fechas de obtención y SHA-256.
3. [Cierre de parámetros y pesos antes de la prueba](https://github.com/jassan-bit/modelos_econometricos/commit/b3e08fc55b9b8d3685068fd1c3504e3c9fbb1a44). La prueba solo actualiza los estados con información pasada. Se verificó que la reestimación sobre el prefijo histórico reprodujo todos los parámetros congelados.
4. [Pronósticos](https://github.com/jassan-bit/modelos_econometricos/commit/62a339e8d6eebddaba96b7e8d99a92989c13d606), [tablas y figuras](https://github.com/jassan-bit/modelos_econometricos/commit/8974cb046ba974254158210e6de3f8302a02caaf), [comprobaciones](audit/verification.json) y [réplica local](audit/replication.json).

Es una evaluación histórica exploratoria. La fecha de cierre documenta la secuencia de la ejecución. Una confirmación prospectiva requeriría observaciones posteriores, especialmente si se propusiera un retador nuevo.

## Tablas y manuales

| Nº | Archivo | Uso |
|---:|---|---|
| 1 | [Descriptivos](tables/T01_descriptive.csv) | Distribución por partición |
| 2 | [Particiones](audit/T02_partitions.csv) | Fechas, orígenes y excedencias esperadas |
| 3 | [Modelos E0–E15](docs/T03_models.md) | Ecuaciones, supuestos, variantes y referencias |
| 4 | [Parámetros e hiperparámetros](tables/T04_parameters.csv) | Estimaciones por corte |
| 5 | [VaR 95 %](tables/T05_rank95.csv) | Pérdida, QSS, mejora, cobertura |
| 6 | [VaR 99 %](tables/T06_rank99.csv) | Pérdida, QSS, mejora, cobertura |
| 7 | [Cobertura](tables/T07_coverage.csv) | Kupiec, Christoffersen y DQ |
| 8 | [Comparaciones por pares](tables/T08_pairs.csv) | Diebold–Mariano HAC bilateral y Holm |
| 9 | [Información incremental](tables/T09_incremental.csv) | Ampliaciones de la recalibración de E0 y [abarcamiento exploratorio](tables/GK.csv) |
| 10 | [Pesos](tables/T10_weights.csv) | Evolución de E15 y exclusiones |
| 11 | [Ablaciones](tables/T11_ablation.csv) | Cinco exclusiones, equiponderación y selección individual |
| 12 | [E15 frente a los 15 modelos](tables/T12_challenge.csv) | [20 pruebas principales](tables/T12_primary20.csv), 10 adicionales e intervalos por bloques |
| 13 | [Robustez](tables/T13_regimes.csv) | Dos periodos y tres regímenes ex ante |
| 14 | [Convergencia](tables/T14_convergence.csv) | Duración, intentos, métodos y fronteras |

**Controles complementarios** · [Conjunto de confianza de modelos](tables/MCS.csv) · [Frecuencia intradía](tables/HAR_control.csv) · [Cruces](tables/ordering.csv) · [Excesos](tables/POT_diagnostics.csv) · [Sensibilidad al umbral](tables/POT_sensitivity.csv) · [Resultados de validación](tables/validation.csv)

**Manuales técnicos** · [Modelos de escala](docs/vol.md) · [Cuantiles y extremos](docs/tails.md) · [Estimación](docs/estimation.md) · [Evaluación estadística](docs/infer.md)

### Figuras

| Figura | PNG | PDF vectorial |
|---|---|---|
| Pérdidas, VaR y excedencias de E15 | [PNG](figures/F1_var.png) | [PDF](figures/F1_var.pdf) |
| Frecuencia de excedencias | [PNG](figures/F2_cobertura.png) | [PDF](figures/F2_cobertura.pdf) |
| Diferencias acumuladas ante los diez rivales principales | [PNG](figures/F3_ganancias.png) | [PDF](figures/F3_ganancias.pdf) |
| Pesos por nivel | [PNG](figures/F4_pesos.png) | [PDF](figures/F4_pesos.pdf) |

## Reproducción

El [cuaderno](Paper5.ipynb) usa un clon temporal y un entorno de Python aislado. Descarga los ZIP y sus sumas de verificación, comprueba los manifiestos, ejecuta las pruebas sintéticas, ajusta los modelos, reproduce la evaluación y guarda una réplica comprimida. Funciona con CPU. No requiere credenciales ni Google Drive. En Colab se necesita acceso de red a GitHub, PyPI y Binance.

Para la réplica local se emplearon Linux, Python 3.12, g++ con C++17 y las versiones que figuran en [environment-lock.txt](environment-lock.txt). Elige una ruta vacía para la réplica.

```bash
git clone https://github.com/jassan-bit/modelos_econometricos.git
cd modelos_econometricos
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c environment-lock.txt
P5_OUT="$HOME/paper5-replica" bash reproduce.sh
python compare_replica.py "$HOME/paper5-replica"
```

El último comando exige igualdad binaria en los pronósticos y en los archivos de parámetros. Las pequeñas diferencias de optimización entre plataformas pueden impedir esa igualdad. La verificación interna del estudio vuelve a calcular los resultados de cada ejecución. Para usar una caché existente se puede definir la variable de entorno `P5_CACHE` con la carpeta que contiene los ZIP y sus archivos CHECKSUM. Los datos iniciales se descargan de la fuente y no se duplican en el repositorio.

[verify.py](verify.py) reconstruye retornos y RV con diferencias de logaritmos, comprueba las marcas temporales, modifica el último retorno y RV en varios cortes, valida las soluciones de programación lineal y regenera las tablas. [check_stats.py](check_stats.py) verifica de forma independiente cobertura, autocovarianzas HAC y Holm. Se conservan la [bitácora de la réplica](audit/replica.log), el [entorno](audit/replica_environment.json) y la [comparación](audit/replication.json). La réplica local reprodujo los 18 archivos Parquet y los dos archivos de valores congelados byte por byte. En las 21 tablas CSV solo cambió la duración medida en T14.

El [registro del cuaderno](audit/notebook.json) documenta una segunda réplica. Se ejecutaron las cinco celdas de código en orden desde un clon público, en un entorno Linux local y con una descarga nueva de los datos. Se verificaron además las ocho figuras y la integridad del ZIP. La ejecución en la infraestructura alojada de Colab queda sin comprobar.

El informe PDF es un resumen de esta edición histórica. El programa opcional [docs/report.py](docs/report.py) lo genera a partir de las tablas y figuras con ReportLab 4.4.10, Lato y fontconfig. La interpretación escrita corresponde a los resultados de esta versión. El archivo [SHA256SUMS](SHA256SUMS) permite verificar la integridad del contenido publicado con `sha256sum -c SHA256SUMS`.

### Lectura de los pronósticos

Los archivos [de validación](forecasts/validation) reúnen 64.620 registros y los [de prueba](forecasts/test) 114.048. Los [auxiliares](forecasts/aux) contienen las variantes de umbral, E14C y la volatilidad rezagada. El sufijo `bp` representa puntos básicos. La columna `loss_bp` es la pérdida realizada de la posición, mientras que `pinball_bp` cuantifica el error del pronóstico. Se conservan el VaR original, el ordenado, la excedencia estricta, la hora de origen y la de vencimiento.

```python
import pandas as pd
prueba = pd.read_parquet("forecasts/test")
tabla = (prueba.groupby(["level", "model"], as_index=False)
         .agg(pinball_bp=("pinball_bp", "mean"), frecuencia=("hit", "mean"),
              n=("origin", "nunique"))
         .sort_values(["level", "pinball_bp"]))
print(tabla)
```

## Literatura inicial

- [Revisión de literatura, ejemplos y diseño de comparación](literatura/README.md)
- [Catálogo de modelos y variantes](literatura/modelos_var_bitcoin.csv)
- [Registro de estudios y fuentes metodológicas](literatura/estudios_var_bitcoin.csv)
 
## Paper 5 — E22.2 (25-12-2026)
 
[Evaluación de estabilidad y factibilidad confirmatoria](e22_2/README.md). A10 permanece congelado (sin ajuste): 4254 orígenes históricos ya consultados, ranking acumulado 1/24 al 95% y 7/24 al 99%. Seis intervalos simultáneos descriptivos incluyen cero. No superioridad ni equivalencia confirmada; simulación de potencia basada solamente en desarrollo no respalda un diseño realista de superioridad conjunta para efectos pequeños. Sensibilidad informada, no seleccionada. La revisión de textos restringidos y margen operativo debe cerrarse antes de fijar una validación independiente. Véanse [informe](e22_2/REPORT.md), [bibliografía](e22_2/BIBLIOGRAFIA.md) y [auditoría](e22_2/audit.json).
 
## Paper 5 — E22-S: preparativos de validación independiente (25-12-2026)
 
[Protocolo y auditoría E22-S](e22_validation/README.md). El candidato de sensibilidad de E22-A10 se conserva congelado y se registran seis comparaciones contra E19/E20/E21 (95%/99%). Seleccionado después de E22.2: las 4254 observaciones históricas son piloto, no confirmación. Potencia conjunta calibrada al efecto histórico 0,82% para 5 años (escenario bloque 42); no hay muestra independiente ni diseño confirmatorio viable para las ventajas observadas. Revisión de tamaño, prototipo desactivado y resultados completos en [informe](e22_validation/REPORT.md). No se cambió E22.1/E22.2 ni se descargaron pérdidas futuras.
