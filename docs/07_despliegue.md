# 7. Código, infraestructura y despliegue

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A7 · Repositorio, fichero de orquestación y procedimientos | 1.1 | 3-dic-2026 | Iago Casalderrey Casalderrey |

## 7.1 Qué hay en el repositorio

*Tabla 7.1. Estructura del repositorio.*

| Carpeta | Qué contiene | Componente |
|---|---|---|
| `docker-compose.yml` | Orquestación de los cinco contenedores, con nombre de proyecto fijo (`kit-finca`) | COMP-13 |
| `node-red/` | Flujo de 5 pestañas, imagen propia (Node-RED 4.1 + nodo de InfluxDB) y `arrancar.sh`, que lo carga solo | COMP-01, 03, 04 |
| `python/` | Gemelo: FAO-56, modelos, servicio MQTT, KPI, detectores, asistente; entrenamiento y evaluación; `verificar.py` (§7.9) | COMP-06 a 10 |
| `grafana/` | Fuente de datos y paneles aprovisionados, generador de la vista para quien decide, prueba de las consultas | COMP-11 |
| `visor/` | Maqueta 3D (un solo HTML), su código fuente, la maqueta en glTF, la grabación de agosto y sus pruebas | COMP-12 |
| `datos/` | El CSV de la finca (33 259 filas) | — |
| `pruebas/` | Pruebas automáticas del flujo de Node-RED y del gemelo en Python | — |
| `scripts/` | Pruebas con una orden, copia de seguridad y restauración (sh y PowerShell), regenerar el CSV | COMP-13 |
| `docs/` | Esta documentación y la trazabilidad (`docs/trazabilidad/trazabilidad.yaml`) | — |
| `.github/workflows/` | Integración continua: las pruebas en cada push | — |

*Tabla 7.2. Versiones de cada pieza. Fuente: `docker-compose.yml`, `Dockerfile` y `package.json`; la última
columna, el ensayo del 3-dic-2026 (§8.4).*

| Pieza | Versión del kit | Fijada | Versión con la que se ensayó el 3-dic |
|---|---|---|---|
| Mosquitto | `eclipse-mosquitto:2` | Solo la mayor | 2.0.18 |
| Node-RED | `nodered/node-red:4.1` + `node-red-contrib-influxdb@0.7.0` | Sí | 4.1.18 y 0.7.0 |
| InfluxDB | `influxdb:2.7` | Sí | Sin ejecutar |
| Grafana | `grafana/grafana:latest` | **No** (§8.6) | Sin ejecutar |
| Servicio del gemelo | `python:3.12-slim`, NumPy, paho-mqtt ≥ 2.0, tzdata | La de Python | Python 3.13, paho-mqtt 2.2.0 |
| Maqueta 3D | three 0.170.0, empaquetada en el HTML | Sí | 0.170.0 |
| Modelos | `gemelo.json` del 22-nov-2026; bandas recalculadas el 3-dic-2026 | En el repositorio | Los mismos |

## 7.2 Máquina necesaria

Cualquier PC con **Docker Desktop** (Windows o macOS) o Docker Engine con Compose v2 (Linux), 4 GB de RAM
libres y los puertos 1880, 1883, 3000, 8086 y 9001 libres. Para desarrollar y ejecutar las pruebas hacen falta
además Python 3.11 o superior y Node 18 o superior. La maqueta 3D solo necesita un navegador.

## 7.3 Entornos: desarrollo y producción

*Tabla 7.3. Qué se hace en cada entorno y cómo se pasa de uno a otro.*

| | Desarrollo | Producción (demo) |
|---|---|---|
| Dónde | El PC, sin contenedores: Python, Node y un navegador | Los cinco contenedores de `docker-compose.yml` |
| Para qué | Entrenar y evaluar modelos, cambiar el flujo o la maqueta, pasar las pruebas | Servir el gemelo: datos, modelos, avisos, paneles y asistente |
| Modelos | `python entrenar_gemelo.py` reescribe `modelos/gemelo.json` y `resultados/` | El servicio lee `modelos/gemelo.json` al arrancar (solo lectura) |
| Datos | El CSV y los resultados de evaluación | Volúmenes de InfluxDB, Node-RED y Grafana |
| Comprobación | `sh scripts/probar.sh` (50 comprobaciones) | `docker compose ps`, `python verificar.py` (§7.9) y guion de la demo (§7.8) |

