# 7. Código, infraestructura y despliegue

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A7 · Repositorio, fichero de orquestación y procedimientos | 1.7 | 9-dic-2026 | Iago Casalderrey Casalderrey |

## 7.1 Qué hay en el repositorio

El repositorio está en <https://github.com/Iago-UIE/kit_finca_arnesano> (rama `main`, una etiqueta por versión).

*Tabla 7.1. Estructura del repositorio.*

| Carpeta | Qué contiene | Componente |
|---|---|---|
| `INSTALAR.md` · `INSTALAR.pdf` | Guía corta de instalación y arranque para quien lo levanta por primera vez | — |
| `documentos_rubrica/` | Un documento de una página por criterio de la rúbrica, en su orden, y la documentación completa en PDF | — |
| `docker-compose.yml` | Orquestación de los seis contenedores, con nombre de proyecto fijo (`kit-finca`) | COMP-13 |
| `.env.ejemplo` | La cuenta de correo de los avisos (7.2): se copia como `.env`, que no se comparte ni va a git | COMP-15 |
| `node-red/` | Flujo de 5 pestañas, imagen propia (Node-RED 4.1 + nodo de InfluxDB) y `arrancar.sh`, que lo carga solo y lo actualiza si es el de una versión anterior sin tocar | COMP-01, 03, 04 |
| `python/` | Gemelo: FAO-56, modelos, servicio MQTT, KPI, detectores, asistente; entrenamiento y evaluación; `verificar.py` (§7.9); la finca simulada (`finca_simulada.py`, `evaluar_simulacion.py`) | COMP-06 a 10 y 14 |
| `grafana/` | Fuente de datos y paneles aprovisionados, generador de la vista para quien decide, prueba de las consultas | COMP-11 |
| `visor/` | Maqueta 3D (un solo HTML), su código fuente, la maqueta en glTF, las grabaciones de agosto y de la finca simulada y sus pruebas | COMP-12 |
| `datos/` | El CSV de la finca (33 259 filas) y el de la finca simulada (5 436 filas; no son datos de la finca) | COMP-14 el segundo |
| `pruebas/` | Pruebas automáticas del flujo de Node-RED y del gemelo en Python; en `guiones_copia/`, la de los guiones de copia y restauración | — |
| `scripts/` | Pruebas con una orden, copia de seguridad y restauración (sh y PowerShell), regenerar el CSV | COMP-13 |
| `docs/` | Esta documentación y la trazabilidad (`docs/trazabilidad/trazabilidad.yaml`) | — |
| `.github/workflows/` | Integración continua: las pruebas en cada push | — |

*Tabla 7.2. Versiones de cada pieza. Fuente: `docker-compose.yml`, `Dockerfile` y `package.json`; la última
columna, el ensayo del 3-dic-2026 (§8.4) y lo que estaba en marcha en el portátil el 9-dic-2026 (§8.4.10).*

| Pieza | Versión del kit | Fijada | Versión con la que se ensayó |
|---|---|---|---|
| Mosquitto | `eclipse-mosquitto:2.1.2-alpine` | Sí, desde el 9-dic (antes, solo la mayor: `2`) | 2.0.18 el 3-dic, sin Docker; 2.1.2 en el portátil el 9-dic |
| Node-RED | `nodered/node-red:4.1` + `node-red-contrib-influxdb@0.7.0` | Sí | 4.1.18 y 0.7.0 |
| InfluxDB | `influxdb:2.7` | Sí | Sin Docker no se pudo. Con Docker: 2.7.12 en el portátil el 9-dic |
| Grafana | `grafana/grafana:13.2.1` | Sí, desde el 9-dic (antes `latest`). No vuelve a una versión anterior: con un volumen creado por una más nueva, pon la suya | 13.2.1 en el portátil el 9-dic |
| Servicio del gemelo | `python:3.12-slim`, NumPy, paho-mqtt ≥ 2.0, tzdata | La de Python | Python 3.13, paho-mqtt 2.2.0 |
| Servicio de avisos por correo (7.2) | La misma imagen que el gemelo; el correo, con `smtplib` | La de Python | Python 3.13, el 7-dic, sin Docker |
| Maqueta 3D | three 0.170.0, empaquetada en el HTML | Sí | 0.170.0 |
| Modelos | `gemelo.json` del 22-nov-2026; bandas recalculadas el 3-dic-2026. `gemelo_simulada.json` del 4-dic-2026 (finca simulada) | En el repositorio | Los mismos (el de la simulada no existía) |

