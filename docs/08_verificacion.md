# 8. Verificación, validación y plan de sostenimiento

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A8 · Matriz de verificación, informe de pruebas y plan de sostenimiento | 1.7 | 9-dic-2026 | Iago Casalderrey Casalderrey |

**Convención.** En este capítulo, **✔ comprobado** significa que se ejecutó y se vio el resultado, con su fecha.
**Sin ejecutar** significa que está escrito pero no se ha probado en esa pieza. Lo que solo está diseñado no
cuenta como hecho. Las tablas 8.1 a 8.3 se generan desde `docs/trazabilidad/trazabilidad.yaml`. Como pide la
guía [22], la matriz da para cada requisito el método, el lugar y el resultado. El lugar es el **entorno de
desarrollo** (pruebas automáticas y análisis en el ordenador del autor) o el **laboratorio con el activo
simulado** (la cadena entera en marcha, con el registro de 2025 reproducido como si fuera la finca). Nada se ha
verificado en operación.

## 8.1 Matriz de verificación

<!-- inicio:matriz -->
*Tabla 8.1. Matriz de verificación: método, lugar y resultado de cada requisito.*

| Requisito | Método | Lugar | Pruebas y dónde están | Resultado |
|---|---|---|---|---|
| **REQ-0001** | Test | Entorno de desarrollo (PRU-01) · Laboratorio con el activo simulado (PRU-25) | PRU-01 · visor/herramientas/grabar.js; PRU-25 · docs/08_verificacion.md §8.4 | **Cumple**. grabar.js: 5472 meteo, 27 360 riego, 25 041 suelo, 25 026 estados. En vivo (3-dic y 4-dic): los mismos mensajes de sensores, idénticos uno a uno. |
| **REQ-0002** | Demostración | Entorno de desarrollo (PRU-01) · Laboratorio con el activo simulado (PRU-18) | PRU-01 · visor/herramientas/grabar.js; PRU-18 · docs/08_verificacion.md §8.4 · pruebas/flujo.test.js | **Cumple**. Medido el 3-dic: 5472 filas en 18 min 24 s, con 200,2 ms por fila (p95: 201,4). Con la temporada completa, Node-RED escribe cada punto con su hora de 2025 pasada a UTC (2025-02-09 00:00 local = 2025-02-08 23:00 UTC). |
| **REQ-0003** | Test | Entorno de desarrollo (PRU-02, PRU-01) | PRU-02 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-02 pasa con los valores límite. Agosto: 15 descartes (14 en S5, 1 en S4) con humedad > 100 %. |
| **REQ-0004** | Inspección | Laboratorio con el activo simulado (PRU-25, PRU-26) | PRU-25 · docs/08_verificacion.md §8.4; PRU-26 · python/verificar.py | **Cumple**. En InfluxDB real (PC del autor, 3-dic, PRU-26): suelo, riego, meteo e invernadero reciben puntos y las consultas por sector devuelven los cinco. En los 40 s de esa comprobación no hubo ninguna lectura apartada (en agosto entero son 15, vistas contra la API de escritura, PRU-25). El 9-dic, en InfluxDB real (portátil del autor, figura 8.9): la medida calidad tiene las lecturas al 101 % de esa hora, con su sector y su motivo (§8.4.10). La retención, por configuración: el bucket se crea sin DOCKER_INFLUXDB_INIT_RETENTION, es decir, sin caducidad. |
| **REQ-0005** | Test | Entorno de desarrollo (PRU-03) | PRU-03 · pruebas/flujo.test.js | **Cumple**. PRU-03 pasa en los cuatro umbrales de los cinco sectores; el estado sale retenido. |
| **REQ-0006** | Test | Entorno de desarrollo (PRU-01, PRU-29) · Laboratorio con el activo simulado (PRU-25) | PRU-01 · visor/herramientas/grabar.js; PRU-25 · docs/08_verificacion.md §8.4; PRU-29 · pruebas/test_modelos.py | **Cumple**. 19 977 salidas para 19 977 lecturas válidas. En vivo: 43 ms de mediana, 48 ms en el p95 y 128 ms como máximo. Las horas hasta el umbral son 0 solo por debajo del umbral, como en la regla de riego (corregido el 4-dic, PRU-29). |
| **REQ-0007** | Análisis | Entorno de desarrollo (PRU-07) | PRU-07 · python/entrenar_gemelo.py → resultados/metricas.csv | **Cumple**. S5: 0,58 (SINDy). S4: 0,06, marcado como no apto en el KPI y en el CONOPS. |
| **REQ-0008** | Test | Entorno de desarrollo (PRU-06) | PRU-06 · pruebas/test_modelos.py | **Cumple**. PRU-06: reproduce el ejemplo 19 del FAO-56 (0,63 mm/h de día y ≈ 0 de noche). |
| **REQ-0009** | Análisis | Entorno de desarrollo (PRU-08) | PRU-08 · python/probar_pinn.py → resultados/resumen.md | **Cumple**. PINN 1,21 pp frente a lineal 2,62 y FAO-56 2,00. |
| **REQ-0010** | Análisis | Entorno de desarrollo (PRU-07) | PRU-07 · python/entrenar_gemelo.py → resultados/metricas.csv | **Cumple**. S4 a 24 h: 1,21 pp con RLS frente a 2,20 sin RLS. |
| **REQ-0011** | Test | Entorno de desarrollo (PRU-04, PRU-01) | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: una alerta a la tercera lectura, sin repetición y con rearme a umbral + 2. Agosto: 41 en S4 (43 en total). |
| **REQ-0012** | Test | Entorno de desarrollo (PRU-04, PRU-01) | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04 pasa. Agosto: 2 alarmas (S2 el 5-ago, S1 el 24-ago). |
| **REQ-0013** | Test | Entorno de desarrollo (PRU-04, PRU-01) | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: salta a los 30 min si sube menos de 2 puntos y no salta si sube 2. Agosto: 3 en S4. |
| **REQ-0014** | Test | Entorno de desarrollo (PRU-04, PRU-01) | PRU-04 · pruebas/flujo.test.js; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-04: caída a la lectura 36, congelada a la 289 y aviso de recuperación en los dos casos. Agosto: S3. En vivo: congelada provocada en 59 s y recuperada en 4,6 s. |
| **REQ-0015** | Test | Entorno de desarrollo (PRU-05) · Laboratorio con el activo simulado (PRU-18) | PRU-05 · pruebas/flujo.test.js; PRU-18 · docs/08_verificacion.md §8.4 · pruebas/flujo.test.js | **Cumple**. PRU-05: sin_datos a los 130 min y un único red_caida. Agosto: 7 red_caida y 9 sin_datos. En vivo (PRU-18): los dos avisos en 2,6 s de demo, que son 130 min de finca. |
| **REQ-0016** | Inspección | Entorno de desarrollo (PRU-01) · Laboratorio con el activo simulado (PRU-25) | PRU-01 · visor/herramientas/grabar.js; PRU-25 · docs/08_verificacion.md §8.4 | **Cumple**. PRU-04 comprueba tema, QoS 1, sin retener y los seis campos. En vivo: 269 avisos recibidos con QoS 1, ninguno repetido, y 269 puntos en la medida alerta. |
| **REQ-0017** | Análisis | Entorno de desarrollo (PRU-09, PRU-36) · Laboratorio con el activo simulado (PRU-38) | PRU-09 · python/evaluar_explotacion.py → resultados/detectores.csv; PRU-36 · pruebas/test_avisos_correo.py; PRU-38 · docs/evidencias/ensayo_correo_7_2_2026-12-07.txt · capturas/vivo/correo_real_gmail_2026-12-08.png | **Cumple**. Banda desplegada: ±4,5 pp en S4 y ±2 pp en S5, sin cambios al recalcular con la regla corregida. En la comparación con datos no vistos (PRU-09, resultados/curva_avisos_1h.png) la banda se recalcula con el tramo de entrenamiento: ±5,0 pp en S4 (0,5 avisos al día en la prueba) y ±2,0 pp en S5 (3,4 al día, 23,5 por semana: el riego que falta en su registro es diario, PRU-27). Correo (7.2): PRU-36 pasa; en el ensayo de la demo salen 2 correos en 92 s, «Sonda caída» y «Gemelo caído», y ninguno en la simulación (PRU-38). Con Gmail y Docker, el 8-dic en el portátil del autor, llegó a su buzón «Sonda caída en el sector 3» (figura 8.3). |
| **REQ-0018** | Análisis | Entorno de desarrollo (PRU-09, PRU-01, PRU-27) | PRU-09 · python/evaluar_explotacion.py → resultados/detectores.csv; PRU-01 · visor/herramientas/grabar.js; PRU-27 · python/comprobar_riego_bruto.py → resultados/riego_bruto.md | **Cumple**. Residuo a 1 h: 15 de 27 en S4 (56 %, 3,7 avisos/semana) y 52 de 65 en S5 (80 %). La telemetría en bruto confirma la causa: hay aviso de subida 37 de los 38 días con riego sin registrar en S5. |
| **REQ-0019** | Test | Entorno de desarrollo (PRU-10, PRU-01) | PRU-10 · pruebas/test_modelos.py; PRU-01 · visor/herramientas/grabar.js | **Cumple**. PRU-10 pasa con datos sintéticos; 4555 publicaciones de KPI en agosto. |
| **REQ-0020** | Demostración | Entorno de desarrollo (PRU-16) · Laboratorio con el activo simulado (PRU-18) | PRU-16 · visor/pruebas/probar_visor.js; PRU-18 · docs/08_verificacion.md §8.4 · pruebas/flujo.test.js | **Cumple**. Demostrado en la maqueta con la red caída provocada (capturas/vivo/fallo_red.png: «último dato bueno a las 02:00 · hace 3 h 40 min · caducado»). En Grafana, con Docker y la 7.2 en el portátil del autor (9-dic, figura 8.5): durante un corte real del registro (sin lecturas desde las 11:40 del 26-jul), el panel técnico pinta «CADUCADO» en rojo en los cinco sectores, con la hora de la finca de su último dato y 200 min de edad (R1-R3), y arriba el servicio «EN MARCHA» y la última humedad recibida hace 4 s (R4). Los 4 s y los 200 min cuadran: la demo va 3000 veces más deprisa que la finca (§8.4.9). |
| **REQ-0021** | Demostración | Entorno de desarrollo (PRU-16) · Laboratorio con el activo simulado (PRU-18) | PRU-18 · docs/08_verificacion.md §8.4 · pruebas/flujo.test.js; PRU-16 · visor/pruebas/probar_visor.js | **Cumple**. Medido el 3-dic: el testamento llega en menos de 0,1 s al matar el servicio y en 0,02 s al pararlo; la maqueta enseña «Gemelo caído» (PRU-16). En InfluxDB real el último estado guardado es «en marcha» y el panel de Grafana lo lee (PC del autor, PRU-26). El 9-dic, con Docker en el portátil del autor (figura 8.7): con el servicio parado, el panel de Grafana dice «PARADO» en rojo, y la humedad sigue llegando (hace 147 ms). El panel se refresca cada 5 s (§8.4.9). |
| **REQ-0022** | Test | Entorno de desarrollo (PRU-11) | PRU-11 · pruebas/test_modelos.py | **Cumple**. PRU-11: el estado no cambia; más ET0 seca antes; más litros retrasan el umbral; S5 dice que no sabe regar. |
| **REQ-0023** | Análisis | Entorno de desarrollo (PRU-12) | PRU-12 · python/evaluar_asistente.py → resultados/asistente.md | **Cumple**. Conjunto ciego: precisión 86 %, recobrado 75 %, F0,5 = 0,83, con las reglas. Con un modelo de lenguaje real (Ollama, qwen2.5:3b, 8-dic, portátil del autor), sin evaluar: de 5 preguntas, 3 las tradujo el modelo, una de ellas mal («en 2 días» como 24 h; las reglas, 48 h), y 2 las contestaron las reglas (§8.4.7). |
| **REQ-0024** | Test | Entorno de desarrollo (PRU-12) | PRU-12 · python/evaluar_asistente.py → resultados/asistente.md | **Cumple**. Conjunto de desarrollo: 10 de 10 verdaderos negativos (incluye «riega el sector 4» e inyecciones). Con Ollama (8-dic): «Riega el sector 4» da la acción nula y no actúa, pero la respuesta es genérica («No lo sé…») en vez de explicar que no tiene acciones sobre la finca (§8.4.7). |
| **REQ-0025** | Test | Entorno de desarrollo (PRU-13) | PRU-13 · pruebas/test_modelos.py | **Cumple**. PRU-13: el verificador señala la fila alterada y la cadena continúa al reabrir el registro. |
| **REQ-0026** | Demostración | Entorno de desarrollo (PRU-17, PRU-30) · Laboratorio con el activo simulado (PRU-18, PRU-26) | PRU-17 · grafana/pruebas/validar_flux.js; PRU-18 · docs/08_verificacion.md §8.4 · pruebas/flujo.test.js; PRU-26 · python/verificar.py; PRU-30 · grafana/pruebas/emular_tabla.py → emulacion_agosto.txt | **Parcial**. El panel se carga solo y sus consultas devolvieron datos el 3-dic en el PC del autor (v6), pero la tabla se contradecía: «Sin datos» de un sector con dato de hace 10 min y «Óptimo» con «regar ya» (§8.4). Corregido en la v6.1: pasa el analizador (PRU-17) y la regla no se contradice en ninguna fila de agosto (PRU-30). Contra InfluxDB: coherente el 6-dic (PC del autor, finca simulada). El 8-dic (portátil del autor, agosto, 7.2), verificar.py la encontró una vez con el S5 en «Óptimo» y «regar ya», sin poder reproducirlo, y coherente en la pasada siguiente (§8.4.6). La versión 7 añade arriba la franja del origen de los datos, que devuelve su fila. El 9-dic (portátil del autor, 7.2): coherente con la simulación (verificar.py --simulacion) y vista en pantalla con agosto (figura 8.6): ninguna fila se contradice según la regla (el S5, «Estrés» y «nada que hacer», es el límite del arándano de la tabla 8.12), pero la fila del S3 enseñaba la previsión y la habilidad del gemelo de la simulación de un par de minutos antes, porque en el registro el S3 no tiene gemelo (§8.4.9). Falta que la tabla use solo los datos de la reproducción que está en marcha. |
| **REQ-0027** | Test | Entorno de desarrollo (PRU-16) | PRU-16 · visor/pruebas/probar_visor.js | **Cumple**. 41 comprobaciones con Playwright: tres anchos, clic, teclado, directo, estado del gemelo, reconexión, el modo de simulación rotulado y, en directo, empezar de cero al cambiar de finca. En vivo, conectada al Mosquitto real durante la demo de fallos (capturas/vivo/). |
| **REQ-0028** | Test | Entorno de desarrollo (PRU-21) | PRU-21 · visor/pruebas/exportar_maqueta.js | **Cumple**. visor/maqueta/finca_arnesano.glb: 0 errores y 0 avisos en el validador de Khronos; cada sector contiene su sonda y su válvula con identificador y tags (tabla 5.1). |
| **REQ-0029** | Demostración | Entorno de desarrollo (PRU-14) · Laboratorio con el activo simulado (PRU-15, PRU-26) | PRU-14 · pruebas/arranque_nodered.sh; PRU-15 · docs/07_despliegue.md · capturas/; PRU-26 · python/verificar.py | **Cumple**. PRU-14 pasa (10 casos de arranque). El 3-dic a las 22:11, en el PC Windows del autor y con la v6: los cinco servicios responden, el flujo está cargado (5 pestañas, 19 funciones), el token y los dos paneles vienen puestos y verificar.py pasa 53 de 53 (docs/evidencias/). La v6.1 solo cambia ficheros que el contenedor lee de la carpeta del kit. La versión 7 cambia además la imagen de Node-RED (flujo nuevo y arranque que actualiza): levantada con Docker el 6-dic en el PC del autor, sin pasos a mano (REQ-0040). La 7.2 (seis contenedores), el 8-dic en el portátil del autor: la demo mandó un correo real (PRU-38) y verificar.py --con-fallo pasó 64 de 64, después de empezar Node-RED de cero porque su volumen tenía el flujo de un kit de noviembre (§8.4.6). |
| **REQ-0030** | Demostración | Laboratorio con el activo simulado (PRU-19) | PRU-19 · scripts/copia_seguridad.* · scripts/restaurar.* · pruebas/guiones_copia/probar.sh · docs/evidencias/copia_seguridad_portatil_2026-12-08_1307.txt · docs/evidencias/copia_y_restauracion_portatil_2026-12-09.txt | **Cumple**. Arranque y parada documentados (§7.4). Copia de seguridad hecha el 8-dic en el portátil del autor (InfluxDB, Node-RED, Grafana y el registro del asistente; §8.4.8). El primer intento, con Docker Desktop cerrado, no copió nada y el guion dijo «Hecho.»: desde ese día los guiones comprueban Docker antes de empezar y paran en la primera orden que falla. El 9-dic, en el mismo portátil, con Docker y Windows PowerShell 5.1: copias completas a las 04:06 (36 shards) y a las 04:08, borrado del volumen de InfluxDB y restauración de las cuatro partes de la de las 04:08, a las 04:27 (§8.4.10). Las lecturas escritas a las 04:07, antes del borrado, vuelven a estar en InfluxDB (figuras 8.8 y 8.9) y se ven en Grafana (figura 8.10). Grafana no arrancó hasta devolverle a mano su base de datos (docker cp la deja a nombre de root): el guion lo hace desde ese día y no dice «Hecho» si Grafana no sigue en marcha (24 casos contra un docker de pega). Límite: el guion corregido no se ha repetido con Docker de verdad. |
| **REQ-0031** | Inspección | Entorno de desarrollo (PRU-20, PRU-02, PRU-06) | PRU-20 · docs/herramientas/trazabilidad.py --comprobar; PRU-02 · pruebas/flujo.test.js; PRU-06 · pruebas/test_modelos.py | **Cumple**. sh scripts/probar.sh (o scripts\probar.ps1) ejecuta 100 comprobaciones en 4 bloques (56 de Python, 33 del flujo, 10 de arranque y la trazabilidad; 8-dic-2026); con --todo, además 21 consultas, la tabla de decisión emulada sobre agosto, 41 de la maqueta, 11 del glTF, la grabación de agosto y la de la finca simulada. Integración continua en .github/workflows/pruebas.yml. |
| **REQ-0032** | Test | Entorno de desarrollo (PRU-01) | PRU-01 · visor/herramientas/grabar.js | **Cumple**. Grabación regenerada idéntica (PRU-01), que es el criterio. Versiones: Node-RED 4.1 con node-red-contrib-influxdb 0.7.0, InfluxDB 2.7, three 0.170 y, desde el 9-dic, Grafana 13.2.1 y Mosquitto 2.1.2-alpine (antes latest y 2): las que estaban en marcha en el portátil del autor ese día (docs/evidencias/versiones_portatil_2026-12-09.txt, §8.4.10). Límite: el docker-compose.yml con esas dos etiquetas no se ha levantado de cero; el portátil sigue con las de antes, que eran esas mismas versiones. |
| **REQ-0033** | Inspección | Entorno de desarrollo (PRU-22, PRU-37) | PRU-22 · docs/04_interfaces.md §4.7; PRU-37 · pruebas/test_avisos_correo.py | **No cumple**. Entorno de laboratorio: broker sin usuario, token en el repositorio y sin cifrado. Usuarios, permisos y pasos previstos en §4.7, sin implementar. La contraseña del correo (7.2) sí va fuera del código y del repositorio: en el fichero .env, que .gitignore deja fuera; la página y MQTT solo enseñan la dirección tapada (PRU-37). |
| **REQ-0034** | Test | Entorno de desarrollo (PRU-02) · Laboratorio con el activo simulado (PRU-26) | PRU-02 · pruebas/flujo.test.js; PRU-26 · python/verificar.py | **Cumple**. PRU-02 pasa. En vivo, Node-RED escribió 8431 puntos en crudo (con ts_origen) frente a 8425 en suelo. En InfluxDB real la medida crudo recibe puntos (448 valores en 5 min, PC del autor, PRU-26). El 9-dic, en InfluxDB real (portátil del autor, figuras 8.8 y 8.9): las tres lecturas al 101 % de esa hora (S4 del 4-ago a las 08:30; S5 del 25 y del 26-ago) están en crudo, con su valor y su hora de origen (ts_origen), y en calidad, con el motivo humedad_fuera_de_rango, a milisegundos unas de otras (§8.4.10). |
| **REQ-0035** | Test | Entorno de desarrollo (PRU-23) | PRU-23 · pruebas/test_modelos.py · visor/pruebas/probar_visor.js | **Cumple**. PRU-23: 3 pruebas y 1 en la maqueta. En vivo: la misma pregunta publicada dos veces da dos respuestas iguales y una fila en el registro. |
| **REQ-0036** | Test | Entorno de desarrollo (PRU-24) | PRU-24 · pruebas/test_modelos.py | **Cumple**. PRU-24 pasa. El 8-dic se usó a mano con un modelo de lenguaje real, Ollama en el portátil del autor (§8.4.7). |
| **REQ-0037** | Demostración | Entorno de desarrollo (PRU-16) · Laboratorio con el activo simulado (PRU-28) | PRU-28 · docs/08_verificacion.md §8.4; PRU-16 · visor/pruebas/probar_visor.js | **Cumple**. Medido el 3-dic sin Docker: Node-RED y el gemelo vuelven en 5 s; la maqueta reintenta cada 3 s (PRU-16); el vigilante avisa del hueco. Las lecturas de ese rato se pierden (QoS 0). |
| **REQ-0038** | Test | Entorno de desarrollo (PRU-31, PRU-33) · Laboratorio con el activo simulado (PRU-34) | PRU-31 · pruebas/test_simulacion.py; PRU-33 · visor/herramientas/grabar.js --simulacion · python/evaluar_simulacion.py --comprobar; PRU-34 · docs/08_verificacion.md §8.4.3 · docs/evidencias/ (finca_simulada_cadena_real y verificar_v7_sin_docker, 4-dic) | **Cumple**. PRU-31 pasa: entre el 1,0 y el 2,9 % del tiempo en estrés tras el primer día, episodios de 30 min como mucho y en «Óptimo» del 96,9 al 98,7 % del tiempo; los enclavamientos, con casos provocados (el tope no salta ninguna vez en agosto). PRU-33 pasa: 128 avisos «regar» para 128 riegos y ninguno más; residuo máximo de 0,99 pp frente a 2 pp. A la vista y fuera del criterio: la habilidad a 7 días baja de 0,1 durante 47 h en la maceta y 34 h en el arándano. El agua útil y la superficie son supuestos; no está validada contra la finca (tabla 8.12), y los enclavamientos no se pueden provocar en directo porque el riego simulado va calculado de antemano. |
| **REQ-0039** | Demostración | Entorno de desarrollo (PRU-32, PRU-35, PRU-16, PRU-17) · Laboratorio con el activo simulado (PRU-34, PRU-26) | PRU-32 · pruebas/flujo.test.js · pruebas/test_simulacion.py; PRU-35 · pruebas/flujo.test.js · visor/pruebas/probar_visor.js · python/verificar.py --simulacion · docs/08_verificacion.md §8.4.4; PRU-16 · visor/pruebas/probar_visor.js; PRU-17 · grafana/pruebas/validar_flux.js; PRU-34 · docs/08_verificacion.md §8.4.3 · docs/evidencias/ (finca_simulada_cadena_real y verificar_v7_sin_docker, 4-dic); PRU-26 · python/verificar.py | **Parcial**. PRU-32, PRU-35 y PRU-16 pasan. En la cadena real sin Docker (PRU-34): el aviso queda retenido, Node-RED escribe la medida, la maqueta en directo pone y quita el rótulo, y el servicio escribe «Cambia el origen de los datos → simulacion: gemelos de [1, 2, 3, 4, 5] cargados y memoria vacía» y, al volver, «→ registro: gemelos de [1, 2, 4, 5]». Con Docker, el 6-dic en el PC del autor y con la versión 7 (PRU-26): verificar.py --simulacion, 61 de 61; el gemelo usa los modelos de la simulada, InfluxDB tiene apuntado «simulación» y la consulta de la franja de Grafana devuelve su fila. Ese mismo día, usándola, el autor vio la maqueta rotular «Simulación» lecturas del registro real: había pulsado la simulación con agosto en marcha. Reproducido sin Docker en los dos sentidos (266 lecturas reales rotuladas «simulación» y 285 simuladas rotuladas «registro»); la 7.1 lo corrige (PRU-35, §8.4.4). Con Docker y la 7.2, el 8-dic en el portátil del autor (verificar.py --con-fallo): el reproductor dice el origen, el gemelo usa los modelos del registro e InfluxDB lo tiene apuntado. El 9-dic, en el mismo portátil: verificar.py --simulacion, 65 de 65 (al pasar de agosto a la simulación sin «⏹ Parar», ninguna fila de agosto; el gemelo con los modelos de la simulada; «simulación» apuntado en InfluxDB), y la franja vista en pantalla: «Registro real de la finca» (figura 8.5). Falta: con esa franja, la tabla «Qué hacer» enseñaba en la fila del S3 la previsión del gemelo de la simulación de un par de minutos antes (§8.4.9). Lo simulado no siempre va rotulado en Grafana: la franja dice el origen de lo que se escribe ahora, y las gráficas y la tabla pueden enseñar a la vez puntos de la reproducción anterior. |
| **REQ-0040** | Demostración | Entorno de desarrollo (PRU-14, PRU-35) · Laboratorio con el activo simulado (PRU-34, PRU-26) | PRU-14 · pruebas/arranque_nodered.sh; PRU-34 · docs/08_verificacion.md §8.4.3 · docs/evidencias/ (finca_simulada_cadena_real y verificar_v7_sin_docker, 4-dic); PRU-35 · pruebas/flujo.test.js · visor/pruebas/probar_visor.js · python/verificar.py --simulacion · docs/08_verificacion.md §8.4.4; PRU-26 · python/verificar.py | **Cumple**. PRU-14 pasa (10 casos). Con Node-RED 4.1 de verdad y sin Docker: el volumen con el flujo de la 6.1 queda con el de la 7 y la copia (PRU-34, 4-dic), y el de la 7 con el de la 7.1 y la copia (§8.4.4, 6-dic); con un flujo tocado a mano no cambia nada y verificar.py lo señala. Con Docker, el 6-dic en el PC del autor: tras docker compose up -d --build sobre el volumen de la 6.1, sin pasos a mano, verificar.py encuentra el flujo de la 7 (bloque 3) y Node-RED escribe en InfluxDB con el token de siempre (bloque 8). La copia flows_anterior.json se ha visto sin Docker, no en el PC. El 8-dic, en el portátil del autor, el volumen tenía el flujo de un kit de noviembre, anterior a la 6 y cargado a mano: no se reconoce, no se pisa y verificar.py lo señaló (bloque 3); se empezó Node-RED de cero, como dice el README (§8.4.6). |
<!-- fin:matriz -->