**Paso de un modelo de desarrollo a producción.** Se reentrena en desarrollo. Antes de pasarlo hay que
comprobar dos cosas: la habilidad a 24 h en el periodo de prueba no puede empeorar la del modelo desplegado
(`resultados/metricas.csv`) y `sh scripts/probar.sh` tiene que pasar entero. Después se ejecuta
`docker compose restart gemelo` y el servicio carga el `gemelo.json` nuevo. Si hay que volver atrás, basta con
restaurar el `gemelo.json` anterior del repositorio y reiniciar.

Las credenciales de producción real son otra cosa (requisito REQ-33, no cumplido): el entorno actual es de
laboratorio, con el broker abierto y el token en el repositorio. El plan para separarlas está en el capítulo 4.

## 7.4 Arranque, parada y estado

*Tabla 7.4. Procedimientos de operación.*

| Qué | Orden (en la carpeta del kit) | Qué debe pasar |
|---|---|---|
| Arrancar todo | `docker compose up -d --build` | 5 contenedores en marcha. La primera vez construye dos imágenes (unos minutos) |
| Ver el estado | `docker compose ps` · `docker compose logs gemelo` · `docker compose logs nodered` | «Conectado al broker» y «[finca] Flujo de la finca cargado» |
| Parar (sin perder datos) | `docker compose down` | Se paran y se borran los contenedores; los volúmenes se quedan |
| Reiniciar una pieza | `docker compose restart gemelo` (o `mosquitto`, `nodered`, `grafana`…) | Vuelve en segundos; el gemelo recarga `gemelo.json` y Mosquitto, su configuración |
| Comprobar la cadena | `docker compose exec gemelo python verificar.py` | Lista de comprobaciones con ✔ o ✘ y un fichero en `registro/` (§7.9) |
| Cargar un flujo de Node-RED nuevo | `docker compose rm -sf nodered` · `docker volume rm kit-finca_nodered_data` · `docker compose up -d --build` | Node-RED arranca con el flujo del repositorio (borra solo el volumen de Node-RED) |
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

La restauración pide confirmación, porque sobrescribe los datos actuales (`influx restore --full`). Prueba de
aceptación (PRU-19): hacer una copia, borrar el volumen de InfluxDB, levantar de nuevo, restaurar y comprobar
que Grafana vuelve a enseñar los datos. **Sin ejecutar: los guiones están escritos y no se han probado.**

Periodicidad propuesta: una copia diaria en operación real y una antes de cada cambio de modelo o de flujo
(capítulo 8, plan de sostenimiento).

## 7.6 Pruebas automáticas

```
pip install -r pruebas/requirements.txt
sh scripts/probar.sh            # o: powershell -ExecutionPolicy Bypass -File scripts\probar.ps1
sh scripts/probar.sh --todo     # además la maqueta 3D, las consultas de Grafana y la grabación (npm install)
```

*Tabla 7.5. Bloques de pruebas automáticas (3-dic-2026: todas pasan).*

| Bloque | Qué comprueba | Comprobaciones |
|---|---|---|
| `python -m pytest pruebas` | ET0 frente al FAO-56, regla de residuo, KPI, escenarios, registro encadenado, mensajes repetidos, lo que sale al modelo de lenguaje y trazabilidad | 20 |
| `node --test pruebas/flujo.test.js` | Las funciones reales del flujo de Node-RED: lago, validación, clasificación, reglas, vigilante, alarma de residuo y fallos provocados | 24 |
| `sh pruebas/arranque_nodered.sh` | Carga del flujo en un volumen nuevo y respeto de un flujo propio | 5 |
| `trazabilidad.py --comprobar` | Ningún requisito sin capacidad, componente o prueba, y al revés | 1 |
| `--todo`: `grafana/pruebas`, `visor/pruebas`, `grabar.js` | 19 consultas Flux, 27 comprobaciones de la maqueta (con el directo y la reconexión), 11 del glTF y la grabación idéntica | 4 bloques |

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