## 7.2 Máquina necesaria

Cualquier PC con **Docker Desktop** (Windows o macOS) o Docker Engine con Compose v2 (Linux), 4 GB de RAM
libres y los puertos 1880, 1883, 3000, 8086, 9001 y 8090 libres (el 8090, solo en el propio ordenador, para la
página de los avisos por correo). Para desarrollar y ejecutar las pruebas hacen falta
además Python 3.11 o superior y Node 18 o superior. La maqueta 3D solo necesita un navegador.

## 7.3 Entornos: desarrollo y producción

*Tabla 7.3. Qué se hace en cada entorno y cómo se pasa de uno a otro.*

| | Desarrollo | Producción (demo) |
|---|---|---|
| Dónde | El PC, sin contenedores: Python, Node y un navegador | Los seis contenedores de `docker-compose.yml` (el de avisos por correo, desde la 7.2) |
| Para qué | Entrenar y evaluar modelos, cambiar el flujo o la maqueta, pasar las pruebas | Servir el gemelo: datos, modelos, avisos, paneles y asistente |
| Modelos | `python entrenar_gemelo.py` reescribe `modelos/gemelo.json` y `resultados/` | El servicio lee `modelos/gemelo.json` al arrancar (solo lectura) |
| Datos | El CSV y los resultados de evaluación | Volúmenes de InfluxDB, Node-RED y Grafana |
| Comprobación | `sh scripts/probar.sh` (100 comprobaciones) | `docker compose ps`, `python verificar.py` (§7.9) y guion de la demo (§7.8) |

**Paso de un modelo de desarrollo a producción.** Se reentrena en desarrollo. Antes de pasarlo hay que
comprobar dos cosas: la habilidad a 24 h en el periodo de prueba no puede empeorar la del modelo desplegado
(`resultados/metricas.csv`) y `sh scripts/probar.sh` tiene que pasar entero. Después se ejecuta
`docker compose restart gemelo` y el servicio carga el `gemelo.json` nuevo. Si hay que volver atrás, basta con
restaurar el `gemelo.json` anterior del repositorio y reiniciar.

Las credenciales de producción real son otra cosa (requisito REQ-0033, no cumplido): el entorno actual es de
laboratorio, con el broker abierto y el token en el repositorio. El plan para separarlas está en el capítulo 4.

## 7.4 Arranque, parada y estado

*Tabla 7.4. Procedimientos de operación.*

| Qué | Orden (en la carpeta del kit) | Qué debe pasar |
|---|---|---|
| Arrancar todo | `docker compose up -d --build` | 6 contenedores en marcha. La primera vez construye las imágenes (unos minutos) |
| Activar los avisos por correo | Copiar `.env.ejemplo` como `.env`, poner la cuenta y su contraseña de aplicación · `docker compose up -d` | <http://localhost:8090> dice «Correo configurado»; su botón manda un correo de prueba |
| Ver el estado | `docker compose ps` · `docker compose logs gemelo` · `docker compose logs nodered` | «Conectado al broker» y «[finca] Flujo de la finca cargado» (o, al actualizar, «[finca] El flujo del volumen era el del kit 6 o 6.1 […]: actualizado al de esta versión») |
| Parar (sin perder datos) | `docker compose down` | Se paran y se borran los contenedores; los volúmenes se quedan |
| Reiniciar una pieza | `docker compose restart gemelo` (o `mosquitto`, `nodered`, `grafana`…) | Vuelve en segundos; el gemelo recarga `gemelo.json` y Mosquitto, su configuración |
| Comprobar la cadena | `docker compose exec gemelo python verificar.py` | Lista de comprobaciones con ✔ o ✘ y un fichero en `registro/` (§7.9) |
| Actualizar desde la versión 6, 6.1, 7 o 7.1 | `docker compose up -d --build` · `docker compose restart gemelo grafana` | Node-RED sustituye solo el flujo anterior si nadie lo ha tocado y guarda copia (`flows_anterior.json`); el gemelo y Grafana cargan lo nuevo (REQ-0040) |
| Cargar el flujo nuevo a la fuerza (versión anterior a la 6, o flujo tocado) | `docker compose rm -sf nodered` · `docker volume rm kit-finca_nodered_data` · `docker compose up -d --build` | Node-RED arranca con el flujo del repositorio (borra solo el volumen de Node-RED) |
| Ver la finca simulada | Node-RED, pestaña 1: ▶ Demo: riego automático (simulación); la demo que estuviera en marcha se para sola. O `docker compose exec gemelo python verificar.py --simulacion` | Todas las pantallas dicen «Simulación». Para volver al registro real: ▶ Demo: agosto |
| **Nunca** | `docker compose down -v` | Borra **todos** los volúmenes, también los datos de InfluxDB |

