# E22.1 — Estimación y auditoría de desarrollo
**Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value**

Estado: desarrollo retrospectivo 2024; no se accedió a pronósticos ni realizaciones de test 2025–2026 en el cálculo, ni se abrió un periodo prospectivo. Plan y revisión acotada registrados antes del ajuste: commit 7416272d9bda8c7139c5c1270da212ff13684830. La brecha no está certificada inédita; algunos textos restringidos y bases licenciadas pendientes.

## Resultados primarios
| Modelo | Pinball95 pb | Pinball99 pb | Excepciones95 | Excepciones99 |
|---|---:|---:|---:|---:|
| A00 | 12.025282 | 3.811874 | 138 | 19 |
| A10 | 11.911318 | 3.756893 | 134 | 15 |
| A01 | 12.025282 | 3.811874 | 138 | 19 |
| A11 | 11.911318 | 3.756893 | 134 | 15 |
| B0 empírico común | 11.991338 | 3.794711 | 134 | 20 |
| B1 t común | 11.986230 | 3.805300 | 131 | 20 |
| B2 E19 recalibrado | 11.983959 | 3.791363 | 132 | 17 |
| E19 | 11.986230 | 3.767955 | 131 | 18 |

2.154 orígenes en seis bloques, esperadas 107.7/21.54. La selección de las rejillas ocurrió dentro de esos mismos bloques y E19 fue originalmente seleccionado sobre 2024. No es evidencia independiente. A10 logra menor pinball (empate exacto con A11), reducciones vs A00 0.9477% y 1.4424%; vs B2 0.6062% y 0.9092%; vs E19 0.6250% y 0.2936%. Al 95 sus 134 excedencias superan las esperadas, al 99 son 15 frente a 21.54; menor pérdida no implica mejor cobertura. Mejora vs E19 en solo 2 de 6 folds en cada cuantil (folds 2 y 4); vs A00 3/6 y 4/6. Con escala sensibilidad A10 sigue seleccionado y mejora vs E19 0.2078% y 1.2781%, pero no se sustituye la primaria. Los resultados negativos de todos los folds quedan guardados.
 
## Selección e identificación
- Frecuencia h=6, eta=.30 en las dos escalas; gravedad eta=0 (h=6 por desempate). De modo que A00=A01, A10=A11, M_c=J_c=0 exactamente: **no es evidencia estadística de equivalencia ni de que gravedad sea intrínsecamente irrelevante**; la parrilla de desarrollo escogió no activarla. No ampliar hiperparámetros post hoc. F_95=0.9504%, F_99=1.4489% normalizados por B0, no confundir con porcentajes relativos a A00.
- En ambos niveles comparte la GPD y un único umbral. Ajuste primario final: 3876 residuales admisibles de 3960 barras, 388 excedencias de umbral 90%; u=1.130141, p0=0.1001032, beta=0.708334, xi=0.141491. Los 42 ajustes GPD (dos escalas × siete ajustes × tres thresholds) convergieron, sin fronteras; no implica adecuación formal. Conservar sensibilidad 87.5/92.5. No hubo cruces de E22. No se usó cuerpo en los cuantiles evaluados; regla permanece.
- Los 36 prefijos perturbados en 12 combinaciones fold × escala reprodujeron pronósticos hasta el origen con error máximo 3.98e-13 pb; la implementación rápida reproduce la referencia en todos los orígenes con diferencia máxima 0 pb. E19 archivado 2024 reproducido, sin recalcular/leer archivos test. El calentamiento previo a cada validación no puntúa. La réplica de métricas, selección y pronósticos densos coincidió bit a bit.

## Incertidumbre condicional
Bandas descriptivas del 95% sobre las diferencias seleccionadas, bloques de 42 barras dentro de cada fold, 5000 replicaciones, estandarización por B0.
| Contraste | Ganancia relativa % | IC simultáneo inferior | superior |
|---|---:|---:|---:|
| F95 | .950387 | -.699399 | 2.600173 |
| F99 | 1.448875 | -1.593892 | 4.491642 |
| A10 frente E19 95 | .624721 | -.923103 | 2.172545 |
| A10 frente E19 99 | .291508 | -3.530492 | 4.113508 |
| A10 frente B2 95 | .605783 | -.912026 | 2.123592 |
| A10 frente B2 99 | .908370 | -2.477290 | 4.294031 |

Los dos primeros usan máximo absoluto de estadísticos centrados normalizados por desviación bootstrap sobre los dos efectos activos; los cuatro comparadores forman familia descriptiva separada. Efectos magnitud/interaction idénticamente cero no tienen IC inferencial. Todos los IC incluyen cero; no afirmar superioridad ni equivalencia. El porcentaje de comparadores usa denominador B0, no rival. La selección y el pool de datos reaprovechado limitan inferencia.

## Potencia condicionada a efectos activos
Potencia conjunta de cuatro efectos no estimable en el modelo seleccionado: dos son ceros por construcción. Simular promedios de bloques juntos sobre dos efectos F sin puentear folds, calibración max-t independiente de evaluación (5000+5000 simulaciones). Cobertura del escenario proxy 42/260 semanas 95.02%; no garantiza tamaño futuro. Margen exploratorio .5% (no aprobado): a cinco años (10.920 barras) probabilidad conjunta para ambos efectos de frecuencia: 1.18% si mejora común real 1%, 50.14% si mejora común 2%, 3.14% si efectos reales iguales a medias de desarrollo; equivalencia si cero 0/5000. NO se alcanza objetivo de potencia conjunta de 80% en cinco años con estos escenarios. No extrapolar ni elegir margen a posteriori. No se ajustó tamaño ni emitió pronósticos nuevos.

## Dictamen
Dinámica de frecuencia muestra señal prometedora pero débil e inestable, consistente en selección entre escalas y niveles. Mantener A10 candidato de desarrollo, no congelado. No nuevo modelo superior ni novedad certificada. Antes de E22.2 confirmatorio, literatura restringida completa, justificación margen, tamaño/potencia adecuada a pretensión científica, director, nuevas realizaciones y calendario fijo. No perseguir variantes en muestra ya consultada.
