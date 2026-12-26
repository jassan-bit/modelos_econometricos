# Paper 5 — cierre experimental y preparación editorial sin revista asignada
Fecha: 26 de diciembre de 2026. Complementa, no sustituye retroactivamente, `REVISION_Q1_20261226.md`.

## Decisión
Por indicación del autor, mantener el modelo actual congelado y no seleccionar revista aún. Se retira el destino editorial provisional de los cuatro archivos LaTeX (manuscrito con autores, anónimo, portada y graphical abstract). La revisión conserva todas las referencias científicas a International Journal of Forecasting. No se han ejecutado experimentos, entrenamientos, simulaciones ni pronósticos nuevos. No se ha enviado el artículo a ninguna revista. No hay nueva búsqueda de significancia.

## Control de integridad del repositorio
Se compararon los árboles completos de Git en los commits 41821a95375c8cdf4b0ee68b87a440fad52f9147 (inmediatamente antes de la revisión editorial) y 25450fb546d5e59213aa929b1d8cc057f0e05852 (tras el respaldo del paper revisado). 545 y 554 blobs respectivamente; exactamente 10 rutas cambiadas, todas bajo paper5_manuscript/ (1 archivo actualizado, 9 añadidos). Cero rutas modificadas fuera de esa carpeta. Esta es una comprobación exacta por identidad de blobs Git, no una inferencia basada en nombres de archivos. Los modelos, predicciones, datos, parámetros, códigos y experimentos anteriores mantienen su identidad. La revisión de hoy es estrictamente documental.

## Literatura: evidencia adicional y alcance comprobable
No se consiguió acceso al texto íntegro de los cuatro trabajos más cercanos; el autor indica que por ahora tampoco dispone de acceso institucional a los PDF. Se contrastó material público del editor, preprints (registro/abstract) y documentación oficial de replicación. No se deducen detalles que no estén expuestos en esas fuentes ni se asegura una exclusividad universal del método.

