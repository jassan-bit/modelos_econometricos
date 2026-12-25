# E17 · ¿Mejora el VaR cuando los pesos cambian con la volatilidad?

[Suplemento PDF](E17.pdf) · [Abrir en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e17/E17.ipynb) · [Protocolo](plan.md) · [Pesos](weights.csv) · [Comparación directa](results/vs_E16_EQ.csv) · [Verificación](results/verification.json)

**E17 obtuvo menor pérdida que E16-EQ en cuatro de seis comparaciones. Ninguna diferencia fue significativa al 5 % tras corregir por los dos niveles de cada periodo.** El primer puesto de E17 al 95 % en el calendario original y al 99 % en septiembre–noviembre describe su precisión relativa en esas muestras. Los resultados no demuestran que cambiar los pesos con el régimen supere sistemáticamente al promedio.

## Comparación con los tres pesos iguales

En las tablas se ordenan los 19 procedimientos por pérdida cuantílica media sin redondear. La pérdida está en puntos básicos (pb). El cambio porcentual es $100(1-S_{17}/S_{16\text{-EQ}})$. Un valor positivo favorece a E17. Los intervalos del 95 % son puntuales y los valores p corresponden al contraste unilateral con ajuste de Holm sobre los dos niveles de la misma muestra.

| Muestra | VaR | E17 (puesto) | E16-EQ (puesto) | Mejora E17 | IC 95 % de la mejora | p Holm |
|---|---:|---:|---:|---:|---:|---:|
| Original | 95 % | 10,93653 (1) | 10,94330 (3) | +0,062 % | [−0,387 %, 0,510 %] | 0,7828 |
| Original | 99 % | 3,39750 (4) | 3,36017 (1) | −1,111 % | [−2,553 %, 0,220 %] | 0,9367 |
| Sep.–nov. 2026 | 95 % | 10,73184 (4) | 10,69616 (1) | −0,334 % | [−1,029 %, 0,385 %] | 0,8164 |
| Sep.–nov. 2026 | 99 % | 3,51577 (1) | 3,63387 (7) | +3,250 % | [0,027 %, 7,194 %] | 0,0962 |
| 1–24 dic. 2026 | 95 % | 24,48601 (6) | 24,65176 (9) | +0,672 % | [−1,068 %, 1,597 %] | 0,2243 |
| 1–24 dic. 2026 | 99 % | 6,92775 (12) | 7,16263 (14) | +3,279 % | [−0,098 %, 4,689 %] | 0,1891 |

El resultado más cercano al umbral fue el 99 % de septiembre–noviembre. El p unilateral sin ajuste de 0,0481 aumentó a 0,0962 al corregir dos contrastes. El intervalo del bloque semanal excluye por poco el cero, pero los intervalos con bloques de 18 y 84 barras lo incluyen. La diferencia es sensible al método de inferencia. El p de la familia ampliada de 36 contrastes es 1,0000 en este par.

## Dinámica de los pesos

Antes de emitir cada pronóstico se calcula la raíz cuadrada de la media de la varianza realizada de las seis barras de cuatro horas anteriores. Cada barra contiene 48 retornos logarítmicos de cinco minutos de BTCUSDT al contado. Para el indicador se conservaron la mediana y el percentil 90 calculados en el ajuste inicial de 2023, aproximadamente 73,14 y 121,91 pb.

![Pesos de los tres componentes para los seis casos](results/weights.png)

- El peso de Realized GARCH al 95 % pasa del 67,95 % en volatilidad baja al 27,38 % en alta. En este último régimen predomina CAViaR-AS con 58,83 %.
- Al 99 %, CAViaR-AS alcanza el 78,11 % en volatilidad intermedia. HAR-QREG alcanza su mayor peso, 47,23 %, en volatilidad baja.
- En los 3.564 orígenes originales se produjeron 364 cambios de régimen entre barras consecutivas. Hubo 68 en septiembre–noviembre y 15 en diciembre. Se excluyen de esos recuentos los saltos de calendario.

**Estimación.** Los pesos iniciales minimizan la pérdida pinball de los pronósticos de validación de 2024 por régimen y nivel, con no negatividad y suma uno. Para evitar soluciones demasiado concentradas se acercan al promedio simple. La proporción de mezcla uniforme es $k/[n_g(1-c)+k]$. El tamaño de la muestra del régimen es $n_g$ y el nivel es $c$. El primer bloque bimestral inicializa el procedimiento. Los cinco bloques siguientes aportan 1.794 pronósticos para elegir la intensidad de contracción. El ajuste final incorpora los seis bloques con 2.154 orígenes.