## 7.5 Copia de seguridad y restauración

| Qué se copia | Cómo | Dónde queda |
|---|---|---|
| InfluxDB, el servidor entero (datos, organización, token) | `influx backup` dentro del contenedor | `copias/AAAA-MM-DD_HHMM/influxdb/` |
| Node-RED: flujo, credenciales y contexto | copia de `/data` | `…/nodered/` |
| Grafana: lo que se haya cambiado a mano | copia de `grafana.db` (los paneles del repositorio se aprovisionan solos) | `…/grafana.db` |
| Registro del asistente | copia de `registro/asistente.jsonl` | `…/asistente.jsonl` |
| Versiones de las imágenes | `docker compose images` | `…/versiones.txt` |

```
sh scripts/copia_seguridad.sh                    # Windows: powershell -ExecutionPolicy Bypass -File scripts\copia_seguridad.ps1
sh scripts/restaurar.sh copias/2026-12-01_1830   # Windows: ... -File scripts\restaurar.ps1 copias\2026-12-01_1830
```

Antes de empezar, los guiones comprueban que Docker responde y que InfluxDB, Node-RED y Grafana están en marcha;
si no, lo dicen y no tocan nada. Paran en la primera orden que falla: la copia borra lo que llevaba copiado y la
restauración dice qué partes ya ha restaurado. Solo escriben «Hecho» cuando todo ha ido bien, y se prueban sin Docker
con `sh pruebas/guiones_copia/probar.sh` (§8.4.8). Una copia buena termina
así: «Hecho: copia completa en copias\AAAA-MM-DD_HHMM (InfluxDB … MB · Node-RED … MB · Grafana … MB)», y la
línea siguiente da la orden exacta para restaurarla: se copia tal cual, sin escribir la fecha a mano. La
restauración (`influx restore --full`) pide confirmación, porque sobrescribe los datos actuales. Si la carpeta no
existe, lo dice y enseña las copias completas que hay. Después de copiar, la restauración devuelve los ficheros a su
usuario en Node-RED y en Grafana (`docker cp` los deja a nombre de root) y no escribe «Hecho» hasta que Grafana sigue
en marcha 15 s después (§8.4.10). Primero la copia y después el borrado: al revés, lo que no
estaba copiado se pierde.

Prueba de aceptación (PRU-19): hacer una copia, borrar el volumen de InfluxDB, levantar de nuevo, restaurar y
comprobar que Grafana vuelve a enseñar los datos. **Hecha el 9-dic en el portátil de la exposición (§8.4.10):
copia completa, borrado del volumen de InfluxDB y restauración de las cuatro partes; los datos restaurados se ven en
Grafana (figura 8.10).** Grafana no arrancó hasta devolverle su base de datos a mano, y eso es lo que corrige el guion
desde ese día. La primera copia, del 8-dic,
con Docker Desktop cerrado, no copió nada y el guion de entonces terminó con «Hecho.»; las comprobaciones de arriba
se añadieron por eso (§8.4.8).

Periodicidad propuesta: una copia diaria en operación real y una antes de cada cambio de modelo o de flujo
(capítulo 8, plan de sostenimiento).

## 7.6 Pruebas automáticas

```
pip install -r pruebas/requirements.txt
sh scripts/probar.sh            # o: powershell -ExecutionPolicy Bypass -File scripts\probar.ps1
sh scripts/probar.sh --todo     # además la maqueta 3D, las consultas de Grafana y la grabación (npm install)
```

