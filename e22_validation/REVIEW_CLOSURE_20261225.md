# E22-S — revisión documental de cierre (2026-12-25)

Se localizaron e22_1, e22_2 y e22_validation mediante árbol Git completo. Se revisaron REPORT.md de e22_2 y e22_validation, audit.json, historical_effects.csv, calibrated_power.csv y calibrated_mde.csv. No se ejecutaron simulaciones ni modelos; no se verificaron independientemente los hashes binarios.

E22-S congelado: 4254 orígenes históricos seleccionados retrospectivamente, pinball 10.578424929627337 y 3.4631761041852864. Ganancias vs E19 0.906819%/1.826179%, E20 0.693401%/0.174080%, E21 0.923409%/0.016523%. Auditoría archivada: 0 ajustes, 9 pruebas de prefijo exactas, 0 observaciones prospectivas, NOT_ACTIVATED.

Potencia calibrada condicional (42 barras, estrés 1, 5000 réplicas, seis contrastes E19/E20/E21 × 95/99): efectos históricos 1/3/5/10/30 años = 0.24/0.80/0.82/1.96/2.58%. MDE común para 80% a 1/3/5 años = 3.039/1.868/1.393%. No hay horizonte viable en rejilla bajo efectos históricos. FWER parcial calibrado máximo 5.66%, método aún no certificado. No p confirmatorios. La familia original de seis se conserva; no sustituir por ocho retrospectivamente. E22-A10 principal es referencia descriptiva adicional.

Decisión recomendada: cerrar evaluación de factibilidad como negativa para superioridad conjunta, conservar E22-S como candidato numérico exploratorio, no activar recolección ni repetir potencia. E23 sigue suspendido hasta autorización explícita. Pendientes de publicación: revisión bibliográfica restringida y benchmark moderno SPOT/RPOT señalados en informes originales; no se afirma cierre editorial ni superioridad estadística. No se modificaron modelos ni archivos previos. Cero créditos Colab.