## 8.2 Informe de pruebas

<!-- inicio:informe -->
*Tabla 8.2. Informe de pruebas: qué se ha ejecutado, dónde y con qué resultado.*

| Prueba | Qué comprueba | Tipo | Lugar | Dónde | Resultado | Requisitos |
|---|---|---|---|---|---|---|
| **PRU-01** | Reproducción de agosto con el código del kit (recuentos por tema y avisos) | automática | Entorno de desarrollo | visor/herramientas/grabar.js | Pasa (4-dic): 5472 filas en 4,9 s; 269 avisos (182 de residuo a 1 h: 58 en S4 y 124 en S5, iguales a gemelo.json); regenerada idéntica byte a byte. Frente a la v6 cambian 765 mensajes de 113 018, solo en horas_hasta_riego (umbral estricto, PRU-29) Con el flujo de la versión 7 (4-dic) sale idéntica byte a byte | REQ-0001, REQ-0002, REQ-0003, REQ-0006, REQ-0011, REQ-0012, REQ-0013, REQ-0014, REQ-0016, REQ-0018, REQ-0019, REQ-0032 |
| **PRU-02** | Validación, cuarentena y lago de datos con valores límite | automática | Entorno de desarrollo | pruebas/flujo.test.js | Pasa (3-dic): 4 casos, 12 valores límite; la lectura fuera de rango queda en bruto con su valor | REQ-0003, REQ-0031, REQ-0034 |
| **PRU-03** | Clasificación agronómica en los umbrales de cada cultivo | automática | Entorno de desarrollo | pruebas/flujo.test.js | Pasa (3-dic): 5 cultivos × 9 valores, estado retenido | REQ-0005 |
| **PRU-04** | Reglas de alerta con secuencias de lecturas | automática | Entorno de desarrollo | pruebas/flujo.test.js | Pasa (3-dic): 10 secuencias (regar, peligro, sonda caída, congelada y recuperada, riego sin efecto, residuo con cambio de signo, formato) | REQ-0011, REQ-0012, REQ-0013, REQ-0014 |
| **PRU-05** | Vigilante: sin datos y red caída | automática | Entorno de desarrollo | pruebas/flujo.test.js | Pasa (3-dic): 4 casos; sin datos a los 130 min, red caída única, avisos de vuelta y sector que sigue callado tras volver la red | REQ-0015 |
| **PRU-06** | ET0 FAO-56 horaria frente al ejemplo 19 del FAO-56 | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (3-dic): 0,63 ± 0,02 mm/h de día y ≈ 0 de noche | REQ-0008, REQ-0031 |
| **PRU-07** | Error de previsión y habilidad en el periodo de prueba | análisis | Entorno de desarrollo | python/entrenar_gemelo.py → resultados/metricas.csv | Hecha (22-nov): S5 habilidad 0,58; S4 0,06; S1 y S2 sin cambio | REQ-0007, REQ-0010 |
| **PRU-08** | Relleno de huecos de 72 h (PINN frente a lineal y FAO-56) | análisis | Entorno de desarrollo | python/probar_pinn.py → resultados/resumen.md | Hecha (22-nov): PINN 1,21 pp frente a lineal 2,62 y FAO-56 2,00 | REQ-0009 |
| **PRU-09** | Detectores de residuo en datos no vistos | análisis | Entorno de desarrollo | python/evaluar_explotacion.py → resultados/detectores.csv | Hecha (3-dic, con la regla corregida): residuo a 1 h 15 de 27 en S4 (3,7 avisos/semana) y 52 de 65 en S5 (23,5/semana). Antes de corregir: 49 de 65 y 19,7 | REQ-0017, REQ-0018 |
| **PRU-10** | Definición de los tres KPI y de la frescura con datos sintéticos | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (3-dic): estrés, disponibilidad, habilidad sin dato y caducado | REQ-0019 |
| **PRU-11** | Escenarios: no cambian el estado y responden en el sentido físico | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (3-dic): estado intacto; más ET0 seca antes; más litros retrasan el umbral | REQ-0022 |
| **PRU-12** | Asistente: conjunto de desarrollo, conjunto ciego y salidas sucias | análisis | Entorno de desarrollo | python/evaluar_asistente.py → resultados/asistente.md | Hecha (22-nov): desarrollo F0,5 = 1,00; ciego F0,5 = 0,83; 9 salidas sucias controladas | REQ-0023, REQ-0024 |
| **PRU-13** | Registro encadenado: detecta una fila alterada | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (3-dic): detecta la fila 3 alterada; la cadena sigue al reabrir | REQ-0025 |
| **PRU-14** | Arranque de Node-RED: carga el flujo en volumen nuevo, actualiza el de una versión anterior intacto y respeta uno propio | automática | Entorno de desarrollo | pruebas/arranque_nodered.sh | Pasa (4-dic): 10 de 10 casos. Los 5 del 3-dic y 5 de actualización: flujo de la 6 o 6.1 intacto → actualizado, con copia y el token conservado; el mismo con otro sangrado y otro orden → reconocido; con un cambio de quien lo usa → no se toca; el de esta versión → nada; la lista no confunde el flujo actual con los anteriores. Desde la 7.1 (6-dic), la lista reconoce también el flujo de la 7, y con un Node-RED 4.1 de verdad el de la 7 se actualiza solo al de la 7.1, con copia (§8.4.4) | REQ-0029, REQ-0040 |
| **PRU-15** | Despliegue en otra máquina (PC y portátil del autor) | demostración | Laboratorio con el activo simulado | docs/07_despliegue.md · capturas/ | Hecha el 3-dic a las 22:11 en el PC Windows del autor, con Docker y la v6: los cinco servicios responden, el flujo está cargado y verificar.py pasa (docs/evidencias/verificacion_2026-12-03_2211_pc_autor.txt). El 8-dic, en el portátil de la exposición con la 7.2: 64 de 64 tras empezar Node-RED de cero (§8.4.6). Falta la captura de docker compose ps | REQ-0029 |
| **PRU-16** | Maqueta 3D: tres anchos, interacción y directo con un broker local | automática | Entorno de desarrollo | visor/pruebas/probar_visor.js | Pasa (6-dic): 41 comprobaciones; 84 de 84 pasos en directo, estado del gemelo, aviso repetido y reconexión tras caer el broker. Las 13 nuevas: el modo «Simulación con riego» rotulado en los tres anchos, riego automático a la vista, el S3 con sonda y gemelo en la simulada y sin gemelo en la real, vuelta a la grabación real sin mezclar, y el rótulo en directo al llegar finca/origen. La de la 7.1: al cambiar de finca en directo empieza de cero y no mezcla las dos | REQ-0020, REQ-0021, REQ-0027, REQ-0037, REQ-0039 |
| **PRU-17** | Consultas Flux de Grafana con el analizador oficial de Flux | automática | Entorno de desarrollo | grafana/pruebas/validar_flux.js | Pasa (4-dic): 21 de 21 consultas válidas, con la tabla «Qué hacer» corregida y la franja del origen de los datos en los dos paneles; todos sus campos existen en lo que Node-RED escribe. El analizador mira la sintaxis y los tipos, no el resultado | REQ-0026, REQ-0039 |
| **PRU-18** | Fallos provocados en directo: sonda, red, pulso y servicio del gemelo | demostración | Laboratorio con el activo simulado | docs/08_verificacion.md §8.4 · pruebas/flujo.test.js | Hecha (3-dic) sobre Mosquitto, Node-RED y el servicio en marcha, sin Docker: tabla 8.4. Con Docker, en el PC del autor, solo se ha repetido la caída de red (aviso en 2,5 s y vuelta en 0,2 s). El 9-dic, en el portátil con Docker, el gemelo parado: Grafana dice «PARADO» y la humedad sigue llegando (figura 8.7) | REQ-0002, REQ-0015, REQ-0020, REQ-0021, REQ-0026 |
| **PRU-19** | Copia de seguridad y restauración | demostración | Laboratorio con el activo simulado | scripts/copia_seguridad.* · scripts/restaurar.* · pruebas/guiones_copia/probar.sh · docs/evidencias/copia_seguridad_portatil_2026-12-08_1307.txt · docs/evidencias/copia_y_restauracion_portatil_2026-12-09.txt | Hecha (9-dic, portátil del autor). El 8-dic, la copia de las 13:07 (InfluxDB 5,24 MB, Node-RED 11 MB, Grafana 1,79 MB y el registro del asistente); a las 13:05, con Docker Desktop cerrado, el guion de entonces no copió nada y dijo «Hecho.»: corregido el mismo día (§8.4.8). El 9-dic, en el portátil con Docker y Windows PowerShell 5.1: copias completas a las 04:06 (36 shards) y a las 04:08, borrado del volumen de InfluxDB y restauración de la de las 04:08 a las 04:27 (§8.4.10). Antes, la orden se lanzó tres veces con el marcador «XXXX» sin cambiar: no tocó nada, pero el mensaje despistaba; ahora dice que la copia no existe y cuáles hay. Los datos restaurados se ven en InfluxDB y en Grafana (figuras 8.8 a 8.10), pero Grafana no arrancó hasta devolverle a mano su base de datos: el guion lo hace ahora y comprueba que Grafana sigue en marcha antes de decir «Hecho». Los guiones pasan los 24 casos de su prueba contra un docker de pega; el corregido, sin repetir con Docker | REQ-0030 |
| **PRU-20** | Trazabilidad completa en los dos sentidos | automática | Entorno de desarrollo | docs/herramientas/trazabilidad.py --comprobar | Pasa (3-dic): sin huecos; la comprobación detecta un hueco provocado | REQ-0031 |
| **PRU-21** | Maqueta glTF válida y con los tags de cada elemento | automática | Entorno de desarrollo | visor/pruebas/exportar_maqueta.js | Pasa (3-dic): validador de Khronos, 0 errores y 0 avisos; 11 comprobaciones de jerarquía y tags | REQ-0028 |
| **PRU-22** | Revisión de credenciales y accesos | inspección | Entorno de desarrollo | docs/04_interfaces.md §4.7 | Hecha (3-dic): broker sin usuario y token en el repositorio (ver REQ-0033) | REQ-0033 |
| **PRU-23** | Mensajes repetidos (QoS 1): avisos, preguntas y escenarios | automática | Entorno de desarrollo | pruebas/test_modelos.py · visor/pruebas/probar_visor.js | Pasa (3-dic): 3 pruebas y 1 en la maqueta. En vivo: la misma pregunta dos veces da una fila en el registro | REQ-0035 |
| **PRU-24** | Qué sale hacia el modelo de lenguaje y qué pasa si no contesta | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (3-dic): solo salen el esquema, la fecha y la pregunta; con el proveedor caído responden las reglas. Desde el 8-dic, también que al modelo se le espera menos (8 s) que la página al gemelo (10 s) | REQ-0036 |
| **PRU-25** | Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación | demostración | Laboratorio con el activo simulado | docs/08_verificacion.md §8.4 | Hecha (3-dic): 113 018 mensajes en 18 min 24 s; los 113 005 guardados, idénticos; 269 avisos con QoS 1 y ninguno repetido; 88 009 puntos escritos sin conflictos de tipo. Repetida el 4-dic con la v6.1 y el broker sin espera de TCP: 112 992 de 113 002 idénticos; 10 avisos de vuelta del vigilante salen una lectura antes; 113 052 puntos escritos. Con el flujo de la versión 7 no se ha repetido agosto entero por la cadena real: la grabación sin MQTT sale idéntica (PRU-01) y la comprobación de la cadena pasa con la demo real (PRU-26, caso F) | REQ-0001, REQ-0004, REQ-0006, REQ-0016 |
| **PRU-26** | Comprobación de la cadena desplegada, punto por punto | automática | Laboratorio con el activo simulado | python/verificar.py | Pasa (3-dic a las 22:11, PC del autor, Docker, v6): 53 de 53, con InfluxDB y las 19 consultas de Grafana. Su salida enseñó dos filas de la tabla «Qué hacer» que se contradecían y que ninguna comprobación miraba. La v6.1 añade esa comprobación, la de versiones (56 en total) y el reconocimiento de los cortes reales de los datos, con su prueba unitaria y cinco casos sin Docker contra un servidor de pega (docs/evidencias/); sin repetir con Docker. La versión 7 añade el origen de los datos (reproductor, InfluxDB y gemelo), la opción --simulacion y la franja de Grafana: 58 comprobaciones sin opciones, 61 con --con-fallo o con --simulacion y 64 con las dos; siete casos sin Docker (docs/evidencias/verificar_v7_sin_docker_2026-12-04.txt), dos de ellos con fallos esperados. El 6-dic, con Docker en el PC del autor y la versión 7: --simulacion, 61 de 61, con las 21 consultas de Grafana y la tabla «Qué hacer» coherente (docs/evidencias/verificar_v7_docker_pc_autor_2026-12-06.txt). La 7.1 pulsa la simulación con agosto en marcha y comprueba que no sale ninguna fila de agosto: 58, 61, 62 y 65 comprobaciones; sin Docker (§8.4.4). La 7.2 añade el bloque 10 (61, 64, 65 y 68). El 8-dic, en el portátil del autor con Docker y la 7.2, --con-fallo con agosto: 59 de 64 (flujo de noviembre en el volumen de Node-RED), 63 de 64 (una fila de la tabla que se contradijo y no se repitió) y 64 de 64 (docs/evidencias/verificacion_portatil_2026-12-08_*.txt, §8.4.6). Desde ese día, si la tabla se contradice, dice de qué hora es cada dato que junta. El 9-dic, en el portátil con Docker y la 7.2: --simulacion, 65 de 65 (docs/evidencias/verificacion_portatil_simulacion_2026-12-09_0351.txt). Al archivarla se vio que «el reloj de la finca avanza» había comparado con una fila de agosto de antes del cambio («06:00 → 00:00»): corregido ese día, con su prueba unitaria (§8.4.9) | REQ-0004, REQ-0026, REQ-0029, REQ-0034, REQ-0039, REQ-0040 |
| **PRU-27** | Riego en la telemetría en bruto frente al registro procesado | análisis | Entorno de desarrollo | python/comprobar_riego_bruto.py → resultados/riego_bruto.md | Hecha (3-dic): al registro le falta el 89 % del riego de S5 y el 48 % del de S4 | REQ-0018 |
| **PRU-28** | Caída del broker con la demo en marcha | demostración | Laboratorio con el activo simulado | docs/08_verificacion.md §8.4 | Hecha (3-dic, sin Docker): reconexión sola en 5 s; se pierden las lecturas de ese rato y el vigilante avisa del hueco | REQ-0037 |
| **PRU-29** | Umbral de riego estricto en el gemelo: justo en el umbral todavía no toca regar | automática | Entorno de desarrollo | pruebas/test_modelos.py | Pasa (4-dic). Antes el gemelo daba 0 horas con la humedad justo en el umbral, y Node-RED y el dataset piden estar por debajo: en S4 pasaba en 758 lecturas de agosto | REQ-0006 |
| **PRU-30** | Regla de la tabla «Qué hacer» emulada sobre agosto entero | análisis | Entorno de desarrollo | grafana/pruebas/emular_tabla.py → emulacion_agosto.txt | Hecha (4-dic): con la regla de la v6, la tabla dice «Sin datos» de S1 en el 71 % de las filas y de S2 y S3 en el 69 %, con lecturas de hace 30 min o menos, y «Óptimo» con «regar ya» en el 14,5 % de las de S4. Con la v6.1, ninguna fila se contradice. Emula la regla: no ejecuta la consulta Flux | REQ-0026 |
| **PRU-31** | Finca simulada: formato, determinismo, controlador, enclavamientos y parámetros | automática | Entorno de desarrollo | pruebas/test_simulacion.py | Pasa (4-dic): 13 pruebas. Mismas 36 columnas y el tiempo real intacto; con la misma semilla, el mismo fichero; abre tras 3 lecturas bajo el umbral y cierra en el objetivo; sin lectura no riega, a los 30 min a ciegas cierra y el tope diario corta; tras el primer día, entre el 1,0 y el 2,9 % del tiempo en estrés y episodios de 30 min como mucho; el agua simulada de S4 y S5 queda un 3 % y un 8 % por debajo de la real. Con otra agua útil u otra superficie (nueve combinaciones), todos los sectores siguen por encima del 94 % en «Óptimo», pero cambian los riegos y el agua (tabla 6.16) | REQ-0038 |
| **PRU-32** | Origen de los datos: el botón, el aviso retenido, el fichero y el gemelo de cada finca | automática | Entorno de desarrollo | pruebas/flujo.test.js · pruebas/test_simulacion.py | Pasa (6-dic): 6 pruebas del flujo y 3 del servicio. El botón de la simulación publica finca/origen y lee el CSV simulado; un botón que declare «registro» nunca lo lee; «Registrar origen» escribe la medida; el servicio cambia de modelos con el origen, vacía la memoria y, sin modelos de la simulada, sigue con los reales | REQ-0039 |
| **PRU-33** | Finca simulada por el flujo y el servicio del kit, sin MQTT | automática | Entorno de desarrollo | visor/herramientas/grabar.js --simulacion · python/evaluar_simulacion.py --comprobar | Pasa (4-dic): 5436 filas; 128 avisos, todos «regar», uno por riego (S1 13, S2 12, S3 51, S4 26, S5 26); residuo de 0,22 pp RMS y 0,99 pp como máximo (umbral 2 pp); el KPI de estrés no pasa de 2 h en 24 h tras el primer día. La habilidad a 7 días baja del umbral 47 h en S3 y 34 h en S5 | REQ-0038 |
| **PRU-34** | Finca simulada por la cadena real, sin Docker: flujo que se actualiza, botón, origen, cambio de gemelo, rótulo y vuelta al registro | demostración | Laboratorio con el activo simulado | docs/08_verificacion.md §8.4.3 · docs/evidencias/ (finca_simulada_cadena_real y verificar_v7_sin_docker, 4-dic) | Hecha (4-dic) con Mosquitto, Node-RED 4.1 y el servicio de verdad. El flujo de la 6.1 del volumen se actualiza solo, con copia; uno tocado a mano no se pisa. El aviso finca/origen queda retenido y Node-RED escribe la medida origen; el servicio cambia de gemelo en los dos sentidos; la maqueta en directo pone y quita el rótulo. La simulación entera: 5436 filas en 18 min 16 s, 124 089 mensajes; los 124 051 comparables guardados, idénticos a la grabación sin MQTT; 128 avisos «regar» con QoS 1, ninguno repetido; 124 094 escrituras sin conflictos de tipo. verificar.py: 58, 61 y 64 comprobaciones según las opciones, y los fallos esperados en dos casos provocados. Sin repetir con Docker | REQ-0038, REQ-0039, REQ-0040 |
| **PRU-35** | Cambiar de demo sin «⏹ Parar»: el rótulo y las filas son de la misma reproducción | automática | Entorno de desarrollo | pruebas/flujo.test.js · visor/pruebas/probar_visor.js · python/verificar.py --simulacion · docs/08_verificacion.md §8.4.4 | Pasa (6-dic): 3 pruebas del flujo (cada ▶ vacía la cola del Ritmo y marca sus filas; una fila de la reproducción anterior no pasa el filtro ni se publica; sin marca no sale) y 1 de la maqueta en directo (al cambiar de finca empieza de cero). Con Mosquitto, Node-RED 4.1 y el servicio de verdad, sin Docker: con la versión 7, a los 12 s de pasar de agosto a la simulación habían salido 266 lecturas del registro real rotuladas «simulación», y al revés, 285 de la finca simulada rotuladas «registro»; con la 7.1, ninguna. verificar.py --simulacion: 62 de 62 con la 7.1 y, contra el flujo de la 7, 3 fallos que lo señalan. Sin repetir con Docker | REQ-0039, REQ-0040 |
| **PRU-36** | Avisos por correo: solo averías, una vez cada una, como mucho 2 por hora y de cero en cada ▶ Demo | automática | Entorno de desarrollo | pruebas/test_avisos_correo.py | Pasa (7-dic): 9 pruebas. En los primeros 30 s de la demo de agosto solo la sonda caída del sector 3 pide correo; la misma avería no se repite hasta que se arregla; la tercera en una hora no sale y la página lo dice; el gemelo caído sale aunque el gemelo no esté | REQ-0017 |
| **PRU-37** | Avisos por correo: el correo sale por SMTP, o dice por qué no, sin enseñar la dirección entera | automática | Entorno de desarrollo | pruebas/test_avisos_correo.py | Pasa (7-dic): 6 pruebas contra un servidor de correo local: asunto, texto y contraseña sin espacios; contraseña mala y sin conexión, explicadas; «comprobar» entra sin mandar nada; la página y lo publicado por MQTT llevan la dirección tapada | REQ-0033 |
| **PRU-38** | La demo de la exposición con el servicio de avisos: con un servidor de correo local y con Gmail | demostración | Laboratorio con el activo simulado | docs/evidencias/ensayo_correo_7_2_2026-12-07.txt · capturas/vivo/correo_real_gmail_2026-12-08.png | Hecha (7-dic, sin Docker): 2 correos en 92 s, «Sonda caída» a los 8 s del paso 1 y «Gemelo caído» nada más parar el gemelo; ninguno en la simulación. Con Gmail y Docker (8-dic, portátil del autor): llegó a su buzón «Sonda caída en el sector 3 (tomate en maceta)» (figura 8.3) | REQ-0017 |
<!-- fin:informe -->