La validación eligió $k=20$ al 95 % y $k=1$ al 99 %. Ambos son extremos de la rejilla predefinida. Estos valores son los mejores dentro de esa búsqueda y no demuestran un óptimo fuera de ella. En prueba la regla se mantiene fija y el régimen determina los pesos. Todos los componentes tienen pesos positivos. No hubo cruces de los cuantiles de E17 en las tres muestras.

[Regla matemática](plan.md) · [Pruebas por bloque](cv_folds.csv) · [Búsqueda de intensidad](cv_grid.csv) · [Pesos sin contracción](raw_weights.csv) · [Pesos aplicados](weights.csv) · [Decisiones por origen](results/decisions.parquet)

## Comparación con todos los competidores

Se comparan simultáneamente E0–E15, E16 con pesos fijos, E16-EQ y E17. Por tanto, los puestos de las variantes anteriores pueden diferir de los del informe de E16, donde se probaron en clasificaciones separadas. En cada muestra se aplica Holm sobre 36 contrastes de Diebold–Mariano unilaterales con HAC Bartlett a 41 rezagos de calendario. Los intervalos por bloques circulares usan 4.999 réplicas y semilla 42. La superioridad global exigía 36 ganancias positivas con rechazo ajustado favorable en una misma muestra.

| Muestra | Orígenes | VaR | Menor pérdida | Victorias de E17 por pérdida | Victorias de E17 con Holm |
|---|---:|---:|---|---:|---:|
| Original | 3.564 | 95 % | E17 | 18/18 | 12/18 |
| Original | 3.564 | 99 % | E16-EQ | 15/18 | 7/18 |
| Sep.–nov. | 546 | 95 % | E16-EQ | 15/18 | 0/18 |
| Sep.–nov. | 546 | 99 % | E17 | 18/18 | 1/18 |
| Diciembre | 144 | 95 % | E10 · GARCH-EVT | 13/18 | 0/18 |
| Diciembre | 144 | 99 % | E11 · Dynamic POT | 7/18 | 0/18 |

Frente a E0, E17 reduce la pérdida histórica un 2,986 % al 95 % y un 5,792 % al 99 % con p ajustados de 0,0038 y 0,0475. Frente al segundo puesto histórico al 95 %, HAR-QREG, la ventaja solo es del 0,019 % y el p ajustado es 1. En septiembre–noviembre el único resultado favorable después de Holm fue contra **E16 de pesos fijos** al 99 %, con una mejora del 3,057 % y p de 0,0045.

![Contrastes de E17 frente a 18 rivales en la muestra original](results/gains.png)

### Regímenes y controles auxiliares

En la muestra original, al 95 % E17 mejora un 0,577 % sobre E16-EQ en volatilidad baja. Pierde un 0,106 % en la intermedia y un 0,328 % en la alta. Al 99 % su pérdida es mayor en los tres regímenes. El desglose por año también cambia la interpretación. E17 ocupa el primer puesto en ambos niveles en enero–agosto de 2026, pero el tercero y el quinto en 2025. Son comparaciones descriptivas.

En el [análisis de ablación](results/ablation.csv), prescindir de la contracción aumenta la pérdida histórica de E17 en 0,00946 pb al 95 % y 0,00627 pb al 99 %. Usar un solo régimen con la misma fórmula aumenta la pérdida en 0,02271 y 0,00099 pb. Estos controles no se emplearon para redefinir E17 ni para seleccionar retrospectivamente una combinación.

## Calibración y alcance de la evidencia