| Estudio | Evidencia pública comprobada | Diferencia con el artículo | Acceso pendiente |
|---|---|---|---|
| Ke, Yang y Tan (2022), [Finance Research Letters 49, 103086](https://doi.org/10.1016/j.frl.2022.103086) | La introducción del editor describe una GPD cuyos parámetros de escala y forma evolucionan condicionalmente, y compara VaR bilateral con GARCH-EVT usando backtests y MCS. [Vista del editor](https://www.sciencedirect.com/science/article/pii/S1544612322003129). | Este paper trabaja con pérdidas spot BTCUSDT a cuatro horas, escala predecible con medidas de cinco minutos y una probabilidad de excedencia común; severidad GPD fija en la ablación. | Texto completo, verificación exacta de ecuaciones, muestra y protocolos. |
| Roy (2026; publicación online 2023), [Business Perspectives and Research 14(1), 9–25](https://doi.org/10.1177/22785337221148878) | Resumen del editor: EVT condicional intradía para cuatro criptomonedas; filtros ARMA-GARCH con variantes apARCH, EGARCH, CGARCH; contraste de distribuciones, VaR y ES. [Editor](https://journals.sagepub.com/doi/10.1177/22785337221148878). | No reclama introducir EVT intradía; el aporte focal es identificar la contribución incremental de adaptar la frecuencia, mediante control estático con escala y severidad emparejadas, más análisis de detectabilidad. | Acceso restringido, ecuaciones y calendario completos sin confirmar. |
| Patino y Peter (2023), [SSRN 4344049](https://doi.org/10.2139/ssrn.4344049) | Registro del working paper: Hawkes-POT y ACI-POT multivariados para BTC, ETH y LTC, intensidades de llegada variables, dependencia propia y cruzada, VaR intradía incluyendo nivel 99,9%. [Registro](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4344049). | Nuestro estudio no pretende introducir la dependencia temporal de extremos. El mecanismo es un estado univariado de frecuencia, acotado, de pérdidas estandarizadas, compartido por dos cuantiles, aplicado con escala congelada. | No se verificó publicación arbitrada ni texto entero; no afirmar que no existe una estructura matemática equivalente. |
| Bień-Barkowska y Herrera (2026), [International Journal of Forecasting 42(1), 61–84](https://doi.org/10.1016/j.ijforecast.2025.06.001) | Resumen, introducción y fragmentos del editor presentan SPOT discreto basado en procesos puntuales marcados y hazard discreto. [Editor](https://www.sciencedirect.com/science/article/pii/S0169207025000573). La [documentación de los autores](https://github.com/rodherrera/WhenToBeDiscrete_DataCodes) identifica cuatro índices bursátiles diarios y scripts de estimación SPOT y comparación GARCH. | El paper no reclama novedad por usar tiempo discreto ni frecuencia variable. Se diferencia por el objetivo específico de evaluar VaR Bitcoin 4h, medidas realizadas 5m, actualización de probabilidad acotada, severidad fija, ablación emparejada y análisis de precisión. | Se consultó documentación pública de reproducción, no se ejecutó su código ni se certificó equivalencia/diferencia de todas sus ecuaciones por falta del texto completo. |

Referencia de control de varianza: Glynn y Szechtman (2002), *Monte Carlo and Quasi-Monte Carlo Methods 2000*, pp. 27–49. [Página académica de Stanford](https://web.stanford.edu/~glynn/papers/2002/GSzechtman02.html) y [manuscrito de los autores](https://web.stanford.edu/~glynn/papers/2002/GSzechtman02.pdf) confirman la referencia y su pertinencia para control variado. El DOI 10.1007/978-3-642-56046-0_3 está registrado en fuentes secundarias, pero la resolución editorial no fue accesible; se conserva la referencia verificada institucional sin certificar el DOI editorial.

**Gap defendible:** estudio controlado del aporte incremental de la adaptación de probabilidad de excedencia de pérdidas estandarizadas en VaR 4h, usando escala de alta frecuencia y control de escala/severidad, con cuantificación explícita de la incertidumbre, potencia y límite de la reducción de varianza. La limitación de acceso bibliográfico está expresamente indicada en el manuscrito; no confundir diferencia de diseño con prueba de originalidad absoluta. Los resultados numéricos y las comparaciones externas no emparejadas no son sustituibles entre sí.

## Inventario de insumos crudos y reproducibilidad
Fuentes originales: `audit/sources_5m.csv` (44 ZIP mensuales); `e17/results/extension_sources.csv` (4 registros mensuales de 5 min, agosto duplicado e idéntico); `e17/results/daily_sources.csv` (24 registros diarios de 5 min). Se consideró solo el intervalo de cinco minutos; los registros de cuatro horas no forman parte de este inventario. Resultado: 72 registros / 71 fechas únicas, 47 meses enero 2023–noviembre 2026 y 24 días 1–24 diciembre 2026. Peso esperado 21.883.658 bytes; la duplicación agosto 2026 coincide en URL, tamaño y SHA-256. No faltan fechas, no hay fechas extra, los 71 registros tienen URL exacta del archivo y huella SHA-256 de 64 caracteres. Los ZIP no residen en el árbol Git consultado ni en la caché `.raw` local comprobada. No se verificó su disponibilidad HTTP individual hoy ni se recuperaron, por lo que no se afirma que todos los bytes originales estén aún accesibles aguas arriba.

El [repositorio oficial de Binance](https://github.com/binance/binance-public-data) documenta el archivo histórico público y el cambio de timestamps spot a microsegundos desde 2025-01-01, contemplado en `e19/data.py`. Sus condiciones de disponibilidad/distribución deben revisarse antes de redistribuir archivos originales; este paquete publica URLs y huellas, no copias crudas nuevas.

- `RAW_ARCHIVE_MANIFEST.csv`: lista normalizada íntegra de 71 rutas y SHA-256, derivada de los tres manifiestos sin modificar.
- `verify_archives_only.py`: comprobador de solo lectura, Python estándar (3.11+), sin red, extracción de ZIP ni datos procesados, modelos, parámetros o predicciones. Verificación de sintaxis y prueba en la caché actual: 0 presentes, 71 faltantes, 0 discrepancias observables (código de salida 1 esperado). No se confunde ausencia con corrupción.
- Cuando se recuperen los archivos exactos, depositarlos en una caché local y ejecutar:
  ```bash
  python paper5_manuscript/verify_archives_only.py --cache /ruta/a/zip_originales
  ```
  Debe dar 71 PASS y 0 MISSING/MISMATCH. Si algún hash no coincide, detenerse y registrar revisión upstream; nunca sobreescribir los manifiestos ni aceptar silenciosamente datos distintos. Después, la reproducción independiente desde cero requeriría una comprobación adicional autorizada; la verificación criptográfica por sí sola no reconstruye los observables ni prueba de nuevo la exactitud de los resultados.
- Se conservan `requirements.txt`, `environment-lock.txt`, parámetros, barras agregadas y pronósticos originales. Los controles deterministas anteriores desde observables de 4h están documentados en `AUDITORIA_CIENTIFICA_20261226.md`, `audit_frozen_20261226.py`, `editorial_diagnostics_20261226.py` y los manifiestos de los experimentos.
- La estimación de parámetros y el ranking histórico no cambiaron; no repetir los estudios de potencia ni ajustar para obtener significación.

## Preparación editorial
Se actualizó y verificó en el mismo [proyecto Overleaf](https://www.overleaf.com/project/6b2eccb1286293f5d5e14f60). En literatura, se precisa la diferencia frente a Ke (escala/forma variables), Roy (filtro ARMA-GARCH), Patino/Peter (intensidades multivariadas), y SPOT discreto (índices diarios y paquete de réplica). Se mantuvieron 42 referencias y 44 etiquetas: todas las citas resuelven; no hay referencias cruzadas faltantes. Las dos compilaciones principales finalizaron con 0 errores y 0 advertencias. Named 42 páginas, anónimo 40; el PDF anónimo no contiene los nombres completos, afiliaciones, correos ni enlaces a nuestro repositorio. La portada, graphical abstract y highlights permanecen separados para adaptar a la revista elegida más adelante. No se realizaron cambios en tablas, fórmulas, datos numéricos ni resultados.

### Integridad de versiones finales en Overleaf
| Objeto | SHA-256 |
|---|---|
| main.tex | b6612a8973371ffde494a1bf6e2ed49001775080f9a4c9448ce2e20a964b4413 |
| main_anonymous.tex | a2f856e1f947feec0d7baaa021b94ab352b072fc92d36b1568224ac299627706 |
| title_page_paper5.tex | ee8208187af4ca567a17b6288679b4c81d909f2ad306d832d3e1bb73fddfe1d5 |
| graphical_abstract_paper5.tex | a227bd7af6aabb24c81bd85ff24bbdd465e18ef9dc527c1dcdeba04dcd94e06f |
| PDF con autores | ba376949e7312f9c82cdaf9d968c54da800c8007ab3c1bcd68a05115dc3ffe04 |
| PDF anónimo | bd6d5368960e02d2abbfcd6d2447bb99b3ee6de0b7530b4b640852a86a4c1714 |
| Manifiesto normalizado | e5fe86f5fdfeef33615df79e25ef7cd3b1515ee09e3a75d46f42b70b1543e772 |

## Pendientes de envío (sin nuevos experimentos)
- [x] Experimentos/modelos/archivos congelados, comprobación de integridad Git.
- [x] Fuentes generales sin revista asignada, versión nombrada y anónima, portada, abstract gráfico, highlights.
- [x] Brecha estrecha demostrable y limitaciones de acceso reconocidas.
- [x] Inventario de 71 ZIP con huellas, verificación local preparada.
- [ ] Recuperar cuatro textos íntegros cuando haya acceso legítimo; la revisión pública ya es suficientemente informativa para discutir los mecanismos, pero no certifica novedad exhaustiva.
- [ ] Recuperar o localizar ZIP originales y revisar las huellas; por ahora no hay caché local. La cadena de reproducción independiente desde datos brutos no está certificada.
- [ ] Confirmación individual/consentimiento de coautores, CRediT, financiación, conflictos, ética si aplica, uso editorial de IA; no se han inventado declaraciones ni se ha contactado a los coautores. Usar COAUTHOR_APPROVAL_CHECKLIST.md.
- [ ] Elegir revista una vez concluida la revisión de coautores; entonces comprobar su guía actual, extensión, interlineado, formato de referencias, anonimización del paquete auxiliar, datos/código, política IA y requisitos editoriales. No aplicar reglas de una revista no elegida ni garantizar su aceptación.

**Estado:** desarrollo experimental cerrado, manuscrito consolidado y listo para revisión interna de coautores; preparación científica/documental sustancialmente completada, pero no listo para envío definitivo sin las confirmaciones anteriores. No se ha fabricado ninguna evidencia ni se pretende obtener significancia mediante reanálisis retrospectivo.