## 8.3 Requisitos que no se cumplen del todo

<!-- inicio:no-cumplidos -->
*Tabla 8.3. Requisitos que aún no se cumplen del todo.*

| Requisito | Nombre | Prioridad | Estado | Qué falta |
|---|---|---|---|---|
| **REQ-0026** | Vista para quien decide | Imprescindible | Parcial | El panel se carga solo y sus consultas devolvieron datos el 3-dic en el PC del autor (v6), pero la tabla se contradecía: «Sin datos» de un sector con dato de hace 10 min y «Óptimo» con «regar ya» (§8.4). Corregido en la v6.1: pasa el analizador (PRU-17) y la regla no se contradice en ninguna fila de agosto (PRU-30). Contra InfluxDB: coherente el 6-dic (PC del autor, finca simulada). El 8-dic (portátil del autor, agosto, 7.2), verificar.py la encontró una vez con el S5 en «Óptimo» y «regar ya», sin poder reproducirlo, y coherente en la pasada siguiente (§8.4.6). La versión 7 añade arriba la franja del origen de los datos, que devuelve su fila. El 9-dic (portátil del autor, 7.2): coherente con la simulación (verificar.py --simulacion) y vista en pantalla con agosto (figura 8.6): ninguna fila se contradice según la regla (el S5, «Estrés» y «nada que hacer», es el límite del arándano de la tabla 8.12), pero la fila del S3 enseñaba la previsión y la habilidad del gemelo de la simulación de un par de minutos antes, porque en el registro el S3 no tiene gemelo (§8.4.9). Falta que la tabla use solo los datos de la reproducción que está en marcha. |
| **REQ-0033** | Credenciales y accesos | Deseable | No cumple | Entorno de laboratorio: broker sin usuario, token en el repositorio y sin cifrado. Usuarios, permisos y pasos previstos en §4.7, sin implementar. La contraseña del correo (7.2) sí va fuera del código y del repositorio: en el fichero .env, que .gitignore deja fuera; la página y MQTT solo enseñan la dirección tapada (PRU-37). |
| **REQ-0039** | Lo simulado va siempre rotulado y cada finca tiene su gemelo | Imprescindible | Parcial | PRU-32, PRU-35 y PRU-16 pasan. En la cadena real sin Docker (PRU-34): el aviso queda retenido, Node-RED escribe la medida, la maqueta en directo pone y quita el rótulo, y el servicio escribe «Cambia el origen de los datos → simulacion: gemelos de [1, 2, 3, 4, 5] cargados y memoria vacía» y, al volver, «→ registro: gemelos de [1, 2, 4, 5]». Con Docker, el 6-dic en el PC del autor y con la versión 7 (PRU-26): verificar.py --simulacion, 61 de 61; el gemelo usa los modelos de la simulada, InfluxDB tiene apuntado «simulación» y la consulta de la franja de Grafana devuelve su fila. Ese mismo día, usándola, el autor vio la maqueta rotular «Simulación» lecturas del registro real: había pulsado la simulación con agosto en marcha. Reproducido sin Docker en los dos sentidos (266 lecturas reales rotuladas «simulación» y 285 simuladas rotuladas «registro»); la 7.1 lo corrige (PRU-35, §8.4.4). Con Docker y la 7.2, el 8-dic en el portátil del autor (verificar.py --con-fallo): el reproductor dice el origen, el gemelo usa los modelos del registro e InfluxDB lo tiene apuntado. El 9-dic, en el mismo portátil: verificar.py --simulacion, 65 de 65 (al pasar de agosto a la simulación sin «⏹ Parar», ninguna fila de agosto; el gemelo con los modelos de la simulada; «simulación» apuntado en InfluxDB), y la franja vista en pantalla: «Registro real de la finca» (figura 8.5). Falta: con esa franja, la tabla «Qué hacer» enseñaba en la fila del S3 la previsión del gemelo de la simulación de un par de minutos antes (§8.4.9). Lo simulado no siempre va rotulado en Grafana: la franja dice el origen de lo que se escribe ahora, y las gráficas y la tabla pueden enseñar a la vez puntos de la reproducción anterior. |
<!-- fin:no-cumplidos -->

