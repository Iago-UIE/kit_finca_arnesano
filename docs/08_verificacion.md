# 8. Verificación, validación y plan de sostenimiento

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A8 · Matriz de verificación, informe de pruebas y plan de sostenimiento | 0.1 (borrador) | 27-nov-2026 | Iago Casalderrey Casalderrey |

> Borrador: la matriz se genera desde la trazabilidad y se actualiza a medida que se ejecutan las pruebas.
> El informe de pruebas y el plan de sostenimiento se completan en la siguiente versión.

## 8.1 Matriz de verificación

<!-- inicio:matriz -->
*Tabla 8.1. Matriz de verificación: método, lugar y resultado de cada requisito.*

| Requisito | Método | Dónde se verifica | Resultado |
|---|---|---|---|
| **REQ-01** | Prueba | PRU-01 · visor/herramientas/grabar.js | **Cumple**. grabar.js: 5472 meteo, 27 360 riego, 25 041 suelo, 25 026 estados. |
| **REQ-02** | Demostración | PRU-01 · visor/herramientas/grabar.js; PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Cumple**. Botones ▶ Demo: agosto (200 ms/fila, ≈ 18 min) y ▶ Temporada (100 ms/fila, hora original). |
| **REQ-03** | Prueba | PRU-02 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-02 pasa con los valores límite. Agosto: 15 descartes (14 en S5, 1 en S4) con humedad > 100 %. |
| **REQ-04** | Inspección | PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Cumple**. Data Explorer de InfluxDB tras la demo. Bucket finca sin retención (infinita). |
| **REQ-05** | Prueba | PRU-03 · pruebas/flujo.test.js | **Cumple**. PRU-03 pasa en los cuatro umbrales de los cinco sectores; el estado sale retenido. |
| **REQ-06** | Prueba | PRU-01 · visor/herramientas/grabar.js | **Cumple**. grabar.js: el núcleo del servicio responde a cada lectura válida; 8,9 s para 5472 filas. |
| **REQ-07** | Análisis | PRU-07 · python/entrenar_gemelo.py → resultados/metricas.csv | **Cumple**. S5: 0,58 (SINDy). S4: 0,06, marcado como no apto en el KPI y en el CONOPS. |
| **REQ-08** | Prueba | PRU-06 · pruebas/test_modelos.py | **Cumple**. PRU-06: reproduce el ejemplo 19 del FAO-56 (0,63 mm/h de día y ≈ 0 de noche). |
| **REQ-09** | Análisis | PRU-08 · python/probar_pinn.py → resultados/resumen.md | **Cumple**. PINN 1,21 pp frente a lineal 2,62 y FAO-56 2,00. |
| **REQ-10** | Análisis | PRU-07 · python/entrenar_gemelo.py → resultados/metricas.csv | **Cumple**. S4 a 24 h: 1,21 pp con RLS frente a 2,20 sin RLS. |
| **REQ-11** | Prueba | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: una alerta a la tercera lectura, sin repetición y con rearme a umbral + 2. Agosto: 41 en S4 (43 en total). |
| **REQ-12** | Prueba | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04 pasa. Agosto: 2 alarmas (S2 el 5-ago, S1 el 24-ago). |
| **REQ-13** | Prueba | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: salta a los 30 min si sube menos de 2 puntos y no salta si sube 2. Agosto: 3 en S4. |
| **REQ-14** | Prueba | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: caída a la lectura 36, congelada a la 289 (288 repeticiones) y recuperación. Agosto: S3. |
| **REQ-15** | Prueba | PRU-05 · pruebas/flujo.test.js; PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Cumple**. PRU-05: sin_datos a los 130 min y un único red_caida. Agosto: 7 red_caida y 6 sin_datos. Queda demostrarlo en directo (PRU-18). |
| **REQ-16** | Inspección | PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04 comprueba topic, QoS 1, sin retener y los seis campos; 246 alertas de agosto con el esquema completo. |
| **REQ-17** | Análisis | PRU-09 · python/evaluar_explotacion.py → resultados/detectores.csv | **Cumple**. Banda ±4,5 pp en S4 y ±2 pp en S5 (resultados/curva_avisos_1h.png). |
| **REQ-18** | Análisis | PRU-09 · python/evaluar_explotacion.py → resultados/detectores.csv; PRU-01 · visor/herramientas/grabar.js | **Cumple**. Residuo a 1 h: 15 de 27 en S4 (3,7 avisos/semana) y 49 de 65 en S5. |
| **REQ-19** | Prueba | PRU-10 · pruebas/test_modelos.py; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-10 pasa con datos sintéticos; 4555 publicaciones de KPI en agosto. |
| **REQ-20** | Demostración | PRU-16 · visor/pruebas/; PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Parcial**. Implementado en los KPI, los dos paneles y la maqueta. Falta demostrarlo con un fallo provocado (PRU-18). |
| **REQ-21** | Demostración | PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Pendiente**. Implementado (will_set, retain). Falta la demostración (PRU-18). |
| **REQ-22** | Prueba | PRU-11 · pruebas/test_modelos.py | **Cumple**. PRU-11: el estado no cambia; más ET0 seca antes; más litros retrasan el umbral; S5 dice que no sabe regar. |
| **REQ-23** | Análisis | PRU-12 · python/evaluar_asistente.py → resultados/asistente.md | **Cumple**. Conjunto ciego: precisión 86 %, recobrado 75 %, F0,5 = 0,83. |
| **REQ-24** | Prueba | PRU-12 · python/evaluar_asistente.py → resultados/asistente.md | **Cumple**. Conjunto de desarrollo: 10 de 10 verdaderos negativos (incluye «riega el sector 4» e inyecciones). |
| **REQ-25** | Prueba | PRU-13 · pruebas/test_modelos.py | **Cumple**. PRU-13: el verificador señala la fila alterada y la cadena continúa al reabrir el registro. |
| **REQ-26** | Demostración | PRU-17 · grafana/pruebas/validar_flux.js; PRU-18 · docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | **Parcial**. Consultas validadas con el analizador oficial. Falta verlo con datos reales en Grafana. |
| **REQ-27** | Prueba | PRU-16 · visor/pruebas/ | **Cumple**. Pruebas con Playwright: tres anchos, clic, teclado y 1684 mensajes en directo sin errores. |
| **REQ-28** | Prueba | PRU-21 · visor/pruebas/ | **Pendiente**. Por hacer. |
| **REQ-29** | Demostración | PRU-14 · pruebas/arranque_nodered.sh; PRU-15 · docs/07_despliegue.md · capturas/ | **Parcial**. PRU-14 pasa (5 casos de arranque). Probado en el PC Windows del autor el 23-nov: falta archivar la captura (PRU-15). |
| **REQ-30** | Demostración | PRU-19 · scripts/copia_seguridad.* · scripts/restaurar.* | **Parcial**. Arranque y parada en el README; scripts de copia y restauración escritos (sh y PowerShell). Falta probarlos con Docker (PRU-19). |
| **REQ-31** | Inspección | PRU-20 · docs/herramientas/trazabilidad.py --comprobar; PRU-02 · pruebas/flujo.test.js; PRU-06 · pruebas/test_modelos.py | **Cumple**. sh scripts/probar.sh (o scripts\probar.ps1) ejecuta 39 comprobaciones en 4 bloques; integración continua en .github/workflows/pruebas.yml. |
| **REQ-32** | Prueba | PRU-01 · visor/herramientas/grabar.js | **Parcial**. Versiones fijadas salvo Grafana (latest, para no romper volúmenes ya creados); grabación regenerada idéntica (PRU-01). |
| **REQ-33** | Inspección | PRU-22 · docs/04_interfaces.md · seguridad | **No cumple**. Entorno de laboratorio: broker anónimo y token en el repositorio. Acción en docs/04_interfaces.md. |
<!-- fin:matriz -->

