# E22.2 — Evaluación de estabilidad y factibilidad confirmatoria
Paper 5: Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value.
 
**Resultado retrospectivo:** A10 se mantiene congelado. 1/24 en VaR95 y 7/24 en VaR99 en 4254 orígenes acumulados. Seis bandas simultáneas incluyen cero. No superioridad ni equivalencia demostradas. No datos prospectivos; puerta de confirmación cerrada. 
- [Informe científico](REPORT.md) · [Revisión bibliográfica y margen propuesto](BIBLIOGRAFIA.md) · [Plan archivado antes de evaluar](PLAN.md)
- [Ranking 24 procedimientos](ranking.csv) · [Métricas/regímenes y calibración](metrics.csv) · [POT](pot_calibration.csv) · [Intervalos](intervals.csv)
- [Pronósticos primarios](forecasts_primary.parquet) · [Sensibilidad preespecificada](forecasts_sensitivity.parquet) · [Potencia](power.csv) · [Tamaño simulado](power_size.csv)
- [Auditoría](audit.json) · [Prefijos](prefix_audit.csv) · [Reejecuciones](replication_checks.txt) · [SHA256](SHA256SUMS)
- [Figura PDF vectorial](stability_power.pdf) · [PNG](stability_power.png).
 
Reproducir desde raíz: `python e22_2/replay.py`, `python e22_2/power.py`, `python e22_2/plot.py`.
 
No modificar A10. Completar PDF restringidos, comparador próximo SPOT/RPOT y acuerdo del director sobre margen y diseño antes de abrir confirmación.