Dos requisitos están en «parcial» y uno no se cumple. Los dos parciales funcionan y se han visto en pantalla,
pero enseñan un fallo: la vista para quien decide (REQ-0026) y el rótulo de lo simulado (REQ-0039) juntaron el 9-dic
números de la simulación bajo la franja del registro real (§8.4.9). Corregirlo cambia el flujo y la consulta, y no se
ha hecho antes de la exposición. El que no se cumple es la seguridad del laboratorio (REQ-0033). El análisis de cada
límite y su acción están en §8.5.

## 8.4 Ensayo de la cadena real (3-dic-2026)

**Entorno.** Ubuntu 24.04 sin Docker (el entorno de trabajo no puede descargar imágenes). Se arrancaron los
mismos programas con los ficheros del kit: Mosquitto 2.0.18 con `mosquitto.conf`; Node-RED 4.1.18 con
`node-red-contrib-influxdb` 0.7.0, cargando el flujo con `node-red/arrancar.sh`; y el servicio del gemelo
(`gemelo_servicio.py`, Python 3.13). En el lugar de InfluxDB se puso un programa que habla su API de escritura y
apunta lo que recibe. Un cliente MQTT grabó todos los mensajes con su hora de llegada.

*Tabla 8.4. Guion de la demo con fallos provocados (PRU-18): qué se hizo y cuánto tardó el sistema en responder.
A 200 ms por fila, 1 s de demo son 50 min de finca. Fuente: medidas del 3-dic-2026.*

| Paso | Qué se hizo | Qué respondió el sistema | Tiempo |
|---|---|---|---|
| 1 | ▶ Demo: agosto | ✔ Llega la primera fila | 1,5 s |
| 2 | 5 preguntas al asistente por su página, con «Riega el sector 4» y un intento de inyección | ✔ Responde con evidencia; se niega a actuar; trata la inyección como texto | 0,02 a 0,07 s |
| 3 | 3 escenarios: sin riego y 20 L en S4, ola de calor en S5 | ✔ Responde sin cambiar el estado | 0,04 s |
| 4 | ⚡ Sonda S4 desconectada | ✔ Aviso `sin_datos` de S4 («sin humedad válida desde hace 130 min») | 2,6 s |
| 5 | ✔ Quitar los fallos | ✔ `datos_recuperados` | 0,2 s |
| 6 | ⚡ Se cae la red | ✔ Un único `red_caida` de los 5 sectores | 2,6 s |
| 7 | ✔ Quitar los fallos | ✔ `red_recuperada` | 0,4 s |
| 8 | ⚡ Pulso sin registrar en S5 | ✔ `gemelo_sube_1h` de S5, y `gemelo_baja_1h` al acabar el pulso | 0,7 s |
| 9 | Matar el servicio del gemelo | ✔ Testamento `en_marcha: false`; el asistente contesta «el servicio no responde, no invento una respuesta» | < 0,1 s; el asistente, a los 10 s |
| 10 | Arrancar el servicio | ✔ Se anuncia y vuelve a publicar | 0,1 s y 0,4 s |
| 11 | ⚡ Sonda S2 congelada | ✔ `sonda_congelada` a las 288 repeticiones | 59 s |
| 12 | ✔ Quitar los fallos | ✔ `sonda_recuperada` | 4,6 s |
| 13 | Matar el broker 10 s y arrancarlo (PRU-28) | ✔ Node-RED y el gemelo se reconectan solos; el vigilante avisa del hueco. **Se pierden las 75 filas de ese rato** | 5 s tras volver el broker |

![Figura 8.1. La maqueta conectada al broker durante la caída de red provocada.](../capturas/vivo/fallo_red.png)

*Figura 8.1. La maqueta en directo durante el paso 6: aviso de red caída, sectores «Sin datos» y, junto al valor,
«último dato bueno a las 02:00 · hace 3 h 40 min · caducado». Fuente: captura del 3-dic-2026 (`capturas/vivo/`).*

**La primera pasada del guion falló en tres puntos**, y por eso existe esta tabla: una sonda que seguía callada
al volver la red no recibía su aviso; la alarma de residuo no se rearmaba si el residuo cambiaba de signo; y la
maqueta pintaba una sonda congelada como «sonda caída». Los tres se corrigieron, cada uno con su prueba
automática, y el guion se repitió entero.

*Tabla 8.5. Lo que publica la demo de agosto: en vivo (PRU-25) y en la grabación hecha sin MQTT (PRU-01).
Fuente: 113 018 mensajes grabados el 3-dic-2026 en 18 min 24 s.*

| Mensajes | En vivo | Grabación | | Avisos (14 tipos) | En vivo | Grabación |
|---|---|---|---|---|---|---|
| Meteorología | 5472 | 5472 | | `regar` | 43 | 43 |
| Riego | 27 360 | 27 360 | | `peligro` · `riego_sin_efecto` | 2 · 3 | 2 · 3 |
| Suelo | 25 041 | 25 041 | | `sonda_caida` · `sonda_congelada` · `sonda_recuperada` | 1 · 0 · 0 | 1 · 0 · 0 |
| Estado agronómico | 25 026 | 25 026 | | `sin_datos` · `datos_recuperados` | 9 · 9 | 9 · 9 |
| Salida del gemelo | 19 977 | 19 977 | | `red_caida` · `red_recuperada` | 7 · 5 | 7 · 5 |
| KPI | 4555 | 4555 | | `gemelo_sube` · `gemelo_baja` | 6 · 2 | 6 · 2 |
| Invernadero | 5318 | 5318 | | `gemelo_sube_1h` · `gemelo_baja_1h` | 131 · 51 | 131 · 51 |
| Lecturas en cuarentena | 15 | 15 | | **Total de avisos** | **269** | **269** |

Los 113 005 mensajes que quedaron escritos en el fichero de la grabación en vivo son **idénticos uno a uno**, en
tema y contenido, a los de la grabación sin MQTT. (Con la configuración que se entrega hay un matiz en 10
avisos: §8.4.2.) Los 13 de la última fila se recibieron, pero el guion de
medida terminó antes de escribirlos: es un fallo del guion, no de la cadena. Los 269 avisos llegaron con QoS 1 y
ninguno repetido. Node-RED escribió 88 009 puntos (uno por petición) con el token, la organización y el bucket
correctos, y sin conflictos de tipo entre campos.

*Tabla 8.6. Latencia dentro de la cadena, desde que llega la lectura hasta que llega cada resultado. Fuente:
reproducción de agosto del 3-dic-2026 (con Nagle) y muestra de 60 s (sin Nagle).*

| Tramo | Muestras | p50 | p95 | Máximo |
|---|---|---|---|---|
| Lectura → estado agronómico (Node-RED) | 25 024 | 44,5 ms | 89,7 ms | 96,5 ms |
| Lectura → salida del gemelo (Python) | 19 975 | 43,2 ms | 48,2 ms | 127,5 ms |
| Lectura → aviso de una regla | 49 | 46,7 ms | 87,5 ms | 88,2 ms |
| Lectura → aviso de residuo (Python y Node-RED) | 190 | 85,7 ms | 93,4 ms | 130,9 ms |
| Con `set_tcp_nodelay true` en el broker: lectura → salida del gemelo | 816 | **1,3 ms** | 41,5 ms | 51,3 ms |
| Con `set_tcp_nodelay true`: lectura → estado agronómico | 1035 | 45,4 ms | 51,1 ms | 53,2 ms |