*Tabla 7.5. Bloques de pruebas automáticas (8-dic-2026, versión 7.2: todas pasan; 100 comprobaciones).*

| Bloque | Qué comprueba | Comprobaciones |
|---|---|---|
| `python -m pytest pruebas` | ET0 frente al FAO-56, regla de residuo, KPI, escenarios, registro encadenado, mensajes repetidos, lo que sale al modelo de lenguaje, la tabla de decisión y el umbral estricto; la finca simulada: formato, controlador, enclavamientos y el gemelo de cada finca; los avisos por correo (desde la 7.2) la espera al modelo de lenguaje y las fichas de requisito de la guía | 56 |
| `node --test pruebas/flujo.test.js` | Las funciones reales del flujo de Node-RED: lago, validación, clasificación, reglas, vigilante, alarma de residuo, fallos provocados, el origen de los datos (botón de la simulación, aviso retenido, fichero) y el cambio de demo sin «⏹ Parar» | 33 |
| `sh pruebas/arranque_nodered.sh` | Carga del flujo en un volumen nuevo, actualización del de una versión anterior sin tocar (6, 6.1 o 7) y respeto de un flujo propio | 10 |
| `trazabilidad.py --comprobar` | Ningún requisito sin capacidad, componente o prueba, y al revés | 1 |
| `--todo`: `grafana/pruebas`, `visor/pruebas`, `grabar.js`, `evaluar_simulacion.py` | 21 consultas Flux, la tabla de decisión emulada, 41 comprobaciones de la maqueta (con el directo, la reconexión, el modo de simulación y el cambio de finca en directo), 11 del glTF, la grabación de agosto idéntica y la finca simulada por el código del kit (un aviso `regar` por riego y ninguno más) | 6 bloques |

Las pruebas del flujo cargan `node-red/flujo_finca_arnesano.json` y ejecutan su código, no una copia. La
integración continua (`.github/workflows/pruebas.yml`) las lanza en cada push.

## 7.7 Despliegue en otra máquina

El gemelo se ha desarrollado en Linux y se ha desplegado en el PC Windows del autor el 23-nov-2026, con
Docker Desktop. Los cinco contenedores quedaron en marcha y el gemelo conectó al broker («Sectores con gemelo:
[1, 2, 4, 5]»). En esa prueba aparecieron tres problemas que cambiaron el despliegue:

1. Node-RED arrancaba vacío. La imagen oficial trae un flujo de aviso que impedía la carga. Solución:
   `node-red/arrancar.sh` sustituye ese flujo y respeta uno propio (PRU-14).
2. `latest` de Node-RED ya era la versión 5, sin probar. Solución: versión fija 4.1.
3. Los puertos estaban ocupados por el laboratorio de Helsinki. Solución: nombre de proyecto fijo y aviso en
   el README.

> **Evidencia.** Del despliegue del 23-nov no se guardó ninguna captura. El del 3-dic sí la tiene: la versión 6
> se levantó con Docker en ese mismo PC y `verificar.py` pasó 53 de 53. Su salida está en
> `docs/evidencias/verificacion_2026-12-03_2211_pc_autor.txt` (§7.9 y §8.4.1). Faltan una captura de
> `docker compose ps` y repetir la comprobación con la versión 7.

**8-dic, versión 7.2, en el portátil de la exposición.** Se levantó con Docker y la demo de agosto mandó un correo
real a su Gmail (§8.4.5, figura 8.3). Después, `verificar.py --con-fallo` encontró dos cosas que en el ordenador de
desarrollo no podían salir (§8.4.6):

1. El volumen de Node-RED guardaba el flujo de un kit de noviembre, anterior a la 6 y cargado a mano. Node-RED no
   pisa un flujo que no reconoce (podría ser de quien lo ha cambiado), así que seguía con ese: 59 de 64, sin lago
   de datos, sin el origen de los datos y sin el botón de la simulación. Solución, la del README para quien viene
   de una versión anterior a la 6: borrar solo el volumen de Node-RED y volver a levantar.
2. El correo salía «sin configurar»: Docker se lanzó desde la carpeta del zip nuevo y el `.env` se había quedado
   en la anterior. Solución: copiarlo. Ahora lo dice la tabla de problemas de `INSTALAR.md`.

