# Auditoría inicial E0–E21
**25 diciembre 2026 | alcance documental, no réplica integral**
Base Git: 76df4047371f563698287545bf72305eb2f3236e. Árbol recursivo: 408 entradas (376 blobs), sin truncar. Se consultaron README raíz, docs/T03_models.md, docs/resultados.md, docs/plan.md, README E16–E21, plan E19, resultados y manifiestos archivados. No se reejecutaron optimizadores ni todos los cuadernos. Inventario Git adjunto; la verificación E21 previa cubrió 41 archivos. Panel E17 completo y E16-EQ 95 diciembre faltaban en E21; reconstrucción de ZIP Binance pendiente.
Datos spot, 4h sin solapamiento, n=3564 histórico; 546 extensión; 144 diciembre; 2154 validación 2024 y 3960 ajuste. 23 procedimientos (E0–E21 más E16-EQ). Calendarios previamente inspeccionados: exploratorios. E17 ya pondera regímenes, E6 ya es MS-GARCH. E18 ya especializa niveles. E19 periodicidad intradía; E20 frecuencia y gravedad; E21 seleccionó ablaciones retrospectivamente.
| Modelo | Arquitectura | Pinball 95 pb | Pinball 99 pb | Excedencias 95 | Excedencias 99 |
| --- | --- | --- | --- | --- | --- |
| E0 | GARCH-t | 11.273197 | 3.606359 | 216 | 36 |
| E1 | HS | 11.657793 | 3.716758 | 157 | 33 |
| E2 | AEWMA-t | 11.519458 | 3.614342 | 233 | 51 |
| E3 | GJR-GARCH-t | 11.269547 | 3.605102 | 217 | 36 |
| E4 | EGARCH-t | 11.234739 | 3.640575 | 200 | 30 |
| E5 | FIAPARCH-t | 11.203755 | 3.553655 | 196 | 33 |
| E6 | MS-GARCH-t | 11.189457 | 3.567637 | 185 | 33 |
| E7 | GAS-t | 11.264889 | 3.683107 | 188 | 33 |
| E8 | CAViaR-SAV | 11.210888 | 3.551335 | 173 | 33 |
| E9 | CAViaR-AS | 11.084838 | 3.506596 | 169 | 31 |
| E10 | GARCH-EVT | 11.217848 | 3.610733 | 178 | 36 |
| E11 | POT dinámico | 11.274648 | 3.624032 | 214 | 25 |
| E12 | CAViaR-EVT | 11.209205 | 3.576168 | 186 | 35 |
| E13 | Realized GARCH | 10.999752 | 3.362611 | 206 | 34 |
| E14 | HAR-QREG | 10.938638 | 3.386306 | 190 | 41 |
| E15 | Combinación convexa | 11.086619 | 3.529157 | 170 | 31 |
| E16 | Combinación de tres modelos | 10.962633 | 3.400991 | 184 | 31 |
| E16-EQ | Combinación equiponderada de tres modelos | 10.943301 | 3.360173 | 184 | 32 |
| E17 | Combinación por régimen | 10.936533 | 3.397496 | 186 | 33 |
| E18 | Especialización por nivel | 10.936533 | 3.360173 | 186 | 32 |
| E19 | HAR log-RV y periodicidad + HF | 10.095305 | 3.240841 | 178 | 49 |
| E20 | E19 + GPD frecuencia y gravedad | 10.119532 | 3.2634 | 180 | 42 |
| E21 | E19 + GPD estática 95 / frecuencia 99 | 10.094787 | 3.221898 | 181 | 42 |
## Resultados no favorables
E15 no demostró superioridad conjunta; E16-EQ apenas mejora a E13 al 99, E17 no gana significativamente frente E16-EQ, E18 comparte trayectorias, E19 gana frente a E18/E17/E16-EQ al 95 pero no al 99. E20 pierde contra E19 en el histórico y E21 no gana frente E19/E20 después de Holm. E21 95 es 0.9943505751982 × E19 antes de ordenar, de modo que no hay dinámica nueva. Al 99 frecuencia-only mejora 0.188% frente GPD estática y 0.7595% frente E19 recalibrado; Holm 0.506484 en ambos casos. No confundir ausencia de rechazo con equivalencia ni atribuir información externa. El histórico de E19: 178/49 excedencias, E21: 181/42, esperadas 178.2/35.64. Diciembre E21 19/4 de 144 esperadas 7.2/1.44; variabilidad y degradación.
| sample | level | rival | gain_bp | holm_p_one | ci_low_bp_42 | ci_high_bp_42 |
| --- | --- | --- | --- | --- | --- | --- |
| historical | 0.95 | E19 | 0.000518 | 0.56784 | -0.00535 | 0.006119 |
| historical | 0.95 | E20 | 0.024745 | 0.072652 | -0.000225 | 0.04854 |
| historical | 0.99 | E19 | 0.018943 | 0.56784 | -0.035433 | 0.093654 |
| historical | 0.99 | E20 | 0.041502 | 0.068223 | 0.004204 | 0.080798 |
| extension | 0.95 | E19 | 0.004373 | 0.534739 | -0.005257 | 0.013565 |
| extension | 0.95 | E20 | 0.028094 | 0.534739 | -0.025408 | 0.072151 |
| extension | 0.99 | E19 | 0.109776 | 0.534739 | -0.042084 | 0.341901 |
| extension | 0.99 | E20 | 0.009382 | 0.534739 | -0.046422 | 0.084753 |
| december | 0.95 | E19 | -0.082216 | 1.0 | -0.186393 | -0.00488 |
| december | 0.95 | E20 | -1.44952 | 1.0 | -4.095376 | 0.138314 |
| december | 0.99 | E19 | 1.00111 | 0.545187 | -0.180176 | 2.770244 |
| december | 0.99 | E20 | -0.901237 | 1.0 | -2.449205 | 0.129598 |
Los IC son puntuales, no simultáneos; las bandas descriptivas de margen no son TOST ni confirmación. Los cuatro IC históricos están dentro de ±0.10 pb, referencia descriptiva que ya existía, pero no todos en extensión y ninguno debe extrapolarse como equivalencia. Un 0.10 pb equivale a diferente mejora porcentual en cada nivel; no es rentabilidad.