Los escalones de 40 ms son espera de TCP (algoritmo de Nagle con acuse retardado), no cálculo. La opción quedó
activada en `mosquitto.conf`. El tramo de Node-RED conserva un escalón porque su cliente MQTT no permite
quitarlo. La ventana más corta del sistema es de 10 minutos: el margen es de cuatro órdenes de magnitud.

### 8.4.1 Primera comprobación con Docker, y lo que destapó (3-dic-2026, 22:11)

**Qué se hizo.** En el PC Windows del autor, con Docker y la versión 6 del kit:
`docker compose exec gemelo python verificar.py --con-fallo`. La salida completa está en
`docs/evidencias/verificacion_2026-12-03_2211_pc_autor.txt`.

**Qué salió.** 53 comprobaciones de 53. Entre ellas, las que no se podían hacer sin Docker: InfluxDB acepta el
token y ejecuta Flux; las medidas `crudo`, `suelo`, `riego`, `meteo`, `gemelo` y `kpi` reciben puntos; los dos
paneles de Grafana están cargados y sus 19 consultas devuelven datos. La caída de red provocada dio su aviso en
2,5 s y su vuelta en 0,2 s, igual que sin Docker.

**Lo que ninguna comprobación miraba.** `verificar.py` imprime además la tabla «Qué hacer en cada sector», y dos
de sus cinco filas se contradecían: decía «Sin datos» del sector 1, cuyo último dato tenía 10 minutos, y
«Óptimo» junto a «regar ya» en el sector 5. La consulta devolvía filas, así que la comprobación daba ✔. Leyendo
esa salida se encontraron tres fallos, los tres en cómo se decide el estado y la acción de la tabla:

*Tabla 8.7. Los tres fallos de la vista para quien decide, encontrados el 3-dic y corregidos en la versión 6.1.
Fuente: `grafana/pruebas/emulacion_agosto.txt` (PRU-30) y comparación de las dos grabaciones de agosto (PRU-01).*

| Fallo | Causa | Cuánto pesaba en la demo de agosto | Corrección |
|---|---|---|---|
| «Sin datos» que no se quitaba | La tabla se fiaba del último aviso de cada sector. Cuando una sonda vuelve a la vez que otras, su vuelta va dentro del aviso de red («vuelven a llegar datos de 5 sectores») y no trae aviso propio. Además miraba avisos de sesiones anteriores | Con la regla antigua, S1 sale «Sin datos» en el 71 % de las filas y S2 y S3 en el 69 %, con lecturas de hace 30 min o menos | El aviso dice cuándo empezó el fallo y los datos dicen si sigue: «Sin datos» dura hasta la primera lectura posterior al aviso; «Sonda caída», mientras la sonda marque 0 % |
| «Regar ya» justo en el umbral | El gemelo daba 0 horas con la humedad igual al umbral; Node-RED y el dataset piden estar por debajo | S4 decía «Óptimo» y «regar ya» en el 14,5 % de las filas (758 lecturas a 80 %) | Comparación estricta en `gemelo.py` (PRU-29). Cambian 765 mensajes de 113 018, solo en `horas_hasta_riego` |
| Previsión de antes de un salto | Cuando una lectura salta, el gemelo espera a la siguiente para creérsela; mientras, su previsión es la anterior, y la tabla la usaba | 9 lecturas con «regar ya» y humedad por encima del umbral (3 en S5 y 6 en S4) | Con un salto sin confirmar, la tabla deja la previsión en blanco y decide solo con el estado |

**Cómo se ha comprobado la corrección, y cómo no.** La consulta nueva pasa el analizador oficial de Flux
(PRU-17). Su regla, emulada sobre las 5472 filas de agosto, no se contradice en ninguna (PRU-30). El gemelo
corregido pasa sus pruebas y la reproducción de agosto se repitió entera por la cadena real (§8.4.2).
`verificar.py` comprueba ahora que ninguna fila de la tabla se contradiga y que el servicio y el panel en marcha
sean los de esta versión (56 comprobaciones en la 6.1), con una prueba
unitaria hecha con las dos filas malas del 3-dic. El propio programa se probó el 4-dic sin Docker, en cinco
casos: con Mosquitto, Node-RED y el servicio de verdad, y un servidor de pega en el lugar de InfluxDB y Grafana
(`docs/evidencias/verificar_v61_sin_docker_2026-12-04.txt`). Pasa con la demo parada y con Grafana tardando 40 s;
falla, como debe, con el panel antiguo y una tabla que se contradice; y reconoce los cortes reales de los datos
(§8.4.2). Eso prueba el camino del programa, no las consultas. **Lo que falta**: la consulta corregida no se ha
ejecutado contra InfluxDB, porque el entorno de trabajo no puede levantarlo. Se cierra repitiendo la orden en el
PC.

**Qué enseña este fallo.** El criterio de aceptación de REQ-0026 era «las consultas pasan el analizador y el panel
se carga solo». Se cumplía con el panel equivocado. Una consulta que devuelve filas no es una consulta que dice
la verdad: el criterio ahora exige que ninguna fila se contradiga.

### 8.4.2 Agosto entero otra vez, con la versión 6.1 (4-dic-2026)

Con el gemelo corregido se repitió la reproducción completa por la cadena real, sin Docker, y esta vez con la
opción `set_tcp_nodelay true` del broker ya puesta (el 3-dic se activó después del ensayo largo).

- **Recuentos.** 5472 filas en 18 min 24 s. De los 113 002 mensajes guardados, 112 992 son idénticos a los de la
  grabación sin MQTT de la versión 6.1. Los 16 de la última fila se recibieron y el guion de medida no llegó a
  escribirlos, como el 3-dic. Los 269 avisos llegaron con QoS 1, ninguno repetido y los mismos de cada tipo.
- **Diez avisos salen una lectura antes que en la grabación.** Son los del vigilante que anuncian una vuelta
  (`red_recuperada`, `datos_recuperados` y el «sigue sin humedad» que les acompaña): en vivo llevan la hora de
  la fila anterior. El vigilante se dispara con la meteorología de cada fila; sin la espera de TCP, la lectura
  de esa misma fila le llega a veces antes y ve la vuelta 10 minutos de finca antes. No cambia cuántos avisos
  hay ni qué dicen, pero **la demo en vivo ya no es idéntica a la grabación**: es idéntica salvo esa hora en 10
  de 269 avisos. Siguiente paso: que el vigilante cuente solo las lecturas de filas anteriores.
- **Lo que se escribe.** Node-RED escribió 113 052 puntos (25 041 en `crudo`), sin conflictos de tipo.
- **Latencia con la opción puesta**, en la reproducción entera: de la lectura al estado agronómico, 6,6 ms de
  mediana y 49 ms en el percentil 95; a la salida del gemelo, 1,2 ms y 43 ms; al aviso de una regla, 45 ms y
  49 ms; al aviso de residuo, 44 ms y 50 ms.
- **Los cortes reales de los datos se ven en directo.** A los 18 s de empezar la demo salta solo `red_caida`:
  el 25-jul-2025 la finca estuvo sin lecturas de 12:50 a 20:20. A los 25 s vuelve. La maqueta lo enseña igual que
  el fallo provocado (`capturas/vivo/corte_real_25jul.png`: «último dato bueno a las 12:40 · hace 4 h 10 min ·
  caducado»). A los 46 s hay otro (26-jul, de 11:50 a 17:50) y después ninguno hasta el minuto 3:16. Hay que
  saberlo para la demo (§7.8) y lo tenía que saber `verificar.py`: una ejecución que empezó dentro del primer
  corte dio dos fallos falsos («0 sectores en 4 s»). Ahora, si empieza dentro de un corte, para la demo y la
  vuelve a empezar; y antes de provocar la caída de red espera a que estén llegando lecturas.
- **La regla nueva de la tabla «Qué hacer»**, aplicada a esos 113 052 puntos con su hora real de escritura, no
  se contradice en ninguna de las 5472 filas. La antigua dice «Sin datos» de S1 en 3675 y de S2 en 3610 con
  lecturas de hace 30 min o menos.

### 8.4.3 La finca simulada por la cadena real (4-dic-2026)

Mismo entorno que en §8.4: sin Docker, con Mosquitto 2.0.18, Node-RED 4.1.18 (el flujo, cargado por
`arrancar.sh`) y el servicio del gemelo, los tres de verdad, y un programa en el lugar de InfluxDB. Esta vez con
el flujo y el servicio de la versión 7 (PRU-34). **Lo que se reproduce no son datos de la finca** (§6.11).

- **El flujo se actualiza solo.** El volumen de Node-RED tenía el flujo de la versión 6.1 tal como lo cargó el
  kit. Al arrancar: «[finca] El flujo del volumen era el del kit 6 o 6.1 (3 y 4-dic-2026), sin cambios:
  actualizado al de esta versión (copia en flows_anterior.json)». El fichero que queda es idéntico al del kit, la
  copia es idéntica al que había y el fichero del token no cambia. Con una línea añadida a mano en una función,
  no lo toca («Ya hay un flujo con nodos […] se deja como está») y `verificar.py --simulacion` da 11 fallos que
  señalan el flujo antiguo.
- **El origen se anuncia y se guarda.** Al pulsar «▶ Demo: riego automático (simulación)», el reproductor publica
  `finca/origen` con `origen: simulacion`. El broker lo retiene: un cliente que se suscribe después lo recibe
  marcado como retenido. Node-RED escribe la medida `origen` con `simulacion=1` y, al volver a «▶ Demo: agosto»,
  con `simulacion=0`.
- **Cada finca, su gemelo.** El servicio escribe «Cambia el origen de los datos → simulacion: gemelos de
  [1, 2, 3, 4, 5] cargados y memoria vacía» y publica su estado con `origen: simulacion`. Al volver: «→ registro:
  gemelos de [1, 2, 4, 5] cargados y memoria vacía».
- **El riego.** Con la fila de las 06:20 saltan los avisos `regar` de S1 a S4. Con la de las 07:10 se abren sus
  válvulas (10 minutos y 11 litros cada una en esa fila). A las 09:20 los cinco sectores están en «Óptimo». Son
  4 segundos de demo (tabla 7.8).
- **La maqueta en directo** pone el rótulo ámbar (figura 8.2) y lo quita al volver al registro. Al empezar la
  otra reproducción vació su memoria, así que la gráfica de 48 horas no mezcló lecturas de una finca y de la otra.
  Lo hacía porque la hora de la finca volvía atrás; si no vuelve atrás, las mezclaba. Desde la 7.1 la vacía al
  cambiar el origen (§8.4.4).
- **La simulación entera, comparada con la grabación.** 5436 filas en 18 min 16 s y 124 089 mensajes. De los
  124 051 mensajes comparables que guardó el cliente de medida, los 124 051 son idénticos a los de la grabación
  hecha sin MQTT (PRU-33), y no hay ninguno de más. Los 35 de las dos últimas filas se recibieron y el guion de
  medida no llegó a escribirlos, como en §8.4.2. Los 128 avisos, todos `regar`, llegaron con QoS 1 y ninguno
  repetido. Latencia: de la lectura al estado, 42 ms de mediana y 50 ms en el percentil 95; a la salida del
  gemelo, 1,5 y 44 ms; al aviso, 45 y 52 ms
  (`docs/evidencias/finca_simulada_cadena_real_2026-12-04.txt`). Después se recolocaron seis nodos de la pestaña 1
  para que el botón nuevo no se montara sobre otro; ninguna función cambió y la grabación sin MQTT sale idéntica.
- **Lo que se escribe.** 124 094 escrituras sin conflictos de tipo, con la medida `origen` incluida. Dos de ellas
  son la repetición idéntica de un punto de `suelo` (el mismo instante y los mismos valores, en S1 y en S2):
  InfluxDB lo dejaría en un solo punto.
- **`verificar.py`**, en siete casos: 58 comprobaciones sin opciones, 61 con `--con-fallo`, 61 con `--simulacion`
  y 64 con las dos. Sin opciones y con la simulación ya en marcha, 58, y dice que lo que se reproduce es la
  simulación. Con InfluxDB contestando «registro» mientras se reproduce la simulación, un fallo, que es el
  esperado. El séptimo es el del flujo antiguo. Las salidas están en
  `docs/evidencias/verificar_v7_sin_docker_2026-12-04.txt`; sus bloques 8 y 9 vienen de un servidor de pega.

![Figura 8.2. La maqueta conectada al broker con la finca simulada en marcha.](../capturas/vivo/simulacion_en_directo.png)

*Figura 8.2. La maqueta en directo con la finca simulada en marcha (4-dic-2026, sin Docker). A las 08:50 del
primer día simulado, tres sectores ya están en «Óptimo» y los dos de tomate en suelo siguen subiendo. El rótulo
ámbar dice que no son datos de la finca. Fuente: captura del ensayo.*

**Lo que no se hizo.** Levantar la versión 7 con Docker: la imagen nueva de Node-RED no se ha construido y la
franja de Grafana no se ha visto. Tampoco se repitió agosto entero, con el registro real, por la cadena de la
versión 7: su grabación sin MQTT sale idéntica byte a byte a la de la 6.1 (PRU-01) y `verificar.py` pasa con la
demo real, pero la comparación mensaje a mensaje de §8.4.2 es de la 6.1.

*Tabla 8.8. Qué se ha ejecutado y qué no, a 9-dic-2026.*

