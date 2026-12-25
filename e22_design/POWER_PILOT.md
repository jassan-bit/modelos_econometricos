# Análisis de factibilidad estadística con controles archivados E20
**Exploratorio. No es potencia de E22 ni prueba independiente de superioridad.**
Se combinaron 8.508 filas de cada tabla E20 (4.254 orígenes × 2 niveles), verificación uno a uno por origen/nivel/split, pérdidas y pinball E20 archivados coincidentes, sin cruces raw/ordered en los cuatro controles. 3564 histórico, 546 extensión y 144 diciembre. A00=static, A10=hits_only, A01=severity_only, A11=E20. Las denominaciones son PROXY: E20 usó diferentes escalas/umbrales por nivel y un estado que multiplica exceso, no el mecanismo p_t y beta_t separado de E22. 
La ganancia factorial F y M promedian el efecto de cada componente en ambos estados del otro factor. F+M=ganancia total; interacción J=(S01-S11)-(S00-S10). Los 3 calendarios se conservan: 
| Muestra | VaR | F (%) | M (%) | Total (%) |
|---|---:|---:|---:|---:|
| Histórico | 95 | -0.1700 | -0.0751 | -0.2451 |
| Histórico | 99 | +0.0284 | -1.1258 | -1.0974 |
| Extensión | 95 | -0.3002 | +0.0175 | -0.2827 |
| Extensión | 99 | +2.0016 | +0.3840 | +2.3856 |
| Diciembre | 95 | +4.2541 | +0.9424 | +5.1965 |
| Diciembre | 99 | +7.9983 | +9.4760 | +17.4743 |

Los porcentajes corresponden a cada media A00 local (solo descriptivos), no a rendimiento financiero. En diciembre el modelo dinámico mejora frente al estático de E20, lo que no demuestra superioridad contra E19 ni señal persistente: solo 144 orígenes, 1.44 excedencias VaR99 esperadas. El panel E22 futuro usará denominador de desarrollo fijado, no el de la muestra evaluada.

## Simulación
Primer análisis: 441 escenarios de TOST/superioridad material con Holm. 5.000 réplicas por combinación, bloques 18/42/84, muestreo conjunto de promedios de ventanas contiguas (nunca cruza huecos), estandarización por A00 histórico fija, media centrada del pool, desviación de bloques por réplica y referencia t con m-1 grados de libertad. n múltiplo de tamaño bloque, redondeado hacia abajo; semilla determinista. Alternativas son desplazamientos hipotéticos no derivados de modelos nuevos. El diagnóstico de tamaño familiar en la frontera completa alcanza 7.98% para superioridad y 9.48% para equivalencia en algunos escenarios; no aprobar este método como inferencia final.
Segundo análisis: piloto max-|t|, dos flujos independientes de 5.000 simulaciones (calibración y evaluación), calibración del cuantil .95 max-|t| a partir del pool centrado, clasificación simultánea de cuatro efectos por intervalos. Exactitud empírica de cobertura simultánea sobre el mismo proxy entre 93.92% y 95.68%; no representa control de tamaño ante otra distribución o regímenes prospectivos. Diferentes de datos independientes. No hay entrenamiento ni ajuste del modelo. 
### Escenario ilustrativo: margen 0.50% (no aprobado), bloque 42
| Semanas | n | Mejora real común 1%: superioridad conjunta | Mejora real común 2%: superioridad conjunta | Efectos reales cero: equivalencia conjunta |
|---:|---:|---:|---:|---:|
| 52 | 2184 | 0.00% | 0.54% | 0.00% |
| 104 | 4368 | 0.00% | 2.92% | 0.00% |
| 156 | 6552 | 0.06% | 32.64% | 0.00% |
| 260 | 10920 | 0.58% | 80.58% | 0.00% |

A 260 semanas, alternativa común 2%, ganancias conjuntas 83.96% (18), 80.58% (42), 86.46% (84). En el mismo escenario de equivalencia real, frecuencia y magnitud al 95 alcanzan 100% cada una pero al 99 ambas 0/5000. No generalizar 0/5000 a probabilidad exactamente cero. En escenario mixto frecuencia 99 mejora 2% y demás equivalentes, la clasificación conjunta fue 0/5000 aun a cinco años (bloque 42). Esto evidencia limitación de la proxy, no pronóstico de desempeño E22. La prueba de 80% conjunto depende de la alternativa; no confundir hallazgo puntual de 2% con mejora esperada.
**Conclusión**: no es defendible congelar 5 años por estos resultados. Antes de datos nuevos, se requiere margen respaldado, simulación con dispersión E22 de desarrollo, verificación de tamaño bajo nulo (márgenes ±delta, varios patrones y dependencia), análisis de potencia a nivel de la afirmación primaria y regla de terminación. Los resultados E20 negativos e inestables se preservan. Si la precisión del 99% continúa insuficiente, la investigación debe declarar esa limitación o definir un objetivo confirmatorio viable antes del futuro, sin seleccionar a posteriori.

[Gráfico factorial](pilot_factorial.pdf) · [Gráfico de potencia](power_proxy.pdf).