Con eso, 63 de 64 (una fila de la tabla «Qué hacer» que se contradijo y no se repitió) y, en la pasada siguiente,
64 de 64.

## 7.8 Demostración de extremo a extremo con fallos provocados

Guion de la demo en vivo (PRU-18). Recorre toda la cadena: activo → conector → plataforma → modelo → servicio →
usuario. La pestaña 1 de Node-RED tiene cinco botones ⚡ que cambian lo que manda la sonda o la pasarela, sin
tocar el CSV, para ver la respuesta del sistema.

*Tabla 7.6. Guion de la demo y resultado esperado (a 200 ms por fila: 10 min de datos cada 0,2 s). Los tiempos
medidos al ejecutarlo el 3-dic-2026 están en la tabla 8.4.*

| Paso | Acción | Qué se ve y dónde |
|---|---|---|
| 1 | ▶ Demo: agosto (Node-RED, pestaña 1) | La maqueta en directo y los paneles se mueven; los estados cambian en la vista para quien decide |
| 2 | Preguntar al asistente «¿cuándo tengo que regar el calabacín?» | Respuesta con las horas hasta el umbral, la evidencia y la confianza |
| 3 | ⚡ Sonda S4 desconectada | En ~3 s, `sin_datos` de S4; la vista para quien decide pasa S4 a «Revisar la sonda: no decidir con este dato»; S4 en gris en la maqueta. Si en ese momento hay un corte real de varios sectores, el aviso llega 30 min de finca después de que vuelva la red |
| 4 | ⚡ Se cae la red, o esperar al corte real del segundo 18 (tabla 7.7) | Un único `red_caida`; datos caducados; luz roja en la antena de la maqueta |
| 5 | ✔ Quitar los fallos | `datos_recuperados` y `red_recuperada` con la fila siguiente |
| 6 | ⚡ Pulso sin registrar en S5 | Aviso del gemelo de subida en 1 h en S5: «agua que nadie ha apuntado» |
| 7 | `docker compose stop gemelo` | El panel R4 y la maqueta pasan a «gemelo caído» por el testamento MQTT; Node-RED sigue validando y avisando; el asistente dice que el servicio no responde |
| 8 | `docker compose start gemelo` | Vuelve «en marcha»; los KPI tardan una hora de datos en volver (memoria nueva) |

Los pasos 3 a 6 tienen su parte automática en `pruebas/flujo.test.js`, que comprueba la misma lógica sin
Docker. Si algo falla en directo, la maqueta reproduce agosto sin conexión como respaldo.

**Para repetir el guion**, ▶ Demo: agosto otra vez: desde la versión 7.1, cada ▶ para la reproducción que esté
en marcha y empieza la suya desde el principio. Hasta la 7, la segunda reproducción se ponía a la cola de la
primera y su aviso de origen salía en el acto, y así se llegaron a rotular datos de una finca con el nombre de la
otra (§8.4.4). La reproducción no vuelve a empezar sola al terminar.

**Los datos traen sus propios cortes de red, y los dos primeros caen al principio de la demo.** Contando desde
que se pulsa ▶:

*Tabla 7.7. Cortes reales de los datos al principio de la demo. Fuente: grabación de referencia y ensayo en vivo
del 4-dic-2026 (§8.4.2).*

| Segundo de la demo | Qué pasa | Fecha real |
|---|---|---|
| 0:15 | Dejan de llegar lecturas de los 5 sectores | 25-jul-2025, 12:50 |
| 0:18 | Salta solo el aviso `red_caida`; la maqueta pone los sectores en «Sin datos» y el dato como caducado | 14:50 |
| 0:25 | Vuelven las lecturas: `red_recuperada` | 20:30 |
| 0:43 a 0:51 | Segundo corte, igual: aviso a los 0:46 | 26-jul-2025, de 11:50 a 17:50 |
| 0:52 a 3:10 | Sin cortes ni avisos de sondas: el mejor tramo para los botones ⚡ | 26 a 31-jul |

Ese primer corte sirve como paso 4 sin pulsar nada: es un fallo real y el sistema responde igual. Si se pulsa
«⚡ Se cae la red» mientras dura un corte real, no cambia nada (el aviso ya ha saltado), y «✔ Quitar los
fallos» no trae lecturas hasta que el corte real termina.