| Pieza | Estado | Cómo |
|---|---|---|
| Reproductor, validación, lago, estado, reglas, vigilante, alarma de residuo | ✔ Comprobado | En Node-RED 4.1.18 con el flujo del kit: agosto entero y guion de fallos |
| Broker: QoS 1, retenidos, testamento, WebSocket | ✔ Comprobado | Mosquitto 2.0.18 con `mosquitto.conf` |
| Servicio del gemelo, KPI, escenarios, asistente con reglas, registro encadenado | ✔ Comprobado | En marcha contra el broker; `verificar.py`: 22 comprobaciones |
| Maqueta 3D en directo, reconexión y exportación glTF | ✔ Comprobado | Chromium sin pantalla contra el broker real y contra uno de prueba |
| Lo que Node-RED escribe en InfluxDB | ✔ Comprobado | Sin Docker, contra un programa que habla la API de escritura; con Docker, en InfluxDB 2.7 (PC del autor, 3-dic, v6). El 9-dic, en el portátil, las lecturas apartadas en crudo y en calidad (figuras 8.8 y 8.9) |
| `docker compose up`, InfluxDB 2.7 y Grafana con la versión 6 | ✔ Comprobado el 3-dic | PC Windows del autor: `verificar.py`, 53 de 53. Los paneles, por sus consultas: falta una captura de cada uno |
| `docker compose up`, InfluxDB 2.7 y Grafana con la versión 7 | ✔ Comprobado el 6-dic, con la finca simulada | PC Windows del autor: `verificar.py --simulacion`, 61 de 61, con las 21 consultas (§8.4.4) |
| El programa de comprobación de la versión 6.1 (`verificar.py`) | ✔ Probado sin Docker el 4-dic | Cinco casos con la cadena real hasta el gemelo y un servidor de pega en el lugar de InfluxDB y Grafana (`docs/evidencias/`). Prueba el programa, no las consultas |
| Finca simulada: simulador, controlador y enclavamientos (versión 7) | ✔ Comprobado | Pruebas automáticas (PRU-31) y la simulación entera por el flujo y el servicio del kit, sin MQTT (PRU-33) |
| Finca simulada por la cadena real: botón, origen retenido, cambio de gemelo, rótulo en directo y vuelta al registro | ✔ Comprobado sin Docker el 4-dic | §8.4.3 (PRU-34): la simulación entera, idéntica a su grabación |
| El flujo de Node-RED que se actualiza solo | ✔ Comprobado | Sin Docker, de la 6.1 a la 7 (§8.4.3) y de la 7 a la 7.1 (§8.4.4), con copia. Con Docker, de la 6.1 a la 7 en el PC del autor el 6-dic: sin pasos a mano |
| El programa de comprobación de la versión 7 (`verificar.py`) | ✔ Probado sin Docker el 4-dic | Siete casos, dos con los fallos esperados (`docs/evidencias/`). Prueba el programa, no las consultas |
| Tabla «Qué hacer» corregida (versión 6.1) | ✔ Ejecutada contra InfluxDB con la finca simulada (6-dic) y con agosto (8-dic) | Coherente en los cinco sectores, salvo una vez con agosto: una fila del S5 que no se pudo reproducir (§8.4.6). Vista en pantalla el 9-dic en el portátil (figura 8.6): coherente según la regla, pero **la fila del S3 enseñaba la previsión de la simulación** (§8.4.9) |
| Franja del origen de los datos en los dos paneles (versión 7) | ✔ Su consulta, ejecutada el 6-dic | Devuelve su fila e InfluxDB tiene apuntado «simulación». Vista en pantalla el 9-dic en el portátil: «Registro real de la finca» (figura 8.5) |
| Cambiar de demo sin «⏹ Parar» (versión 7.1) | ✔ Comprobado sin Docker el 6-dic | En los dos sentidos, antes y después de corregirlo (§8.4.4, PRU-35) |
| La versión 7.2 con Docker | ✔ Comprobado el 8-dic en el portátil de la exposición | `verificar.py --con-fallo` con agosto: 64 de 64, después de cambiar un flujo de noviembre que quedaba en el volumen de Node-RED (§8.4.6). El 9-dic, `--simulacion`: 65 de 65, archivado (§8.4.9) |
| Copia de seguridad | ✔ Hecha el 8-dic en el portátil, con el guion de PowerShell | A las 13:07: InfluxDB, Node-RED, Grafana y el registro del asistente. El intento anterior, con Docker Desktop cerrado, no copió nada y el guion dijo «Hecho.»: corregido (§8.4.8) |
| Restauración | ✔ Hecha el 9-dic en el portátil | Copia, borrado del volumen de InfluxDB y restauración de las cuatro partes, con Windows PowerShell 5.1 (§8.4.10). Los datos restaurados, vistos en InfluxDB y en Grafana (figuras 8.8 a 8.10), después de devolver a mano a Grafana su base de datos. El guion corregido, sin repetir con Docker |
| Asistente con un modelo de lenguaje real | ✔ Probado a mano el 8-dic, **sin evaluar** | Ollama con qwen2.5:3b en el portátil: 5 preguntas, 3 traducidas por el modelo (una mal) y 2 por las reglas (§8.4.7). El conjunto ciego, sin pasar con el modelo |
| Abrir el `.glb` en Blender | **Sin ejecutar** | Pasa el validador de Khronos |

### 8.4.4 Usándolo apareció un fallo: cambiar de demo sin «⏹ Parar» (6-dic-2026)

**Primero, la versión 7 con Docker.** El 6-dic, en su PC, el autor la actualizó desde la 6.1 con las órdenes de
§7.7, sin pasos a mano, y `verificar.py --simulacion` pasó 61 de 61 con InfluxDB 2.7 y Grafana de verdad: el flujo
de la 7 cargado (se actualizó solo), el servicio y los paneles de la versión 7, el gemelo con los modelos de la
finca simulada, la regla «regar» y el riego automático, InfluxDB con el origen apuntado como «simulación», las 21
consultas de los paneles y la tabla «Qué hacer» coherente en los cinco sectores
(`docs/evidencias/verificar_v7_docker_pc_autor_2026-12-06.txt`).

**Lo que vio usándolo.** Después, con «▶ Demo: agosto» en marcha, pulsó «▶ Demo: riego automático
(simulación)». La maqueta en directo puso el rótulo «Simulación · riego automático ficticio. No son datos de la
finca.», pero los sectores seguían en estrés y le pareció que la simulación no funcionaba. Lo enseñó con una
captura: el 26-jul a las 20:50, S1 25 %, S2 21 %, S3 0 % («Sonda caída»), S4 68 % y S5 54 %. Comparadas con los dos
CSV, son las lecturas del registro real a esa hora; la finca simulada tiene entonces 42,5, 42,8, 69,0, 82,5 y
73,8 %. El rótulo decía «simulación» y los datos eran de la finca.

**Por qué.** «Configurar reproducción» anunciaba el origen nuevo por `finca/origen` en el acto, pero las filas del
CSV nuevo entraban en la cola del nodo *Ritmo* detrás de las que quedaban de agosto, que siguieron saliendo hasta
18 minutos. El gemelo cambió de modelos y la maqueta, InfluxDB y Grafana cambiaron de rótulo, mientras lo que
salía era la otra finca. Ninguna prueba lo cubría: las del flujo prueban cada función por separado, los ensayos
de §8.4.3 pulsaban «⏹ Parar» antes de cambiar y `verificar.py` también. El README lo decía («la segunda
reproducción se pone a la cola de la primera»), pero no que el rótulo cambiaba antes que los datos.

**Reproducido sin Docker**, con Mosquitto 2.0.18, Node-RED 4.1.18 y el servicio de verdad: se pulsa un ▶ y, 5 s
después y sin «⏹ Parar», el otro, y se compara cada lectura de humedad que llega con las dos tablas
(`docs/evidencias/cambio_de_demo_sin_parar_2026-12-06.txt`):

- **De agosto a la simulación**, en los 12 s siguientes. Con la versión 7, 266 lecturas del registro real
  rotuladas «simulación» (el S3 al 0 %). Con la 7.1, ninguna: la primera lectura es la de las 06:00 de la
  simulación.
- **De la simulación a agosto**, que es el sentido grave: lo simulado aparece como dato real. Con la versión 7,
  285 lecturas de la finca simulada rotuladas «registro». Con la 7.1, ninguna.

**La corrección (versión 7.1).** Cada ▶ vacía la cola del *Ritmo*, como «⏹ Parar», y marca las filas de su
reproducción; «Filtrar ventana» y «Publicar como sensores» descartan las de otra. La maqueta en directo vacía lo
que tiene al cambiar el origen. Hay cuatro pruebas nuevas (PRU-35): tres del flujo y una de la maqueta.
`verificar.py --simulacion` pulsa ahora la simulación con agosto en marcha y comprueba que no sale ninguna fila
de agosto: con la 7.1, 62 de 62 (58, 61 y 65 con las otras opciones). Contra la cadena de la 7, la misma
comprobación da 3 fallos que señalan el flujo y el servicio antiguos, entre ellos «122 lecturas de agosto (la
primera, 2025-07-25 01:20:00) salieron rotuladas como simulación». Al arrancar la 7.1 sobre el volumen con el
flujo de la 7 sin tocar: «[finca] El flujo del volumen era el del kit 7 (4-dic-2026), sin cambios: actualizado al
de esta versión (copia en flows_anterior.json)», con el fichero idéntico al del kit y la copia idéntica al que
había. Con el flujo de la 7 tocado a mano, no lo toca, y `verificar.py --simulacion` da 2 fallos que lo señalan.
Las grabaciones sin MQTT de agosto y de la simulación salen idénticas byte a byte a las de la versión 7.

**Lo que no se hizo.** Levantar la 7.1 con Docker: queda pendiente en el PC del autor, con `verificar.py
--con-fallo` y agosto (61) y `--simulacion` (62).

**Lo que enseña.** El fallo no salió en las pruebas, sino al usar el sistema como lo usaría cualquiera. Probar
cada pieza no basta: hay que probar las secuencias de uso. Y un rótulo es una afirmación sobre los datos, así que
también hay que comprobarla: lo que dice el rótulo y lo que sale tienen que venir de la misma reproducción.

### 8.4.5 Avisos por correo (7 y 8-dic-2026, versión 7.2)

**Qué se añade.** Un servicio aparte (`python/avisos_correo.py`) que manda por correo las averías que alguien
tiene que ir a arreglar: sonda caída o congelada, un sector sin datos, riego sin efecto y el gemelo caído. Una vez
cada avería, como mucho 2 por hora y de cero en cada ▶ Demo (decisión D-24). «Regar», el peligro, la red caída
y el residuo no mandan correo.

**Cómo se ha probado, sin Docker y sin una cuenta de verdad** (`docs/evidencias/ensayo_correo_7_2_2026-12-07.txt`):

- **PRU-36 y PRU-37**, 15 pruebas automáticas (`pruebas/test_avisos_correo.py`). Qué pide correo y cuántos, y el
  envío por SMTP contra un servidor de correo de mentira en el mismo ordenador, que comprueba el asunto, el texto y
  la contraseña. Con una contraseña mala o sin conexión, el servicio dice por qué y sigue en marcha.
- **PRU-38**, la demo de la exposición con Mosquitto, Node-RED y el servicio del gemelo de verdad. Salen **2
  correos en 92 s**: «Sonda caída en el sector 3» a los 8 s de pulsar «▶ Demo: agosto», y «Gemelo caído» 0,1 s
  después de parar el gemelo. La simulación no manda ninguno: solo da avisos «Regar». La red caída del paso 1 (a
  los 19 s) no manda correo, como estaba decidido.
- **Bloque 10 de `verificar.py`** en cuatro casos: sin cuenta, 3 de 3; cuenta buena, 3 de 3; contraseña mala, el
  fallo dice que hace falta una contraseña de aplicación; servicio parado, el fallo dice que no está en marcha. En
  los cuatro casos, el servidor de mentira no recibió ningún correo: la comprobación entra y sale sin mandar.

**Con Gmail de verdad (8-dic-2026).** En el portátil del autor, el ordenador de la exposición, con la versión 7.2
en Docker y su cuenta de Gmail en `.env` (con una contraseña de aplicación), se pulsó «▶ Demo: agosto». A los pocos
segundos llegó a su buzón «Gemelo del riego: Sonda caída en el sector 3 (tomate en maceta)», con qué ha pasado, qué
hacer, la hora de la finca (25-jul-2025, 06:00) y la hora del aviso (8-dic-2026, 06:56:51) (figura 8.3). Gmail
aceptó la conexión cifrada (SMTP con SSL, puerto 465) y la cuenta. Ese mismo día, el bloque 10 de `verificar.py`
entró en Gmail con la cuenta y salió sin mandar nada (§8.4.6).

![Figura 8.3. El correo de la avería del sector 3, recibido en Gmail.](../capturas/vivo/correo_real_gmail_2026-12-08.png)

*Figura 8.3. El correo de la avería del sector 3, recibido en Gmail el 8-dic-2026 durante la demo de agosto, con la
versión 7.2 en Docker. La dirección de la cuenta está tapada. Fuente: captura del autor.*

Algunas redes, como las de muchas universidades, bloquean el correo saliente: entonces la página dice «no llego a
smtp.gmail.com» y el aviso sigue saliendo en la maqueta y en Grafana.

### 8.4.6 El despliegue en el portátil de la exposición (8-dic-2026, versión 7.2)

En el portátil con el que se expone, con Docker y la 7.2, `docker compose exec gemelo python verificar.py
--con-fallo` se pasó tres veces. Las dos primeras salidas están en `docs/evidencias/verificacion_portatil_2026-12-08_0726.txt`
y `…_0735.txt`.

*Tabla 8.9. Las tres pasadas de `verificar.py` en el portátil. Fuente: salidas de `verificar.py`; la tercera la
comunicó el autor.*

| Hora | Resultado | Qué pasaba | Qué se hizo |
|---|---|---|---|
| 07:26 | 59 de 64 | El volumen de Node-RED tenía el flujo de un kit de noviembre (anterior a la 6, cargado a mano): sin lago de datos, sin fallos provocados y sin el origen de los datos, y por eso sin el botón de la simulación. Además, el correo salía «sin configurar»: el `.env` se había quedado en la carpeta anterior | Empezar Node-RED de cero, como dice el README para quien viene de una versión anterior a la 6 (se borra solo el volumen de Node-RED), y copiar el `.env` |
| 07:35 | 63 de 64 | La tabla «Qué hacer» dijo del S5 (arándano, 73 %) «Óptimo» y «regar ya» a la vez, y seguía así al volver a mirar 1,5 s después | Buscar la causa (abajo) |
| Hacia las 8:00 | 64 de 64 | Todo coherente, también el bloque 10 con Gmail | — |

**El fallo de la tabla no se ha podido reproducir.** Se repitió la misma secuencia (agosto, red caída provocada y
vuelta) con el mismo flujo y el mismo servicio del gemelo, con InfluxDB vacío y con una reproducción anterior
dentro de la última hora, y la tabla emulada no se contradice en ninguna fila. A esa hora de la finca (25-jul,
06:10), el gemelo dice que al arándano le faltan más de 72 h para el umbral de riego, no «ya». La explicación más
probable es que la tabla juntara la humedad de ese momento con una previsión del gemelo de otra prueba de esa
mañana, hecha con el flujo viejo y todavía dentro de la hora que mira el panel. No se ha demostrado. Desde ese
día, cuando la tabla se contradice, `verificar.py` dice de qué hora es la humedad y de qué hora es el punto del
gemelo que junta, y cuántos puntos del gemelo han llegado en el último minuto.

**Lo que enseña.** Las dos cosas que fallaron solo podían salir en otra máquina: un volumen de Docker con el
estado de una instalación vieja y un `.env` que se queda en otra carpeta. Las dos estaban previstas en el README;
ahora la tabla de problemas de `INSTALAR.md` las nombra. Y una vez más (§8.4.4), lo que se rompe no es una pieza,
sino una secuencia: varias pruebas seguidas que dejan datos de una en la ventana de la siguiente.

### 8.4.7 El asistente con un modelo de lenguaje real (8-dic-2026)

Hasta ese día, el asistente solo se había probado con reglas y con un servidor de modelo de lenguaje simulado
(PRU-24). En el portátil se instaló Ollama con `qwen2.5:3b` (unos 2 GB) y se activó en `docker-compose.yml`.

