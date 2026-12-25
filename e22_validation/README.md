# E22-S · Validación independiente (preparación, no activada)
Paper 5 — Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value.
 
Estado: candidato E22-A10 sensibilidad congelado, comparadores E19/E20/E21 fijos, **0 realizaciones independientes**, 6 hipótesis predeclaradas. No superioridad demostrada. Potencia condicional a 5 años con efectos observados = 0.82% (piloto calibrado, bloque 42, sin estrés); no diseño confirmatorio viable con los efectos históricos. El prototipo de emisión está desactivado. 
- [Plan previo](PLAN.md) · [Informe](REPORT.md) · [Corrección de calibración antes de simulación](CALIBRATION_PLAN.md)
- [Efectos históricos](historical_effects.csv) · [Matriz piloto pareada](pilot_differences.parquet)
- [Potencia inicial](power.csv) · [Tamaño inicial](size.csv) · [MDE inicial](mde.csv)
- [Potencia calibrada](calibrated_power.csv) · [Tamaño calibrado](calibrated_size.csv) · [MDE calibrado](calibrated_mde.csv) · [Manifest de calibraciones](calibration_manifest.csv)
- [Auditoría](audit.json) · [Prefijos](prefix_audit.csv) · [Huellas de entrada](INPUT_SHA256SUMS) · [Huellas de salida](SHA256SUMS)
- [Figura PDF](power_feasibility.pdf) · [PNG](power_feasibility.png)
 
Reproducir desde raíz: `python e22_validation/statistics.py`; `python e22_validation/power.py`; `python e22_validation/calibration.py`; `python e22_validation/audit.py`; `python e22_validation/collector.py --self-test`; `python e22_validation/plot.py`.
 
[Plantilla sin aprobación](ACTIVATION_TEMPLATE.json), [agregación](collector.py) y [operaciones prospectivas](operations.py). No activar sin nuevo commit aprobado con fecha, n, calibración, fuente, prueba de captura y recibos de tiempo verificados. Esta carpeta no contiene resultados de datos futuros.