> **Sin evidencia archivada.** De aquel despliegue no se guardó ninguna captura, y la versión de la entrega no
> se ha levantado con Docker. `verificar.py` (§7.9) deja esa evidencia escrita: hay que ejecutarlo y guardar su
> salida junto con una captura de `docker compose ps`.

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
| 4 | ⚡ Se cae la red | Un único `red_caida`; datos caducados; luz roja en la antena de la maqueta |
| 5 | ✔ Quitar los fallos | `datos_recuperados` y `red_recuperada` con la fila siguiente |
| 6 | ⚡ Pulso sin registrar en S5 | Aviso del gemelo de subida en 1 h en S5: «agua que nadie ha apuntado» |
| 7 | `docker compose stop gemelo` | El panel R4 y la maqueta pasan a «gemelo caído» por el testamento MQTT; Node-RED sigue validando y avisando; el asistente dice que el servicio no responde |
| 8 | `docker compose start gemelo` | Vuelve «en marcha»; los KPI tardan una hora de datos en volver (memoria nueva) |

Los pasos 3 a 6 tienen su parte automática en `pruebas/flujo.test.js`, que comprueba la misma lógica sin
Docker. Si algo falla en directo, la maqueta reproduce agosto sin conexión como respaldo.

## 7.9 Comprobar la cadena desplegada

`python/verificar.py` recorre la cadena en marcha y dice qué funciona y qué no. No hay que instalar nada: se
ejecuta dentro del contenedor del gemelo.

```
docker compose exec gemelo python verificar.py                 # unos 30 s
docker compose exec gemelo python verificar.py --con-fallo     # además provoca una caída de red y mira que se avise
```

*Tabla 7.7. Qué comprueba `verificar.py` y qué se ha ejecutado de él. Fuente: ejecución del 3-dic-2026 sin
Docker (§8.4).*

| Bloque | Qué comprueba | Estado |
|---|---|---|
| 1. Broker | Conexión por MQTT | ✔ Comprobado |
| 2. Sensores | Llegan la meteorología, el riego de los 5 sectores y el suelo; el reloj de la finca avanza; cada lectura trae su hora | ✔ Comprobado |
| 3. Sombra digital | Node-RED responde, tiene las 5 pestañas y las funciones del flujo actual, y publica el estado de cada sector | ✔ Comprobado |
| 4. Gemelo | Servicio en marcha, valor esperado coherente, previsión y KPI | ✔ Comprobado |
| 5. Órdenes | El gemelo contesta a un escenario | ✔ Comprobado |
| 6. Asistente | Responde a una pregunta y se niega a regar | ✔ Comprobado |
| 7. Avisos | Con `--con-fallo`: `red_caida` con QoS 1 y `red_recuperada` | ✔ Comprobado (2,5 s y 0,4 s) |
| 8. InfluxDB | Acepta el token y hay puntos recientes de cada medida | **Sin ejecutar** |
| 9. Grafana | Los dos paneles están cargados y sus 19 consultas se ejecutan sin error | **Sin ejecutar** |

El resultado se guarda en `registro/verificacion_AAAA-MM-DD_HHMM.txt`. Ese fichero es la evidencia del
despliegue (PRU-15 y PRU-26).

## 7.10 Control de versiones y registro de cambios

El proyecto se ha entregado como una carpeta versionada por fecha, **sin historial de git**. Es una carencia
frente a la rúbrica (criterio A7) y se declara: el repositorio se crea con la versión de la entrega y no se
reconstruye un historial que no existió.

*Tabla 7.8. Versiones del kit. Fuente: los ficheros entregados en cada fecha.*

| Versión | Fecha | Qué cambió |
|---|---|---|
| 1 | 22-nov-2026 | Kit base: reproductor, sombra digital, reglas, gemelo en Python (FAO-56, SINDy, PINN), KPI, detectores y asistente |
| 2 y 3 | 23-nov-2026 | Primer despliegue en el PC del autor. Node-RED carga solo el flujo; versión fija 4.1; nombre de proyecto fijo |
| 4 | 25-nov-2026 | Maqueta 3D con grabación y directo; vista para quien decide en Grafana |
| 5 | 27-nov-2026 | CONOPS, 33 requisitos con trazabilidad, pruebas automáticas, fallos provocados, guiones de copia |
| 6 | 3-dic-2026 | Ensayo de la cadena real y sus correcciones (vigilante, rearme del residuo, sonda congelada); lago de datos; mensajes repetidos; QoS 1 en las órdenes; reconexión de la maqueta; maqueta en glTF; `verificar.py`; comprobación del riego con la telemetría en bruto; capítulos 3 a 6, 8 y 9 |
