# E22-S — filtro analítico de potencia y revisión inicial
2026-12-25. No ajustes, GPU, créditos ni nuevas simulaciones. E23 suspendido.
Fuentes: ../e22_validation/historical_effects.csv, calibrated_power.csv, calibration.py, REPORT.md; ../e22_2/intervals.csv. Se recuperó pilot_differences.parquet en base64 (531335 caracteres), pero no se decodificó en entorno analítico; no se verificaron hashes binarios ni se estimó varianza empírica nueva.
## P1/P6: filtro cuantitativo
Delta E21_99 = 0.0005723130526131825 pb. Bajo aproximación normal unilateral nivel .05, efecto verdadero igual al histórico y varianza de largo plazo estable, potencia marginal .8 exige SE <= Delta/(1.64485362695+.84162123357)=.000230170456 pb. Es condición necesaria dentro de esa aproximación para potencia conjunta, no suficiente ni cota universal.
n, máxima desviación de largo plazo, máxima varianza de largo plazo:
1092,.00760608,.000057852455
2184,.01075662,.000115704910
4368,.01521216,.000231409821
6552,.01863102,.000347114731
10920,.02405254,.000578524552
Reducción necesaria respecto a varianza real V: max(0,1-Vmax/V); V no estimada aquí. No confundir con varianza marginal.
Piloto calibrado existente bloque 42 estrés 1, 5000 réplicas, potencia marginal E21_99 con Holm a 1/2/3/5/10/20/30 años: 1.44/1.64/1.88/2.50/3.60/3.92/3.54%. Conjunta: .24/.42/.80/.82/1.96/2.30/2.58%. No repetir.
## P2/P4: revisión focalizada
Coroneo e Iacone (2025), International Journal of Forecasting, DOI 10.1016/j.ijforecast.2024.11.003: dependencia fuerte puede reducir potencia y distorsionar tamaño. Coroneo, Iacone y Profumo (2024), IJF, DOI 10.1016/j.ijforecast.2023.12.007: fixed-b/fixed-m para densidades, no prueba directa de mejora VaR. Se consultaron resúmenes/extractos, no revisión exhaustiva.
IUT: H0 unión de H0_j: mu_j<=0; H1 intersección mu_j>0. Rechazar si max(p_j)<=.05 controla error de la afirmación conjunta si cada p marginal es válido, sin independencia. No controla afirmaciones individuales; mantener Holm original y no modificar retrospectivamente. Potencia conjunta <= mínima marginal; no puede compensar por sí solo efecto diminuto. Romano-Wolf requiere calibración conjunta y supuestos.
Control variates: E[d-beta'(Z-muZ)]=E[d] si beta fijo y muZ es media poblacional pertinente; centrar en media de la misma muestra con beta fijo deja media intacta. Media estimada externa requiere incorporar incertidumbre y estabilidad. No usar media histórica como conocida. Identidad exacta de pinball: d=integral entre qS y qR de (1{L<=u}-c)du; separar componente predecible no autoriza restarlo sin preservar esperanza.
## Gate
No se acredita 80% ni superioridad confirmatoria. No seleccionar método por p retrospectivo. P1 empírico pendiente de acceso analítico al parquet; P3 requiere controles de media válida; P5 simulación no iniciada. Conservar E22-S, E23 suspendido, no activar colección. El informe original establece 0 observaciones prospectivas y procedimiento aún no certificado. No hay nuevo resultado confirmatorio.