**La otra demo: la finca simulada con riego automático** (versión 7, §6.11). ▶ Demo: riego automático
(simulación), aunque agosto esté en marcha. No son datos de la finca, y la maqueta, los paneles y `verificar.py`
lo dicen. Contando desde que se pulsa ▶:

*Tabla 7.8. La demo de la finca simulada, segundo a segundo. Fuente: grabación de la finca simulada con el
código del kit (PRU-33) y ensayo en vivo del 4-dic-2026 (§8.4.3).*

| Segundo de la demo | Qué pasa | Hora de la finca simulada |
|---|---|---|
| 0:00 | Cuatro sectores en «Estrés», como en la finca real ese día, y el arándano en «Óptimo». La maqueta pone el rótulo «Simulación» | 25-jul, 06:00 |
| 0:00,4 | Saltan los avisos `regar` de S1 a S4 (tercera lectura por debajo del umbral). Todavía no riega nadie | 06:20 |
| 0:01,4 | Se abren las cuatro válvulas: el riego automático se enciende a las 07:00 | 07:10 |
| 0:04 | Los cinco sectores en «Óptimo» | 09:20 |
| 0:31 | Primer riego del arándano, al tocar su umbral de estrés (70 %) | 26-jul, 08:20 |
| Hasta 18:07 | Cada sector se riega cuando vuelve a tocar su umbral: la maceta, más de una vez al día; el tomate en suelo, cada tres días. 128 avisos `regar`, uno por riego, y ninguno más | hasta el 31-ago |

Todo lo importante pasa en los primeros 4 segundos: conviene tener la maqueta ya en «En directo» antes de pulsar
▶. En la maqueta grabada («Simulación con riego») se puede ir paso a paso con las flechas.

Los botones ⚡ siguen cambiando lo que se publica, y los avisos saltan igual, pero no cambian el riego de la
simulación: va calculado de antemano. Para volver al registro real, ▶ Demo: agosto; el servicio del gemelo
cambia de modelos solo, en los dos sentidos, y la maqueta en directo empieza de cero.

## 7.9 Comprobar la cadena desplegada

`python/verificar.py` recorre la cadena en marcha y dice qué funciona y qué no. No hay que instalar nada: se
ejecuta dentro del contenedor del gemelo.

```
docker compose exec gemelo python verificar.py                 # unos 30 s
docker compose exec gemelo python verificar.py --con-fallo     # además provoca una caída de red y mira que se avise
docker compose exec gemelo python verificar.py --simulacion    # para lo que haya, arranca la finca simulada y la comprueba
```

*Tabla 7.9. Qué comprueba `verificar.py` y qué se ha ejecutado de él. Fuente: ejecución del 3-dic-2026 sin
Docker (§8.4) y, el mismo día a las 22:11, con Docker y la versión 6 en el PC del autor (§8.4.1).*

| Bloque | Qué comprueba | Estado |
|---|---|---|
| 1. Broker | Conexión por MQTT | ✔ Comprobado |
| 2. Sensores | Llegan la meteorología, el riego de los 5 sectores y el suelo; el reloj de la finca avanza; cada lectura trae su hora. Si la demo no estaba en marcha, la arranca; si pasa por un corte real de los datos, la para y la vuelve a empezar (desde la 6.1) | ✔ Comprobado |
| 3. Sombra digital | Node-RED responde, tiene las 5 pestañas y las funciones del flujo actual, y publica el estado de cada sector | ✔ Comprobado |
| 4. Gemelo | Servicio en marcha, valor esperado coherente, previsión y KPI | ✔ Comprobado |
| 5. Órdenes | El gemelo contesta a un escenario | ✔ Comprobado |
| 6. Asistente | Responde a una pregunta y se niega a regar | ✔ Comprobado |
| 7. Avisos | Con `--con-fallo`: `red_caida` con QoS 1 y `red_recuperada`. Antes de provocar el fallo espera a que estén llegando lecturas, por si hay un corte real (desde la 6.1) | ✔ Comprobado (2,5 s y 0,4 s) |
| 8. InfluxDB | Acepta el token y hay puntos recientes de cada medida | ✔ Comprobado con Docker (PC del autor) |
| 9. Grafana | Los dos paneles están cargados y sus consultas se ejecutan sin error (19 el 3-dic; 21 desde la versión 7) | ✔ Comprobado con Docker (PC del autor): las 19 el 3-dic y las 21 el 6-dic |
| 4 y 9, desde la versión 6.1 | El servicio en marcha y el panel de decisión cargado en Grafana son los de esta versión del kit | ✔ Comprobado con Docker el 6-dic (PC del autor, versión 7) |
| 9. Grafana, desde la versión 6.1 | Ninguna fila de la tabla «Qué hacer» se contradice: estado, acción y edad del dato. Si algo no cuadra, lo mira otra vez 1,5 s después para separar una lectura a medio llegar de un fallo | ✔ Comprobado con Docker el 6-dic (PC del autor, versión 7, con la finca simulada): 5 sectores coherentes. Con agosto, el 8-dic en el portátil (7.2): una vez una fila del S5 que no se repitió, y coherente en la pasada siguiente (§8.4.6). Desde ese día, si se contradice, dice de qué hora es cada dato |