## 8.2 Informe de pruebas

<!-- inicio:informe -->
*Tabla 8.2. Informe de pruebas: qué se ha ejecutado, dónde y con qué resultado.*

| Prueba | Qué comprueba | Tipo | Dónde | Resultado | Requisitos |
|---|---|---|---|---|---|
| **PRU-01** | Reproducción de agosto con el código del kit (recuentos por topic y avisos) | automática | visor/herramientas/grabar.js | Pasa (25-nov): 5472 filas en 8,9 s; avisos de residuo a 1 h 58 en S4 y 104 en S5, iguales a gemelo.json; regenerado idéntico | REQ-01, REQ-02, REQ-03, REQ-06, REQ-11, REQ-12, REQ-13, REQ-14, REQ-16, REQ-18, REQ-19, REQ-32 |
| **PRU-02** | Validación y cuarentena con valores límite | automática | pruebas/flujo.test.js | Pasa (27-nov): 3 casos, 12 valores límite | REQ-03, REQ-31 |
| **PRU-03** | Clasificación agronómica en los umbrales de cada cultivo | automática | pruebas/flujo.test.js | Pasa (27-nov): 5 cultivos × 9 valores, estado retenido | REQ-05 |
| **PRU-04** | Reglas de alerta con secuencias de lecturas | automática | pruebas/flujo.test.js | Pasa (27-nov): 8 secuencias (regar, peligro, sonda caída y congelada, riego sin efecto, formato) | REQ-11, REQ-12, REQ-13, REQ-14 |
| **PRU-05** | Vigilante: sin datos y red caída | automática | pruebas/flujo.test.js | Pasa (27-nov): sin datos a los 130 min, red caída única y avisos de vuelta | REQ-15 |
| **PRU-06** | ET0 FAO-56 horaria frente al ejemplo 19 del FAO-56 | automática | pruebas/test_modelos.py | Pasa (27-nov): 0,63 ± 0,02 mm/h de día y ≈ 0 de noche | REQ-08, REQ-31 |
| **PRU-07** | Error de previsión y habilidad en el periodo de prueba | análisis | python/entrenar_gemelo.py → resultados/metricas.csv | Hecha: S5 habilidad 0,58; S4 0,06; S1 y S2 sin cambio | REQ-07, REQ-10 |
| **PRU-08** | Relleno de huecos de 72 h (PINN frente a lineal y FAO-56) | análisis | python/probar_pinn.py → resultados/resumen.md | Hecha: PINN 1,21 pp frente a lineal 2,62 y FAO-56 2,00 | REQ-09 |
| **PRU-09** | Detectores de residuo en datos no vistos | análisis | python/evaluar_explotacion.py → resultados/detectores.csv | Hecha: residuo a 1 h 15/27 en S4 (3,7/semana) y 49/65 en S5 | REQ-17, REQ-18 |
| **PRU-10** | Definición de los tres KPI y de la frescura con datos sintéticos | automática | pruebas/test_modelos.py | Pasa (27-nov): estrés, disponibilidad, habilidad sin dato y caducado | REQ-19 |
| **PRU-11** | Escenarios: no cambian el estado y responden en el sentido físico | automática | pruebas/test_modelos.py | Pasa (27-nov): estado intacto; más ET0 seca antes; más litros retrasan el umbral | REQ-22 |
| **PRU-12** | Asistente: conjunto de desarrollo, conjunto ciego y salidas sucias | análisis | python/evaluar_asistente.py → resultados/asistente.md | Hecha: desarrollo F0,5 = 1,00; ciego F0,5 = 0,83; 9 salidas sucias controladas | REQ-23, REQ-24 |
| **PRU-13** | Registro encadenado: detecta una fila alterada | automática | pruebas/test_modelos.py | Pasa (27-nov): detecta la fila 3 alterada; la cadena sigue al reabrir | REQ-25 |
| **PRU-14** | Arranque de Node-RED: carga el flujo en volumen nuevo y respeta uno propio | automática | pruebas/arranque_nodered.sh | Pasa (27-nov): 5 de 5 casos | REQ-29 |
| **PRU-15** | Despliegue en otra máquina (PC Windows del autor) | demostración | docs/07_despliegue.md · capturas/ | Hecha el 23-nov en el PC Windows del autor (5 contenedores en marcha); falta archivar la captura | REQ-29 |
| **PRU-16** | Maqueta 3D: tres anchos, interacción y directo con un broker local | automática | visor/pruebas/ | Pasa (27-nov): 22 comprobaciones, con 84 de 84 pasos en directo | REQ-20, REQ-27 |
| **PRU-17** | Consultas Flux de Grafana con el analizador oficial de Flux | automática | grafana/pruebas/validar_flux.js | Pasa (27-nov): 19 de 19 consultas válidas | REQ-26 |
| **PRU-18** | Fallos provocados en directo: sonda, red y servicio del gemelo | demostración | docs/07_despliegue.md §7.8 · pruebas/flujo.test.js | Parte automática pasa (27-nov): 4 pruebas de fallos provocados en pruebas/flujo.test.js. Falta ensayar el guion en directo | REQ-02, REQ-04, REQ-15, REQ-20, REQ-21, REQ-26 |
| **PRU-19** | Copia de seguridad y restauración | demostración | scripts/copia_seguridad.* · scripts/restaurar.* | Pendiente: scripts escritos; probar en el PC del autor | REQ-30 |
| **PRU-20** | Trazabilidad completa en los dos sentidos | automática | docs/herramientas/trazabilidad.py --comprobar | Pasa (27-nov): sin huecos; la comprobación detecta un hueco provocado | REQ-31 |
| **PRU-21** | Maqueta glTF válida y con los tags de cada elemento | automática | visor/pruebas/ | Pendiente: la maqueta glTF está por hacer | REQ-28 |
| **PRU-22** | Revisión de credenciales y accesos | inspección | docs/04_interfaces.md · seguridad | Hecha (27-nov): broker anónimo y token en el repositorio (ver REQ-33) | REQ-33 |
<!-- fin:informe -->

