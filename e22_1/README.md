# E22.1 — Selección y evaluación de desarrollo
**Paper 5: Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value.**

- [Plan previo registrado](PLAN.md) · [Revisión bibliográfica parcial](BIBLIOGRAFIA.md)
- [Informe científico](REPORT.md) · [Tabla completa](summary.csv) · [Seis bloques](fold_metrics.csv) · [Rejilla](grid.csv) · [Diagnósticos POT](tail_parameters.csv) · [Selección](selection.json)
- [Intervalos exploratorios](conditional_intervals.csv) · [Potencia condicional](conditional_power.csv) · [Figura PDF](figure_development.pdf)
- [Pronósticos completos escala principal](forecasts_primary.parquet) · [Sensibilidad](forecasts_sensitivity.parquet) · [Mapa de alias](archive_manifest.json)
- [Parámetros candidatos finales de desarrollo](final_development_parameters.json.gz) · [Factores B2](benchmark_factors.csv) · [Auditoría](audit.json) · [Prueba de réplica](replay_integrity.txt)

A10 seleccionado en ambas escalas, eta de gravedad nula; no hay superioridad confirmada. No se accedió a los datos de 2025/26 en el ajuste. Los archivos compactos guardan cada pronóstico distinto con precisión float64; restauran las columnas exactamente duplicadas por alias. Pérdidas, hits y efectos se recalculan con los cuantiles y realizaciones preservados. La matriz completa densa y el JSON no comprimido se regeneran localmente; no se publican duplicados. Parámetros finales candidatos, no freeze.

## Reproducción
Desde raíz ejecutar sha256sum -c e22_1/PREFIT_SHA256SUMS; python e22_1/fit_development.py; python e22_1/inference_development.py; python e22_1/archive.py; python e22_1/plot.py. Pronósticos de 2024 únicamente; todos los resultados desfavorables se incluyen. El script de ajuste incorpora almacenamiento adicional de factores y escala por fold durante la réplica, sin modificar reglas ni resultados verificados.
