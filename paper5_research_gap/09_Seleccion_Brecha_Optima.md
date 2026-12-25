# Priorización y decisión (provisional)
| ID | Brecha | Puntaje | Mejor rango sensibilidad | Peor rango sensibilidad |
| --- | --- | --- | --- | --- |
| G01 | Decisión por margen de utilidad y potencia, por cuantil | 84.5 | 1 | 1 |
| G02 | Ocurrencia frente a severidad bajo escala y umbral comunes | 79.5 | 2 | 2 |
| G04 | Robustez a cambios estructurales y abstención por incertidumbre | 74.5 | 3 | 4 |
| G03 | Coherencia y calibración simultánea de VaR 95/99 | 73.5 | 3 | 4 |
| G05 | Incertidumbre paramétrica de GPD y selección de umbral | 72.5 | 5 | 5 |
| G14 | Backtesting de duraciones y tamaño en muestras pequeñas | 70.0 | 5 | 6 |
| G06 | Especialización por nivel de confianza | 66.0 | 7 | 7 |
| G15 | Reproducción transparente de panel de modelos | 65.0 | 8 | 9 |
| G07 | Selección causal de umbral POT | 64.5 | 8 | 10 |
| G10 | Severidad dinámica y riesgo de cola | 63.5 | 10 | 11 |
| G13 | Aporte incremental de información externa | 63.0 | 10 | 15 |
| G11 | VaR-ES conjunto a cuatro horas | 61.0 | 12 | 13 |
| G12 | Periodicidad intradía y días de semana | 61.0 | 9 | 13 |
| G09 | Calibración dinámica por frecuencia | 60.0 | 12 | 14 |
| G08 | Regímenes de volatilidad y combinación | 57.5 | 14 | 15 |
Puntajes 0–10 son juicio analítico, no evidencia empírica de publicación. Justificación por fila: antecedentes, resultados propios, prueba y limitación. 0 = no viable/antecedente exacto, 5 = parcial/condicionado, 10 = soporte fuerte; se penaliza solapamiento directo, evidencia no independiente y poder limitado. Ponderaciones 20/15/15/10/10/10/10/5/5; 20 escenarios (base, igualitaria, ±25% una a una, normalizadas). No se interpreta como probabilidad Q1. Los cinco primeros son provisionales y deben someterse a revisión del director.
## Brecha candidata
**¿Cuándo la dinámica residual de cola añade utilidad predictiva económicamente relevante, más allá de recalibración estática y escala intradía, para VaR 95/99 y bajo escasez de extremos?** La dificultad real es distinguir equivalencia práctica, imprecisión y superioridad con datos dependientes. No se afirma que literatura ignore ninguno de esos componentes. El foco combina G01 y G02 en un diseño anidado de controles y pruebas de utilidad.
A: artículo exploratorio con E0–E21 (viable y honesto, novedad limitada si solo ranking). B: E22 régimen (no autorizar; E17 y Franco-Hotta se solapan). C: reformulación orientada a utilidad y discriminación de mecanismos (recomendada). No entrenar nueva arquitectura ahora. Proponer E22-A como auditoría de información incremental y diseño, no modelo entrenado.
Título provisional: **Does dynamic tail modeling add practically relevant information to intraday Bitcoin Value-at-Risk? A power-aware evaluation at the 95% and 99% levels**.
Aporte matemático candidato: identidad de escala y sensibilidad explícita de la función de cuantiles a probabilidad/escala/forma, score censurado coherente de ocurrencia y magnitud, comparación de utilidad por márgenes. Todo debe referenciar teoría previa. Contribución econométrica empírica: aislar valor de mecanismos bajo el mismo filtro y umbral. Contribución estadística: decisiones preespecificadas e incertidumbre robusta a dependencia. Impacto: evitar complejidad no justificada y alertar sobre cola escasa, no garantía de reducir pérdidas monetarias.
