# Dynamic tail modeling for intraday Bitcoin Value-at-Risk forecasting: An assessment of incremental predictive value

Paper 5 | criba de brecha y propuesta de protocolo
25 diciembre 2026. **Borrador de decisión. E22 no entrenado.**
Registros: 66 candidatos bibliográficos (30 heredados + 36 nuevos), niveles de evidencia explícitos, no revisión sistemática ni 60 textos íntegros. Fuentes públicas; Scopus/WoS/JCR no verificados.
[Auditoría](01_Auditoria_E1_E21.md) | [Matriz experimental](01_Matriz_Experimentos.csv) | [Registro de búsquedas](03_Registro_Busquedas.csv) | [Literatura](04_Matriz_Literatura.csv) | [Brechas](06_Clasificacion_Brechas.csv) | [Comparación](07_Comparacion_Estado_Arte.md) | [Selección](09_Seleccion_Brecha_Optima.md) | [Matemática](10_Formulacion_Matematica.md) | [Protocolo](11_Protocolo_Experimental_Confirmatorio.md) | [Revisor](12_Evaluacion_Revisor_Q1.md)
Recomendación: G01+G02, evaluación de valor incremental con escala común, descomposición, margen y potencia, no otra combinación por régimen. Validación independiente y aprobación del director pendientes.
Para regenerar datos y gráficos: python paper5_research_gap/build.py (requiere pandas, numpy, matplotlib y fuente histórica incluida en Git). Las matrices XLSX y el informe se exportan por separado; CSV canónico. No se modificaron resultados E0–E21.

## Artefactos de lectura y edición
[Informe PDF](14_Informe_Cientifico_Final.pdf) · [Matriz de literatura XLSX](04_Matriz_Literatura.xlsx) · [Matriz multicriterio XLSX](05_Matriz_Brechas_Cientificas.xlsx) · [Cinco propuestas](08_Cinco_Propuestas_Cientificas.md) · [Bibliografía provisional BibTeX](13_Referencias.bib) · [Prompt original](Prompt_maestro.md). Para el informe ejecutar `python paper5_research_gap/report.py` después de build.py; para recrear las hojas (requiere @oai/artifact-tool), `node paper5_research_gap/build_xlsx.mjs` con el JSON de datos adjunto. Los datos de las hojas son una instantánea de los CSV canónicos; no confundir la valoración multicriterio con probabilidad de publicación.

**Actualización aprobada:** [Validación de la brecha y diseño E22 v0.2](../e22_design/README.md). El presente informe conserva la auditoría de base; el suplemento contiene nuevas fuentes, correcciones bibliográficas, revisión del diseño y análisis piloto. No se entrenó E22.