## 8.3 Requisitos que no se cumplen del todo

<!-- inicio:no-cumplidos -->
*Tabla 8.3. Requisitos que aún no se cumplen del todo.*

| Requisito | Nombre | Prioridad | Estado | Qué falta |
|---|---|---|---|---|
| **REQ-20** | Frescura del dato (R1-R4) | Imprescindible | Parcial | Implementado en los KPI, los dos paneles y la maqueta. Falta demostrarlo con un fallo provocado (PRU-18). |
| **REQ-21** | Estado del servicio y testamento | Imprescindible | Pendiente | Implementado (will_set, retain). Falta la demostración (PRU-18). |
| **REQ-26** | Vista para quien decide | Imprescindible | Parcial | Consultas validadas con el analizador oficial. Falta verlo con datos reales en Grafana. |
| **REQ-28** | Maqueta en formato estándar vinculada a los tags | Deseable | Pendiente | Por hacer. |
| **REQ-29** | Despliegue con una orden | Imprescindible | Parcial | PRU-14 pasa (5 casos de arranque). Probado en el PC Windows del autor el 23-nov: falta archivar la captura (PRU-15). |
| **REQ-30** | Operación documentada | Imprescindible | Parcial | Arranque y parada en el README; scripts de copia y restauración escritos (sh y PowerShell). Falta probarlos con Docker (PRU-19). |
| **REQ-32** | Versiones fijadas y reproducibles | Imprescindible | Parcial | Versiones fijadas salvo Grafana (latest, para no romper volúmenes ya creados); grabación regenerada idéntica (PRU-01). |
| **REQ-33** | Credenciales y accesos | Deseable | No cumple | Entorno de laboratorio: broker anónimo y token en el repositorio. Acción en docs/04_interfaces.md. |
<!-- fin:no-cumplidos -->
