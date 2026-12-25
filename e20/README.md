# E20 · Valores extremos y calibración dinámica del VaR de Bitcoin

[Informe PDF](E20.pdf) · [Cuaderno en Colab](https://colab.research.google.com/github/jassan-bit/modelos_econometricos/blob/main/e20/E20.ipynb) · [Ecuaciones y protocolo](plan.md) · [Contrastes](results/pairs.csv) · [Clasificación](results/ranking.csv) · [Cobertura](results/coverage.csv) · [Auditoría](results/verification.json)

**E20 obtuvo el segundo puesto entre 22 procedimientos en ambos niveles. E19 conservó el primer puesto.** Al 95 % E20 redujo significativamente la pérdida frente a E18, E17 y E16-EQ. Al 99 % ninguna de las cuatro comparaciones fue significativa, aunque E20 acercó la tasa de excedencias al 1 % nominal frente a E19. Se cumplieron tres de los ocho contrastes requeridos para demostrar superioridad conjunta.

La regla, el código de evaluación, la selección y los parámetros quedaron [fijados en GitHub](https://github.com/jassan-bit/modelos_econometricos/commit/114a2521666bf54a294508d8b2501d71478422bd) antes de puntuar E20. El diseño responde a resultados ya observados con E19 y otros modelos en las mismas fechas. La evidencia es retrospectiva. La corrección de Holm abarca los ocho contrastes de este experimento y no toda la secuencia histórica de desarrollo.

## Comparación principal

Se pronostica el cuantil de la pérdida logarítmica de una posición larga en BTCUSDT al contado de Binance. Cada pronóstico cubre las siguientes cuatro horas sin solapamiento. Los 3.564 orígenes comunes abarcan del 1 de enero al 24 de diciembre de 2025 y del 1 de enero al 24 de agosto de 2026, en UTC. Las puntuaciones son pérdidas pinball medias en puntos básicos (pb). Una mejora positiva favorece a E20.

| VaR | Rival | Rival (pb) | E20 (pb) | Mejora | IC 95 % de la mejora | DM | p Holm unilateral | p Holm bilateral |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 95 % | E19 | 10,09531 | 10,11953 | −0,240 % | [−0,48 %, +0,02 %] | −1,815 | 1,0000 | 0,3476 |
| 95 % | E18 | 10,93653 | 10,11953 | +7,470 % | [+4,42 %, +10,57 %] | 4,506 | 0,00002312 | 0,00004624 |
| 95 % | E17 | 10,93653 | 10,11953 | +7,470 % | [+4,42 %, +10,57 %] | 4,506 | 0,00002312 | 0,00004624 |
| 95 % | E16-EQ | 10,94330 | 10,11953 | +7,528 % | [+4,59 %, +10,45 %] | 4,798 | 0,00000641 | 0,00001281 |
| 99 % | E19 | 3,24084 | 3,26340 | −0,696 % | [−3,00 %, +1,87 %] | −0,561 | 1,0000 | 1,0000 |
| 99 % | E18 | 3,36017 | 3,26340 | +2,880 % | [−3,20 %, +8,90 %] | 0,938 | 0,6964 | 1,0000 |
| 99 % | E17 | 3,39750 | 3,26340 | +3,947 % | [−2,35 %, +10,12 %] | 1,236 | 0,5408 | 0,8652 |
| 99 % | E16-EQ | 3,36017 | 3,26340 | +2,880 % | [−3,20 %, +8,90 %] | 0,938 | 0,6964 | 1,0000 |

La [prueba de Diebold–Mariano](../docs/infer.md) usa la diferencia entre la pérdida del rival y la de E20 con HAC Bartlett a 41 rezagos de calendario. El criterio principal es unilateral con Holm al 5 %. [E18](../e18/README.md) replica a E17 al 95 % y a E16-EQ al 99 %. Son seis contrastes distintos. Tras eliminar duplicados y recalcular Holm quedan dos favorables, ambos al 95 %. Las sensibilidades bilateral y de sentido inverso tampoco detectan una diferencia significativa entre E20 y E19. Esto no demuestra equivalencia.

Los intervalos son puntuales, con 4.999 réplicas emparejadas de bloques circulares de 42 barras y semilla 42. Las sensibilidades a 18 y 84 barras conservan la conclusión sobre el signo de los intervalos. El conjunto de confianza de modelos al 95 % retuvo a E19 y E20 en el VaR del 95 % y a 19 procedimientos en el VaR del 99 %. El orden usa las medias sin redondear. Frente a E0 la reducción de pérdida fue 10,23 % y 9,51 % en los dos niveles. La pérdida de E20 excedió la de E19 en 0,02423 y 0,02256 pb, por debajo del umbral descriptivo de 0,10 pb en valor absoluto. Una diferencia en la función de pérdida no es rentabilidad de inversión.

![Estimaciones, intervalos y significación en las tres muestras](results/gains.png)

## Qué cambia en la cola al 99 %

| VaR | Modelo | VaR medio (pb) | Excedencias | Esperadas | Tasa | Kupiec | Independencia | Cobertura condicional | DQ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 95 % | E19 | 131,74 | 178 | 178,20 | 4,994 % | 0,9877 | 0,1369 | 0,3308 | 0,6538 |
| 95 % | E20 | 131,85 | 180 | 178,20 | 5,051 % | 0,8901 | 0,1207 | 0,2971 | 0,7204 |
| 99 % | E19 | 233,03 | 49 | 35,64 | 1,375 % | 0,0333 | 0,7069 | 0,0968 | 0,0047 |
| 99 % | E20 | 241,77 | 42 | 35,64 | 1,178 % | 0,2977 | 0,5228 | 0,4741 | 0,1528 |

Las cuatro últimas columnas son valores p de diagnósticos individuales. Al 99 % Kupiec y DQ rechazan al 5 % para E19. Esos rechazos desaparecen con E20. No rechazar no garantiza calibración y comparar dos valores p no constituye una prueba de diferencia de calibración entre modelos.

Un [desglose exploratorio emparejado](change.csv) realizado después de la evaluación muestra que hubo 41 excedencias comunes al 99 %, ocho exclusivas de E19 y una exclusiva de E20. El VaR medio de E20 fue 8,73 pb mayor. La tasa varió en −0,196 puntos porcentuales, con un intervalo bootstrap puntual del 95 % de −0,365 a −0,055. Esto describe el cambio de frecuencia. La incertidumbre en la ganancia de precisión sigue incluyendo cero. Hay solo nueve casos discordantes y el intervalo de frecuencia no está ajustado por multiplicidad.

## Modelo y selección

E20 conserva la [escala prevista por E19](../e19/plan.md) para cada nivel. Divide la pérdida por esa escala, con ubicación cero, y estima una Pareto generalizada sobre el exceso de los residuos estandarizados por encima de un umbral. La forma se mantiene fija. La escala de la cola se corrige después del cierre de cada barra según la excedencia del VaR y la gravedad de los excesos sobre el umbral. Se emplean los márgenes del calendario para actualizar el estado, sin puntuar esos orígenes. El [diseño completo](plan.md) detalla las ecuaciones, el tratamiento de soporte y las referencias científicas.

En cada uno de los seis bloques expansivos de 2024 se ajustaron las dos escalas con la historia permitida. Se verificaron contra los pronósticos de desarrollo de E19. Se compararon 54 configuraciones dinámicas por nivel sobre los mismos 2.154 orígenes. La semivida elegida fue de seis barras (24 horas), la intensidad de actualización de 0,30 y el peso de gravedad de 0,50 en ambos niveles. Son valores de borde en la rejilla. No se puede inferir optimalidad global. La selección y el ajuste final excluyen 2025 y 2026. No hubo cruces en validación ni en evaluación.

| VaR | Pinball E19 en 2024 | Pinball E20 en 2024 | Percentil POT | Umbral | Excesos de ajuste | Forma | Escala inicial |
|---|---:|---:|---:|---:|---:|---:|---:|
| 95 % | 11,98623 | 11,95134 | 92,5 | 1,37420 | 291 | 0,21011 | 0,65148 |
| 99 % | 3,76796 | 3,73866 | 87,5 | 0,98193 | 485 | 0,13194 | 0,69755 |

De las 3.960 barras hasta el 24 de diciembre de 2024, 3.876 disponían de 42 rezagos continuos. Con tres umbrales, dos niveles y siete cortes se estimaron 42 distribuciones. Los 126 inicios convergieron, con al menos 117 excesos por ajuste. Con el umbral elegido en cada nivel, la forma estimada osciló entre 0,151 y 0,294 al 95 % y entre 0,132 y 0,254 al 99 %. Los seis bloques de validación registraron 207 y 325 excesos sobre el umbral POT, respectivamente. No hubo observaciones fuera de soporte en la trayectoria posterior.

[Rejilla](grid.csv) · [Ventanas](folds.csv) · [Validación](validation.parquet) · [Estabilidad de umbrales](diagnostics.csv) · [Convergencia](starts.csv) · [Parámetros](freeze.json)

## Controles y estabilidad temporal

| Variante | Pérdida 95 % | Excedencias 95 % | Pérdida 99 % | Excedencias 99 % |
|---|---:|---:|---:|---:|
| E19 | 10,09531 | 178 | 3,24084 | 49 |
| GPD estática | 10,09479 | 181 | 3,22798 | 45 |
| Solo frecuencia | 10,11199 | 180 | 3,22190 | 42 |
| Solo gravedad | 10,10241 | 181 | 3,25916 | 46 |
| E20 completo | 10,11953 | 180 | 3,26340 | 42 |

Los [controles](results/ablation.csv) conservan el ajuste de cola de E20 y desactivan los términos indicados. **La calibración dinámica completa aumentó la pérdida frente a la Pareto estática en ambos niveles.** Al 99 %, el control que responde únicamente a la frecuencia obtuvo una reducción del 0,5845 % frente a E19, con intervalo puntual del 95 % de −1,17 % a +2,75 %. Esta observación motiva una hipótesis para datos nuevos. Los controles no ingresan al ranking ni sustituyen la especificación congelada.

En el [desglose por regímenes](results/subgroups.csv) la mejora de E20 frente a E19 al 99 % fue de +1,39 % en volatilidad media, −1,43 % en baja y −3,93 % en alta. La pérdida de E20 fue mayor en ambos años del calendario principal y en ambos niveles.

| Periodo posterior | Orígenes | VaR | Puesto E20 | Mejora frente a E19 | p Holm | Excedencias |
|---|---:|---|---:|---:|---:|---:|
| Sep.–nov. 2026 | 546 | 95 % | 2/22 | −0,24 % | 1,0000 | 26 |
| Sep.–nov. 2026 | 546 | 99 % | 5/22 | +2,70 % | 0,8276 | 6 |
| 1–24 dic. 2026 | 144 | 95 % | 19/22 | +4,92 % | 0,9352 | 18 |
| 1–24 dic. 2026 | 144 | 99 % | 19/22 | +19,21 % | 0,9457 | 3 |

Ninguno de los ocho contrastes fue favorable tras Holm en cada uno de los dos periodos adicionales. En diciembre se superó el VaR al 95 % en el 12,5 % de las barras. Al 99 % se observaron tres excedencias frente a 1,44 esperadas, con rechazo de independencia y DQ. Las aproximaciones asintóticas con tan pocos sucesos requieren cautela.

## Reproducción y auditoría

Desde la raíz del repositorio, con las [dependencias fijadas](../environment-lock.txt), se puede reproducir el estudio con CPU.

```bash
python -m e20.lock
python -m e20.run --out .local/replica20
python -m e20.run --from-prices --out .local/precios20
python -m e20.independent
python -m e20.check_formula
python -m e20.diagnose
python -m e20.audit
```

El modo desde precios verifica los ZIP de Binance y reconstruye el panel utilizado para E19 y E20. Se leen los pronósticos anteriores de E17, E18 y E19. Sus respectivos cuadernos documentan la regeneración. Se conservan los [pronósticos](results/forecasts.parquet), los [estados de la cola](results/states.parquet), los [controles individuales](results/controls.parquet) y las figuras en [PDF vectorial](results/gains.pdf) y [PNG](results/gains.png).

La [reconstrucción independiente](check_formula.py) verificó 8.508 pronósticos y 8.760 estados, incluidos 126 orígenes sin puntuación, con discrepancia máxima de 1,60 × 10⁻¹² pb como cota superior. Cambiar la barra aún no observada y retirar todo el futuro en [nueve cortes](results/prefix.csv) dejó los pronósticos intactos. Se recalcularon las pérdidas, los puestos, las excedencias, los contrastes DM y las correcciones de Holm a partir de los archivos de pronóstico. El [análisis complementario](diagnose.py) se verifica por separado.

La [réplica](reproduction.json) desde precios con caché verificada y la ejecución local de las cinco celdas del [cuaderno](E20.ipynb) desde un [clon público](https://github.com/jassan-bit/modelos_econometricos/commit/642f7df9da5bce276522617fc41f2fdfd413ef2a) con entorno aislado reprodujeron los 12 archivos principales byte por byte. El cuaderno se probó en Python local, con ejecución alojada en Colab pendiente de verificación. Los [tiempos y errores de reconstrucción](timings.json) corresponden al entorno de la réplica. El [generador del informe](report.py) usa ReportLab, Lato y pypdf.