| 2, 3, 4, 8 y 9, desde la versión 7 | De dónde salen los datos: el reproductor lo dice en `finca/origen`, el gemelo usa los modelos de esa finca, InfluxDB lo tiene apuntado y los dos paneles llevan la franja. Con `--simulacion`: arranca la finca simulada y mira que la regla recomiende regar y que una válvula se abra | ✔ Comprobado con Docker el 6-dic (PC del autor, versión 7, `--simulacion`: 61 de 61; `docs/evidencias/verificar_v7_docker_pc_autor_2026-12-06.txt`) y el 8-dic con agosto (portátil, 7.2) |
| 2 y 3, desde la versión 7.1 | Con `--simulacion`, la simulación se pulsa con agosto en marcha y no sale ninguna fila de agosto con su rótulo; el bloque 3 reconoce el flujo de la 7 como antiguo | **Sin ejecutar con Docker**. Sin Docker pasan (`docs/evidencias/cambio_de_demo_sin_parar_2026-12-06.txt`) |
| 10. Avisos por correo, desde la versión 7.2 | El servicio de avisos está en marcha y es el de esta versión; entra en el servidor de correo con la cuenta del `.env` y sale sin mandar nada; responde su página | ✔ Comprobado sin Docker el 7-dic en cuatro casos: sin cuenta, cuenta buena, contraseña mala y servicio parado (`docs/evidencias/ensayo_correo_7_2_2026-12-07.txt`). Con Docker y Gmail, el 8-dic en el portátil: el servidor acepta la cuenta (`docs/evidencias/verificacion_portatil_2026-12-08_0735.txt`) |

El resultado se guarda en `registro/verificacion_AAAA-MM-DD_HHMM.txt`. Ese fichero es la evidencia del
despliegue (PRU-15 y PRU-26). El del 3-dic, con sus 53 comprobaciones, está copiado en
`docs/evidencias/verificacion_2026-12-03_2211_pc_autor.txt`. Con la versión 6.1 son 56: se añaden que la tabla no se contradiga y que el servicio en marcha y el panel
cargado en Grafana sean los de esta versión (para no dar por buena una carpeta nueva con los contenedores viejos).
Con la versión 7 son 58 sin opciones, 61 con `--con-fallo` o con `--simulacion` y 64 con las dos. Con la 7.1,
`--simulacion` arranca agosto, pulsa la simulación con agosto en marcha y añade una: que no salga ninguna fila de
agosto con el rótulo de la simulación. Son 58, 61, 62 y 65. El bloque 3 reconoce además el flujo de la 7. La 7.2
añade el bloque 10, avisos por correo, con tres: el servicio está en marcha y es el de esta versión; entra en el
servidor de correo con la cuenta y sale **sin mandar ningún correo** (o, sin cuenta, dice que no manda nada); y
responde su página. Son 61, 64, 65 y 68.

**Una comprobación que pasa no basta si mira poco.** Las 53 del 3-dic pasaron con la tabla «Qué hacer»
equivocada, porque solo se miraba que la consulta devolviera filas. Lo cuenta §8.4.1.

## 7.10 Control de versiones y registro de cambios