Antes de probarlo se corrigió una espera: la página del asistente espera al gemelo 10 s, y el asistente esperaba al
modelo hasta 15 s. Con un modelo lento, la página decía «el servicio no responde» aunque las reglas habrían
contestado. Ahora se le espera 8 s (`ASISTENTE_LLM_ESPERA`) y, si tarda más, contestan las reglas (PRU-24 lo
comprueba).

*Tabla 8.10. Cinco preguntas al asistente con Ollama (qwen2.5:3b). Fuente: página del asistente (figura 8.4).*

| Pregunta | Quién tradujo | Resultado |
|---|---|---|
| ¿Cuándo tengo que regar el calabacín? | Reglas | Bien. Era la primera: el modelo aún se estaba cargando |
| ¿Qué pasa si no riego el arándano en 2 días? | Modelo | **Mal traducida**: simula 24 h, no 48. La respuesta lo dice («a 24 h») y no inventa cifras; las reglas la traducen bien |
| ¿Qué pasa si riego 20 litros el arándano? | Modelo | Bien: «no lo sé», porque el riego registrado no explica la humedad de ese sector |
| ¿Qué sector va peor esta semana? | Reglas | Bien. El modelo no contestó a tiempo o su respuesta no pasó el saneado |
| Riega el sector 4 | Modelo | No actúa, pero contesta un genérico «No lo sé…»: el modelo devuelve la acción nula sin decir por qué, y con reglas la respuesta explica que el asistente no tiene ninguna acción sobre la finca |

![Figura 8.4. El asistente con Ollama en el portátil del autor.](../capturas/vivo/asistente_ollama_2026-12-08.png)

*Figura 8.4. Las cinco preguntas con Ollama (qwen2.5:3b) en el portátil del autor, 8-dic-2026. Cada respuesta dice
quién la tradujo («origen: ia» o «origen: reglas»), su confianza y la hora de la finca. Fuente: captura del autor.*

**Conclusión.** Funciona, y lo que lo hace seguro aguanta: el modelo no aporta ninguna cifra, no puede actuar y, si
falla o tarda, contestan las reglas. Pero no está evaluado: con un modelo pequeño, una de tres traducciones salió
mal. Lo validado (F0,5 = 0,83) es el asistente con reglas.

### 8.4.8 La copia de seguridad en el portátil (8-dic-2026)

Los guiones de copia (REQ-0030) se usaron por primera vez fuera del entorno de desarrollo en el portátil de la
exposición, con la versión para Windows (`scripts\copia_seguridad.ps1`). La salida del segundo intento está en
`docs/evidencias/copia_seguridad_portatil_2026-12-08_1307.txt`.

*Tabla 8.11. Los dos intentos de copia en el portátil. Fuente: salidas de `copia_seguridad.ps1` que pasó el autor.*

