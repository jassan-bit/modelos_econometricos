# Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value
**Paper 5 · E22, decisión científica y diseño candidato v0.2. 25 de diciembre de 2026.**

Título declarativo aprobado por Jassan. E22 no entrenado, protocolo no congelado, sin datos prospectivos. La validación dirigida reduce el riesgo de solapamiento, pero no certifica primera contribución: revisar textos íntegros y bases bibliográficas licenciadas.

- [Validación de la brecha: 15 antecedentes próximos](VALIDACION_BRECHA.md)
- [Protocolo matemático y estadístico v0.2](PROTOCOL.md)
- [Potencia y auditoría piloto](POWER_PILOT.md)
- [Resultados factoriales E20 archivados](pilot_factorial.csv)
- [441 escenarios proxy de Holm, TOST y superioridad](power_proxy.csv)
- [Bandas simultáneas: simulación exploratoria](power_simultaneous.csv)
- [Código de ecuaciones y pruebas (solo sintéticas)](math_reference.py) · [log](synthetic_checks.txt)

## Decisión
Continuar diseño y evaluación de factibilidad. No justificar E22 como nuevo modelo EVT. Mantener escala y umbral comunes, misma distribución para ambos niveles, dos estados separados y controles compartidos. La potencia está limitada por el 99%. No entrenar ni congelar hasta aprobación de la brecha, margen, preanálisis y datos de desarrollo. Si los controles no permiten inferencia suficientemente precisa, conservar el resultado y reformular el alcance científico antes de abrir datos futuros.

## Reproducción
Desde raíz: `python e22_design/math_reference.py`, `python e22_design/power_proxy.py`, `python e22_design/power_simultaneous.py`, `python e22_design/plot.py`. Dependencias numpy, pandas, scipy, pyarrow, matplotlib. El pilotaje utiliza exclusivamente los pronósticos E20 previamente guardados; no reestima E20 ni E22. Semillas fijas. Huellas de entrada en INPUT_SHA256SUMS; huellas de archivos en SHA256SUMS. Los scripts de potencia no prueban capacidad del modelo E22, inferencia observacional únicamente condicional a dispersión archivada y alternativas desplazadas.