Desde el 8-dic el kit es un **repositorio git**, publicado en <https://github.com/Iago-UIE/kit_finca_arnesano>. Durante el desarrollo no se usó git: cada versión se entregó
como un zip fechado. El 8-dic se importaron en orden las doce entregas de la tabla 7.10, una por commit y tal como
se entregaron, con la fecha de la versión en el mensaje y una etiqueta por versión (`v1` a `v7.2`). La fecha de
cada commit es la de la importación y no se ha inventado ningún paso intermedio. Por eso el historial enseña qué
cambió de una versión a otra (por ejemplo, `git diff v6 v7 --stat`), pero no los cambios pequeños dentro de cada
una. Frente a la rúbrica (A7 pide un historial significativo desde el inicio) sigue siendo una carencia, y se
declara así.

*Tabla 7.10. Versiones del kit. Fuente: los ficheros entregados en cada fecha.*

| Versión | Fecha | Qué cambió |
|---|---|---|
| 1 | 22-nov-2026 | Kit base: reproductor, sombra digital, reglas, gemelo en Python (FAO-56, SINDy, PINN), KPI, detectores y asistente |
| 2 y 3 | 23-nov-2026 | Primer despliegue en el PC del autor. Node-RED carga solo el flujo; versión fija 4.1; nombre de proyecto fijo |
| 4 | 25-nov-2026 | Maqueta 3D con grabación y directo; vista para quien decide en Grafana |
| 5 | 27-nov-2026 | CONOPS, 33 requisitos con trazabilidad, pruebas automáticas, fallos provocados, guiones de copia |
| 6 | 3-dic-2026 | Ensayo de la cadena real y sus correcciones (vigilante, rearme del residuo, sonda congelada); lago de datos; mensajes repetidos; QoS 1 en las órdenes; reconexión de la maqueta; maqueta en glTF; `verificar.py`; comprobación del riego con la telemetría en bruto; capítulos 3 a 6, 8 y 9 |
| 6.1 | 4-dic-2026 | Tras la primera comprobación con Docker: la tabla «Qué hacer» confirma con los datos los fallos de sonda; umbral de riego estricto en el gemelo; `verificar.py` comprueba que la tabla no se contradiga y reconoce los cortes reales de los datos; pruebas PRU-29 y PRU-30. No cambia el flujo de Node-RED |
| 7 | 4-dic-2026 | Finca simulada con riego automático, siempre rotulada: simulador y controlador con enclavamientos, botón en Node-RED, tercer modo en la maqueta y origen de los datos en MQTT, InfluxDB, Grafana y `verificar.py` (`--simulacion`). Cada finca, su gemelo. El flujo de la 6 o la 6.1 se actualiza solo. Pruebas PRU-31 a PRU-34 |
| 7 | 5-dic-2026 | Solo documentación; el código, el flujo y los modelos no cambian. Repaso contra la rúbrica [17]: cuatro datos atrasados corregidos (figura 3.1: 13 medidas, no 12; índice de `docs/`: 40 requisitos, no 43; una diapositiva de reserva: 22 decisiones, no 17; capítulo 10: siete capas, no cinco) y borrador de la declaración de IA al día |
| 7.1 | 6-dic-2026 | Tras usar la 7 con Docker en el PC del autor (`verificar.py --simulacion`: 61 de 61): cada ▶ para la demo en marcha y las filas de la anterior se descartan, porque un ▶ pulsado con otra demo en marcha rotulaba con el nombre de una finca los datos de la otra (§8.4.4); la maqueta en directo empieza de cero al cambiar de finca; el flujo de la 7 se actualiza solo. Prueba PRU-35 |
| 7.2 | 7-dic-2026 | Avisos por correo: un servicio aparte (`python/avisos_correo.py`, contenedor `finca-avisos`) manda por correo las averías que hay que ir a arreglar, una vez cada una y como mucho 2 por hora; página en `localhost:8090`; cuenta en `.env`; bloque 10 de `verificar.py`; PRU-36 a 38. El flujo de Node-RED no cambia. El 8-dic: el asistente espera al modelo de lenguaje 8 s, y no 15, para contestar antes de que la página deje de esperar (10 s); `verificar.py` dice de qué hora es cada dato cuando la tabla «Qué hacer» se contradice; y los guiones de copia y restauración comprueban antes que Docker está en marcha, paran en la primera orden que falla y ya no dicen «Hecho» sin haber copiado (§8.4.8) |