- **Calendario original.** Entre el 1 de enero y el 24 de diciembre de 2025 y el 1 de enero y el 24 de agosto de 2026, E17 registró 186 excedencias al 95 % (5,22 %) y 33 al 99 % (0,93 %). Kupiec, Christoffersen y DQ no rechazaron al 5 %.
- **Septiembre–noviembre.** Se contaron 29 y 5 excedencias, respectivamente. Este tramo y el original ya se habían analizado en el estudio anterior. Los resultados son retrospectivos y Holm no corrige la selección previa de los modelos.
- **Diciembre.** La regla se congeló antes de abrir los 48 ZIP diarios. La evaluación abarca del 1 al 24 de diciembre de 2026. En 99 de las 144 barras se activó el régimen alto. E17 y E16-EQ registraron **18 excedencias al 95 %, equivalentes al 12,5 % frente al 5 % nominal**. Se esperaban 7,2. En E17 rechazan Kupiec (p = 0,00046), cobertura condicional (p = 0,00213) y DQ (p = 0,00063). Al 99 % los dos excesos fueron consecutivos y los diagnósticos de independencia y cobertura condicional también rechazaron. Con solo 1,44 excepciones esperadas, esas aproximaciones asintóticas son particularmente frágiles. Esta es una reserva histórica corta, no una evaluación prospectiva.

La mejora de E17 en la pérdida de diciembre frente a E16-EQ convive con una subestimación del riesgo al 95 %. No se verificó superioridad general ni calibración estable. Los diagnósticos de cobertura se comunican individualmente, sin corrección por multiplicidad.

## Archivos y réplica

| Muestra | Clasificación y MCS | Contrastes | Cobertura | Regímenes | Panel Parquet |
|---|---|---|---|---|---|
| Original | [Puestos](results/historical_ranking.csv) | [36 pruebas](results/historical_pairs.csv) | [Pruebas](results/historical_coverage.csv) | [Desglose](results/historical_subgroups.csv) | [Panel](results/historical_panel.parquet) |
| Sep.–nov. | [Puestos](results/extension_ranking.csv) | [36 pruebas](results/extension_pairs.csv) | [Pruebas](results/extension_coverage.csv) | [Desglose](results/extension_subgroups.csv) | [Panel](results/extension_panel.parquet) |
| Diciembre | [Puestos](results/december_ranking.csv) | [36 pruebas](results/december_pairs.csv) | [Pruebas](results/december_coverage.csv) | [Desglose](results/december_subgroups.csv) | [Panel](results/december_panel.parquet) |

Se publican 161.652 registros de pronóstico. El archivo de decisiones contiene el subconjunto de E17 con sus pesos por origen. Los tres directorios Parquet se leen directamente con pandas. Los archivos de [datos diarios](results/daily_sources.csv) incluyen URL y SHA-256. La [auditoría](results/daily_quality.json) encontró 6.912 velas de cinco minutos y 144 de cuatro horas sin huecos ni discrepancias OHLCV. El [control del prefijo](results/replay.json) confirmó coincidencia con los pronósticos originales y con los de la extensión anterior. Se perturbó el último retorno y la varianza realizada en un corte de diciembre. Ni el régimen ni los pronósticos ya emitidos cambiaron.

[Diseño registrado](https://github.com/jassan-bit/modelos_econometricos/commit/5d3eac2dc7de7f4b15d33e4898a1b9d26b1ffc99) · [Cierre de pesos](https://github.com/jassan-bit/modelos_econometricos/commit/3a3eac565913957ba882319826adc4184a76859a) · [Auditoría independiente](results/verification.json) · [Pesos en PDF](results/weights.pdf) · [Contrastes en PDF](results/gains.pdf)

Desde la raíz del repositorio y con las [dependencias originales](../requirements.txt), se puede elegir el modo de reproducción.

```bash
# Verificar la selección temporal y recalcular resultados desde los paneles
python -m e17.run --out .local/e17_offline
# Verificar las fuentes, reconstruir el historial y recalcular los pronósticos de prueba
python -m e17.run --from-prices --out .local/e17_full
# Recálculo independiente de puntuaciones, puestos, DM y Holm sobre los archivos publicados
python -m e17.independent
```

Ambos modos rehacen la estimación de los pesos a partir de los pronósticos de validación guardados. Para reproducir también esos pronósticos se dispone del [cuaderno original](../Paper5.ipynb). El [cuaderno E17](E17.ipynb) emplea un entorno temporal sin Google Drive. El [generador opcional del suplemento](report.py) requiere ReportLab, Lato y fontconfig.

[Registro de reproducción](reproduction.json). El modo completo con archivos verificados en caché reprodujo los 40 archivos de resultados byte por byte. Las cinco celdas de código del cuaderno se probaron en un entorno local aislado desde un clon público. Los 35 archivos comparables del modo de pronósticos archivados fueron idénticos. No se probó la infraestructura alojada de Colab.