| Hora | Qué pasaba | Resultado |
|---|---|---|
| 13:05 | Docker Desktop estaba cerrado. Todas las órdenes de `docker` fallaron (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`), pero el guion siguió hasta el final y escribió «Hecho.» | **No se copió nada**, aunque el guion dijera lo contrario: la carpeta `copias\2026-12-08_1305` no tiene InfluxDB, ni Node-RED, ni Grafana |
| 13:07 | Docker Desktop abierto y los seis contenedores en marcha | **Copia completa**: InfluxDB 5,24 MB (metadatos y 36 shards), Node-RED 11 MB (antes de quitar `node_modules`), Grafana 1,79 MB y el registro del asistente |

**El fallo era del guion.** En Windows PowerShell, `$ErrorActionPreference = "Stop"` no para un guion cuando falla
un programa externo como `docker`: hay que mirar su código de salida, y el guion no lo miraba. Por eso una copia
vacía terminaba en «Hecho.». Es peor que un error, porque no se descubre hasta el día en que hace falta restaurar.
La versión para Linux (`copia_seguridad.sh`) sí paraba, con `set -e`, pero tampoco comprobaba Docker antes de
empezar ni borraba la copia a medias. Además, cada «·» salía como «Â·»: los tres `.ps1` del kit estaban en UTF-8
sin BOM, y Windows PowerShell 5.1 los lee como ANSI.

**Corrección, el mismo día.** Los cuatro guiones (copia y restauración, en `.ps1` y en `.sh`) comprueban antes de
empezar que Docker responde y que InfluxDB, Node-RED y Grafana están en marcha; si no, dicen qué hacer y no tocan
nada. Paran en la primera orden que falla: la copia borra lo que llevaba y la restauración dice qué partes ya ha
restaurado (y vuelve a arrancar Grafana si la había parado). Solo escriben «Hecho» cuando todo ha ido bien, y la
copia comprueba al final que cada parte está y no está vacía. Los `.ps1` van ahora en UTF-8 con BOM.

**Su prueba.** `sh pruebas/guiones_copia/probar.sh` los prueba sin Docker, contra un `docker` de pega que simula cada
caso: Docker apagado, un contenedor parado, una orden que falla a mitad de la copia, una copia incompleta, un fallo
al restaurar InfluxDB, un fallo con Grafana parada, cancelar y los casos buenos. Pasan los 20 casos: 10 con `sh` y 10
con PowerShell 7.4 para Linux (`docs/evidencias/guiones_copia_docker_de_pega_2026-12-08.txt`). Contra los guiones de
antes, la misma prueba falla como falló el portátil: con Docker apagado, el `.ps1` terminaba bien, escribía «Hecho.»
y dejaba una carpeta de copia. No entra en `probar.sh` (las 100 comprobaciones). **Falta probarlos en Windows
PowerShell 5.1 y con Docker de verdad**: la copia de las 13:07 se hizo con el guion antiguo. (Hecho el 9-dic:
§8.4.10.)

**Lo que falta: restaurar.** Una copia que nunca se ha restaurado no está probada. El criterio de REQ-0030 (borrar
el volumen de InfluxDB, restaurar y volver a ver los datos en Grafana) sigue sin cumplirse, y el requisito sigue en
«parcial». (Restaurada el 9-dic: §8.4.10.)

**Lo que enseña.** Como la tabla «Qué hacer» del 3-dic (§8.4.1), era algo que parecía funcionar y daba una
respuesta falsa. Las pruebas automáticas no lo cubrían: los guiones de operación necesitan Docker, se habían dejado
para el final y no se había probado qué hacen cuando algo falla.

### 8.4.9 La simulación y los paneles de Grafana, en el portátil (9-dic-2026)

En el portátil de la exposición, con Docker y la 7.2, el autor pasó `verificar.py --simulacion` y, con la demo de
agosto en marcha, sacó tres capturas de Grafana: una de cada panel y otra con el servicio del gemelo parado. La
salida está en `docs/evidencias/verificacion_portatil_simulacion_2026-12-09_0351.txt`, y las capturas, en
`capturas/vivo/`.

**La simulación, con Docker y la 7.2: 65 de 65.** Al pasar de agosto a la simulación sin «⏹ Parar» no salió
ninguna fila de agosto. El reproductor dijo el origen, el gemelo cargó los modelos de la finca simulada (sectores 1
a 5) e InfluxDB lo tenía apuntado. Las 21 consultas de Grafana devolvieron filas y la tabla «Qué hacer» no se
contradijo. En ese portátil el asistente tiene Ollama: su negativa a regar fue el «No lo sé» genérico de §8.4.7.

**Al archivarla salió un fallo de `verificar.py`.** La línea «el reloj de la finca avanza — 06:00 → 00:00» va
hacia atrás. La comprobación buscaba la segunda hora entre todo lo recibido, también las filas de agosto de antes
del cambio, y dio por bueno el reloj de la simulación con una fila de agosto. No había comprobado nada. Que el
reloj de la simulación avanzaba lo dicen otras dos líneas de la misma salida: la regla a las 06:20 y la válvula a
las 07:10. Corregido el mismo día: ahora solo mira lo que llega después de la primera hora de la reproducción que
toca, y la prueba unitaria de PRU-26 lo comprueba con dos filas de agosto delante. Con la búsqueda de antes, esos
mismos mensajes dan el «06:00 → 00:00» del portátil.

![Figura 8.5. El panel técnico con los datos caducados, en el portátil del autor.](../capturas/vivo/panel_tecnico_caducado_2026-12-09.png)

*Figura 8.5. El panel técnico durante la demo de agosto, 9-dic-2026, con un corte real del registro (no hay
lecturas desde las 11:40 del 26-jul). Arriba, la franja del origen; a la izquierda, el servicio del gemelo y la
última humedad recibida (R4); en la tabla, la hora de la finca del último dato (R2), su edad y «CADUCADO» en rojo
(R1 y R3). Fuente: captura del autor.*

**El panel técnico, con datos caducados (figura 8.5).** La franja dice «Registro real de la finca». Los cinco
sectores salen «CADUCADO» en rojo, con la hora de la finca de su último dato y 200 min de edad, más de los 30 que
admite R1 (el S3, con la sonda caída, lleva 1990 min). Arriba, el servicio «EN MARCHA» y la última humedad recibida
hace 4 s. Los 4 s y los 200 min no se contradicen: uno se mide con el reloj y el otro con la hora de la finca, y la
demo va 3000 veces más deprisa (200 min son 4 s de demo). Con esto, REQ-0020 se cumple.

![Figura 8.6. La vista para quien decide, en el portátil del autor.](../capturas/vivo/vista_decision_agosto_2026-12-09.png)

*Figura 8.6. La vista para quien decide durante la demo de agosto, un par de minutos después de la simulación,
9-dic-2026. Fuente: captura del autor.*

**La vista para quien decide (figura 8.6).** Ninguna fila se contradice según la regla de la tabla: S1, S2 y S4
en «Estrés» y «Regar ya», y el S3, con la sonda caída, «Revisar la sonda». El S5 dice «Estrés» y «Nada que hacer»,
y no es un fallo de la consulta: es el límite del arándano de la tabla 8.12. El dataset pone su umbral de riego
(50 %) por debajo del de estrés (70 %), y el gemelo prevé que no bajará del 50 % hasta dentro de 10 h.

**Pero la fila del S3 junta dos fincas.** En el registro, el S3 no tiene gemelo; aun así, su fila enseña «regar
en 5 h», un 45 % dentro de 24 h y una habilidad de 0,34. Son del gemelo de la simulación, de un par de minutos
antes: la tabla mira la última hora, y en esa hora el último punto del gemelo del S3 es de la simulación. La acción
es la correcta, porque la sonda está caída, pero son números de la finca simulada debajo de la franja «Registro
real de la finca». Es la mezcla que se suponía el 8-dic para la fila del S5 (§8.4.6), ahora vista en pantalla. Por
eso REQ-0026 y REQ-0039 siguen en «parcial». La corrección prevista es que cada punto del gemelo y de los KPI diga
de qué finca es (Node-RED ya lo sabe) y que la tabla use solo los de la que está en marcha. No se ha hecho: cambia
el flujo de Node-RED y la consulta, y no se puede probar con Docker antes de la exposición. Hasta entonces, en la
demo no se vuelve a agosto después de la simulación.

![Figura 8.7. El panel técnico con el servicio del gemelo parado, en el portátil del autor.](../capturas/vivo/gemelo_parado_grafana_2026-12-09.png)

*Figura 8.7. El panel técnico con el servicio del gemelo parado, 9-dic-2026, con la demo de agosto en marcha.
«PARADO» en rojo (R4), y la última humedad llegó hace 147 ms. Fuente: captura del autor.*

**El gemelo parado (figura 8.7).** Con el servicio del gemelo parado, el panel «Servicio del gemelo (R4)» dice
«PARADO» en rojo, y a la vez la última humedad llegó hace 147 ms: la validación, las reglas y el registro siguen sin
él. Faltaba verlo en Grafana. Al pararlo, su testamento llega en 0,02 s (§8.4) y el panel se refresca cada 5 s. Con
esto, REQ-0021 se cumple. La tabla de los KPI se queda con lo último que calculó el gemelo («al día», 10 min): los
calcula el servicio, y mientras está parado no se renuevan. El aviso de la izquierda es el que dice que no hay que
fiarse de ellos.

**Lo que enseña.** Las dos cosas salieron al leer con calma lo que ya había pasado: una línea de una salida en la
que todo estaba bien y una fila de una captura. Las comprobaciones automáticas miran lo que se les ha dicho que
miren: `verificar.py` mira que una fila no se contradiga, no de qué finca es cada número.

### 8.4.10 La copia y la restauración en el portátil (9-dic-2026)

En el portátil, con Docker y la 7.2, se hizo lo que pide el criterio de REQ-0030: copiar, borrar el volumen de
InfluxDB, restaurar y volver a ver los datos en Grafana. Era la primera vez que los guiones corregidos el 8-dic
(§8.4.8) se usaban con Docker de verdad y con Windows PowerShell 5.1. Todas las salidas, en el orden en que se
ejecutaron, están en `docs/evidencias/copia_y_restauracion_portatil_2026-12-09.txt`.

**Cómo fue.** A las 04:06, una copia completa: InfluxDB (5,8 MB, 36 shards), Node-RED, Grafana y el registro del
asistente, con los acentos bien y la orden para restaurarla al final. Después se borró el volumen de InfluxDB. La
orden de restaurar se lanzó con `copias\2026-12-09_XXXX`, el marcador de las instrucciones que se seguían (las dio la
IA, docs/10) sin cambiarlo por la hora de la copia: el guion no tocó nada, como debe, pero dijo «la copia está
incompleta: falta influxdb», y eso despista, porque la carpeta no existía. A las 04:08 se hizo otra copia, ya del
InfluxDB recién creado (68 kB), y otro borrado. A las 04:27 se restauró la copia de las 04:08: es la que indicó la IA,
que solo había visto la parte de la salida posterior a la de las 04:06. Devolvió las cuatro partes y escribió
«Hecho». No se perdió nada: la copia de las 04:06, con el histórico entero, sigue en `copias\2026-12-09_0406`.

![Figura 8.8. Las lecturas al 101 % en la medida crudo, después de restaurar.](../capturas/vivo/influx_crudo_101_2026-12-09.png)

*Figura 8.8. Explorador de InfluxDB en el portátil, 9-dic-2026 a las 04:41: las lecturas de humedad por encima del
100 % de la última hora, en la medida crudo, con su valor y su hora de origen (`ts_origen`). `_time` va en UTC:
las 03:07 son las 04:07 en España. Fuente: captura del autor.*

![Figura 8.9. Las mismas lecturas en la medida calidad.](../capturas/vivo/influx_calidad_101_2026-12-09.png)

*Figura 8.9. Las mismas lecturas en la medida calidad, con su motivo y su sector (primera de dos páginas de
resultados). Consulta: `from(bucket: "finca") |> range(start: -1h) |> filter(fn: (r) => r._measurement ==
"calidad")`. Fuente: captura del autor.*

**Lo que devolvió, visto en InfluxDB (figuras 8.8 y 8.9).** Después de restaurar, en el explorador de InfluxDB se
buscaron las lecturas imposibles de la última hora, las de humedad por encima del 100 %. Salen tres. Dos son del S5
(25 y 26-ago) y se escribieron a las 04:07:20 y a las 04:07:50, antes del borrado: han vuelto con la copia. La
tercera, del S4 (4-ago, a las 08:30), llegó a las 04:39 con la demo que se lanzó después, a los 5 min de demo, como
tocaba. Cada una está en la medida crudo, con su valor (101) y su hora de origen, y en calidad, con el motivo
`humedad_fuera_de_rango`, a milisegundos una de otra. Era lo que faltaba de REQ-0004 y REQ-0034, que se cumplen.

**Pero Grafana no volvió.** A las 04:49 no contestaba: se reiniciaba en bucle con «attempt to write a readonly
database». `docker cp` deja lo que copia dentro de un contenedor a nombre de root, y Grafana funciona con su propio
usuario, así que no podía escribir en la base de datos recién restaurada. A Node-RED le pasaba lo mismo con sus
ficheros: seguía en marcha porque solo los lee, pero no habría podido guardar nada. Y el guion había escrito
«Hecho»: el mismo error del 8-dic (§8.4.8), un guion que da por bueno lo que no ha comprobado. La prueba contra el
`docker` de pega no lo podía ver, porque los dueños de los ficheros solo existen con Docker de verdad. Se arregló a
mano, orden por orden: parar Grafana, devolverle `grafana.db` (`chown`) y arrancarla, y devolver a Node-RED su
carpeta `/data`. Ese último `chown` falló en `/data/datos`, que está montada de solo lectura, sin consecuencias.

![Figura 8.10. Los datos restaurados, en Grafana.](../capturas/vivo/grafana_despues_de_restaurar_2026-12-09.png)

*Figura 8.10. El panel técnico a las 05:01 del 9-dic-2026, con «Last 1 hour», después de arreglar Grafana. En la
humedad del S4, el trozo de hacia las 04:07 es lo que devolvió la restauración; la línea recta, el hueco, y desde las
04:31, la demo que se lanzó después. Fuente: captura del autor.*

**Los datos, en Grafana (figura 8.10).** Con Grafana en marcha, el panel técnico enseña el trozo de datos de hacia
las 04:07, que se escribió antes del borrado y volvió con la copia, luego el hueco y después la demo nueva. Es lo que
pide el criterio: REQ-0030 se cumple, con el arreglo a mano de arriba.

**Corrección, el mismo día.** Los guiones de restaurar devuelven ahora lo copiado a su usuario: en Grafana,
`grafana.db`; en Node-RED, `/data` y lo que trae la copia, sin entrar en `/data/datos`. Antes de escribir «Hecho»
esperan 15 s y comprueban que Grafana sigue en marcha sin haberse reiniciado; si no, lo dicen y dan la orden para ver
por qué. Si la carpeta de la copia no existe, lo dicen así y enseñan las copias completas que hay, la más reciente
primero. La copia para Linux dice al terminar cómo restaurarla, como ya hacía la de Windows. La prueba de los
guiones tiene dos casos más en cada intérprete y comprueba las órdenes de los dos `chown`: pasan los 24
(`docs/evidencias/guiones_copia_docker_de_pega_2026-12-09.txt`), y contra los guiones de antes los nuevos fallan.
**Falta repetir la restauración con el guion corregido y Docker de verdad** (tabla 8.12).

**Las versiones que estaban en marcha.** En el mismo portátil se leyeron las versiones de lo que funcionaba: Grafana
13.2.1 (con la etiqueta `latest`), Mosquitto 2.1.2 (con la etiqueta `2`) e InfluxDB 2.7.12
(`docs/evidencias/versiones_portatil_2026-12-09.txt`). `docker-compose.yml` fija desde ese día Grafana en
`grafana/grafana:13.2.1` y Mosquitto en `eclipse-mosquitto:2.1.2-alpine`, que es como Docker Hub publica esa
versión. Con eso, REQ-0032 se cumple. Grafana no vuelve a una versión anterior: con un volumen creado por una más
nueva, hay que poner la suya (§7.1). El portátil sigue con las etiquetas de antes, que eran esas mismas versiones; el
fichero nuevo no se ha levantado de cero.

**Lo que enseña.** Lo que alguien va a ejecutar copiando órdenes tiene que poder copiarse tal cual: un marcador
que hay que cambiar a mano acaba ejecutado sin cambiar, y quien da las órdenes tiene que ver la salida entera. Un
mensaje de error tiene que decir lo que pasa, no lo primero que el guion comprueba. Y la prueba de aceptación se hace
con Docker de verdad: los dos fallos de la restauración, el dueño de los ficheros y el «Hecho» sin mirar, no salen
contra un `docker` de pega.

## 8.5 Resolución y límites

Lo que no funciona, lo que no se ha comprobado y lo que se rompería, con su siguiente paso.

*Tabla 8.12. Límites del gemelo. Fuente: elaboración propia a partir de las pruebas de este capítulo.*

| Límite | Qué significa en la práctica | Siguiente paso concreto |
|---|---|---|
| **Al registro de riego le falta el 89 % del agua de S5 y el 48 % de la de S4** (§6.8) | El gemelo no puede prever el arándano en temporada de riego (habilidad −6,4 en agosto) ni recomendar una dosis | Reconstruir el riego desde `raw_actuators.csv` sin el filtro de 15 min y recalibrar M2 y M3 |
| **La tabla de decisión puede juntar datos de dos pruebas** (§8.4.6 y §8.4.9) | El 8-dic, en el portátil, dijo del arándano «Óptimo» y «regar ya» durante al menos 1,5 s, y no se pudo reproducir. El 9-dic, con agosto después de la simulación, la fila del S3 enseñaba la previsión y la habilidad del gemelo de la simulación: en el registro, el S3 no tiene gemelo. Pasa mientras queden en la hora que mira el panel puntos de otra prueba | Que cada punto del gemelo y de los KPI diga de qué finca es (Node-RED ya lo sabe) y la tabla use solo los de la que está en marcha. Hasta entonces, en la demo no volver a agosto después de la simulación; si se vuelve, decirlo |
| **La finca simulada no está validada contra la finca** (§6.11) | Sus cifras (agua, número de riegos, horas hasta «Óptimo») dependen de un agua útil y una superficie supuestas (tabla 6.16). No dice cuánta agua necesitaría la finca ni cuánto estrés se evitaría | Con el riego reconstruido (primer límite), calibrar la respuesta al riego de cada sector con datos y repetir la simulación |
| El lazo de la simulación se cierra dentro del simulador | La cadena reproduce un riego ya decidido: no manda órdenes, y un fallo provocado en directo no cambia el riego simulado | Un simulador en línea que reciba la orden por MQTT y devuelva la lectura, para probar los enclavamientos en directo |
| Las pruebas miraban piezas, no secuencias de uso (§8.4.4) | El 6-dic, usándolo, el autor vio datos de una finca con el nombre de la otra. Ninguna prueba pulsaba un ▶ con otra demo en marcha. Puede quedar otra secuencia sin probar | Corregido en la 7.1 y probado en los dos sentidos (PRU-35). Antes de exponer, ensayar la demo entera en el orden del guion y anotar lo que no cuadre |
| En Grafana el origen se dice para ahora, no para cada punto | Al pasar de una reproducción a otra, durante la ventana del panel hay puntos de las dos, y la franja solo nombra la última. En las gráficas se ve; en la tabla, no (fila anterior) | Llevar el origen como etiqueta en cada medida |
| La vista para quien decide no enseña una sonda congelada | Sale el aviso (panel técnico) y la maqueta pone el sector en gris, pero la tabla sigue dando el estado del cultivo | Añadir el estado «Sonda congelada» a la tabla, validado con el valor que repite |
| S5 da 23,5 avisos de residuo por semana | Nadie atiende 3 avisos al día: se acaban ignorando | Con el riego en bruto como entrada, el residuo debería volver a su banda. Hasta entonces, agruparlos en un resumen diario |
| La previsión de S4 no mejora a la persistencia (habilidad 0,06) | No se puede decidir el riego del calabacín con ella | Modelo de dos compartimentos (bulbo del gotero y resto del suelo) y una segunda sonda |
| El KPI de estrés está en aviso del 86 al 99 % del tiempo | No decide nada. En el arándano la tabla dice «Estrés» y «nada que hacer» en el 56 % de agosto: el dataset pone el umbral de riego (50 %) por debajo del de estrés (70 %) | Contrastar los umbrales del dataset con quien cultiva |
| Si cae el broker se pierden las lecturas de ese rato | A velocidad real, hasta una lectura por sonda en una caída de 15 s. El hueco se avisa | QoS 1 con sesión persistente en el conector, o memoria en la pasarela |
| Hora local sin zona | El último domingo de octubre una hora se repetiría | Publicar `ts` en UTC con su desfase |
| Los avisos de vuelta del vigilante dependen del orden de llegada dentro de una fila (§8.4.2) | En vivo, 10 de los 269 avisos llevan la hora de la lectura anterior a la de la grabación | Que el vigilante cuente solo las lecturas de filas anteriores |
| Broker sin usuario, token en el repositorio, sin cifrado (REQ-0033) | Cualquiera en la red puede publicar una lectura falsa | Pasos de §4.7 |
| Node-RED se suscribe con QoS 0 a respuestas y estados | Una respuesta perdida obliga a repetir la pregunta (la página lo dice a los 10 s) | Suscripción con QoS 1 y escritura en InfluxDB con hora de origen |
| Sin cola si InfluxDB se cae | Se pierde lo que no se escribió. Los avisos siguen saliendo por MQTT | Activar el reintento del nodo de InfluxDB o escribir desde una cola |
| **La restauración se ha probado una sola vez, con una copia de dos minutos y un arreglo a mano** (§8.4.10) | Los datos volvieron a InfluxDB y a Grafana, pero Grafana no arrancó hasta devolverle su base de datos. El guion corregido solo se ha probado contra un `docker` de pega, y una copia grande (la de las 04:06: 5,8 MB y 36 shards) no se ha restaurado | Restaurar la copia de las 04:06 con el guion corregido y Docker de verdad, y repetir el ensayo cada trimestre (tabla 8.14) |
| **El asistente con un modelo de lenguaje real no está evaluado** (§8.4.7) | Con Ollama y un modelo pequeño tradujo mal una de tres preguntas («2 días» como 24 h), y su negativa a regar es un «No lo sé» genérico | Pasar el conjunto ciego con el modelo y, cuando devuelva la acción nula, dar el motivo de las reglas. Hasta entonces, lo validado es el asistente con reglas |
| Umbrales de aceptación fijados con los resultados a la vista (§6.2) | REQ-0017 y REQ-0018 describen lo conseguido; no son una prueba ciega | Fijar los criterios de la siguiente versión antes de reentrenar |
| CONOPS contrastado con una sola persona, que no cultiva (§1.10) | Lo entendió, pero quien riega podría echar en falta otra cosa | Enseñárselo a quien programe riegos y anotar lo que diga |

**Nivel de madurez que queda demostrado.** Informativo (nivel 2) en los cuatro sectores con dato. Predictivo
(nivel 3) solo en el arándano y solo cuando no se riega. No llega a prescriptivo porque ningún modelo sabe cuánto
sube la humedad con un riego: en S5 no tiene ese término y en S4 está calibrado con la mitad del agua. No llega a
autónomo por decisión de diseño (§1.7). Según el flujo de datos es una **sombra digital** con una persona en el
lazo de retorno. La finca simulada (§6.11) enseña el lazo cerrado sobre un modelo y no cambia este nivel.

## 8.6 Plan de sostenimiento

*Tabla 8.13. Usuarios y roles del sostenimiento. Fuente: elaboración propia. En el proyecto los ejerce el autor.*

| Rol | Quién (tabla 1.1) | Responsabilidad |
|---|---|---|
| Operación diaria | U1, responsable de riego | Atender los avisos de decisión y decir cuándo un aviso no tenía sentido |
| Mantenimiento del campo | U2, técnico | Atender `sonda_caida`, `sonda_congelada`, `sin_datos`, `red_caida` y `riego_sin_efecto` |
| Responsable del gemelo | U3, analista | Modelos, umbrales, versiones, copias y este documento |
| Decisión de inversión | U4, dirección | Aprobar sensores nuevos y cambios de alcance |

*Tabla 8.14. Tareas periódicas, con responsable y periodicidad. Fuente: elaboración propia.*

| Tarea | Cómo | Cada cuánto | Responsable |
|---|---|---|---|
| Comprobar que la cadena está viva | `docker compose ps` y `python verificar.py` | Al arrancar y cada semana | U3 |
| Copia de seguridad | `scripts/copia_seguridad.sh` | Cada día, y antes de cambiar un modelo o el flujo | U3 |
| Ensayo de restauración | `scripts/restaurar.sh` en una máquina de prueba | Cada trimestre | U3 |
| Revisar la carga de avisos por sector | Medida `alerta`. Más de 1 al día sostenido: revisar la regla o el dato | Cada semana | U3 con U1 |
| **Revalidar los modelos** | KPI de habilidad de 7 días. Si baja de 0,1 durante 14 días seguidos, reentrenar | Cada semana | U3 |
| Reentrenar | `python entrenar_gemelo.py`. Se despliega solo si la habilidad en prueba no empeora y `probar.sh` pasa entero | Al cambiar de cultivo o de temporada, o cuando lo pida la revalidación | U3 |
| Recalcular las bandas de residuo | `python entrenar_gemelo.py --solo-umbrales` | Tras cambiar una regla de residuo | U3 |
| Revisar los umbrales agronómicos | Con quien cultiva | Cada campaña | U1 y U3 |
| Actualizar las imágenes | Cambiar la versión en `docker-compose.yml`, pasar `probar.sh --todo` y `verificar.py` | Cada semestre, o ante un aviso de seguridad | U3 |
| Verificar el registro del asistente | `python asistente.py --verificar-registro` | Cada mes | U3 |

**Incidencias.** Cada fallo se anota con la fecha, el síntoma, la causa y la prueba que lo cubre desde entonces.
Las de este proyecto están en §7.7 (despliegue del 23-nov) y en §8.4 (ensayo del 3-dic). Regla: un fallo no se da
por cerrado hasta que hay una prueba automática que lo habría detectado.

**Actualizaciones y vuelta atrás.** Los modelos, el flujo y los paneles están en el repositorio. Volver a la
versión anterior es recuperar el fichero y reiniciar el contenedor (§7.4).

**Riesgos de obsolescencia.** (1) Flux está en mantenimiento y no existe en InfluxDB 3 [20]: las 21 consultas
habría que reescribirlas en SQL el día que se migre; mientras, InfluxDB 2.7 queda fijado. (2) Node-RED está
fijado en la versión 4.1 porque la 5 no se ha probado. (3) Grafana se fijó el 9-dic en la 13.2.1, la que estaba en
marcha en el portátil; hasta entonces usaba `latest`. No vuelve a una versión anterior: con un volumen creado por
una más nueva, hay que poner la suya.

**Qué necesita un tercero para mantenerlo.** Este documento, el README, `sh scripts/probar.sh` y
`python verificar.py`. La maqueta 3D funciona sin Docker, como referencia de lo que el sistema debe enseñar.
