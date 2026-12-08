# 7. Código, infraestructura y despliegue

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A7 · Repositorio, fichero de orquestación y procedimientos | 1.0 | 27-nov-2026 | Iago Casalderrey Casalderrey |

## 7.1 Qué hay en el repositorio

*Tabla 7.1. Estructura del repositorio.*

| Carpeta | Qué contiene | Componente |
|---|---|---|
| `docker-compose.yml` | Orquestación de los cinco contenedores, con nombre de proyecto fijo (`kit-finca`) | COMP-13 |
| `node-red/` | Flujo de 5 pestañas, imagen propia (Node-RED 4.1 + nodo de InfluxDB) y `arrancar.sh`, que lo carga solo | COMP-01, 03, 04 |
| `python/` | Gemelo: FAO-56, modelos, servicio MQTT, KPI, detectores, asistente; entrenamiento y evaluación | COMP-06 a 10 |
| `grafana/` | Fuente de datos y paneles aprovisionados, generador de la vista para quien decide, prueba de las consultas | COMP-11 |
| `visor/` | Maqueta 3D (un solo HTML), su código fuente, la grabación de agosto y sus pruebas | COMP-12 |
| `datos/` | El CSV de la finca (33 259 filas) | — |
| `pruebas/` | Pruebas automáticas del flujo de Node-RED y del gemelo en Python | — |
| `scripts/` | Pruebas con una orden, copia de seguridad y restauración (sh y PowerShell), regenerar el CSV | COMP-13 |
| `docs/` | Esta documentación y la trazabilidad (`docs/trazabilidad/trazabilidad.yaml`) | — |
| `.github/workflows/` | Integración continua: las pruebas en cada push | — |

## 7.2 Máquina necesaria

Cualquier PC con **Docker Desktop** (Windows o macOS) o Docker Engine con Compose v2 (Linux), 4 GB de RAM
libres y los puertos 1880, 1883, 3000, 8086 y 9001 libres. Para desarrollar y ejecutar las pruebas hacen falta
además Python 3.11 o superior y Node 18 o superior. La maqueta 3D solo necesita un navegador.

## 7.3 Entornos: desarrollo y producción

*Tabla 7.2. Qué se hace en cada entorno y cómo se pasa de uno a otro.*

| | Desarrollo | Producción (demo) |
|---|---|---|
| Dónde | El PC, sin contenedores: Python, Node y un navegador | Los cinco contenedores de `docker-compose.yml` |
| Para qué | Entrenar y evaluar modelos, cambiar el flujo o la maqueta, pasar las pruebas | Servir el gemelo: datos, modelos, avisos, paneles y asistente |
| Modelos | `python entrenar_gemelo.py` reescribe `modelos/gemelo.json` y `resultados/` | El servicio lee `modelos/gemelo.json` al arrancar (solo lectura) |
| Datos | El CSV y los resultados de evaluación | Volúmenes de InfluxDB, Node-RED y Grafana |
| Comprobación | `sh scripts/probar.sh` (39 comprobaciones) | Panel R4, `docker compose ps` y guion de la demo (§7.8) |

**Paso de un modelo de desarrollo a producción.** Se reentrena en desarrollo. Antes de pasarlo hay que
comprobar dos cosas: la habilidad a 24 h en el periodo de prueba no puede empeorar la del modelo desplegado
(`resultados/metricas.csv`) y `sh scripts/probar.sh` tiene que pasar entero. Después se ejecuta
`docker compose restart gemelo` y el servicio carga el `gemelo.json` nuevo. Si hay que volver atrás, basta con
restaurar el `gemelo.json` anterior del repositorio y reiniciar.

Las credenciales de producción real son otra cosa (requisito REQ-33, no cumplido): el entorno actual es de
laboratorio, con el broker abierto y el token en el repositorio. El plan para separarlas está en el capítulo 4.

## 7.4 Arranque, parada y estado

*Tabla 7.3. Procedimientos de operación.*

| Qué | Orden (en la carpeta del kit) | Qué debe pasar |
|---|---|---|
| Arrancar todo | `docker compose up -d --build` | 5 contenedores en marcha. La primera vez construye dos imágenes (unos minutos) |
| Ver el estado | `docker compose ps` · `docker compose logs gemelo` · `docker compose logs nodered` | «Conectado al broker» y «[finca] Flujo de la finca cargado» |
| Parar (sin perder datos) | `docker compose down` | Se paran y se borran los contenedores; los volúmenes se quedan |
| Reiniciar una pieza | `docker compose restart gemelo` (o `nodered`, `grafana`…) | Vuelve en segundos; el gemelo recarga `gemelo.json` |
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
que Grafana vuelve a enseñar los datos. **Pendiente de ejecutar en el PC del autor.**

Periodicidad propuesta: una copia diaria en operación real y una antes de cada cambio de modelo o de flujo
(capítulo 8, plan de sostenimiento).

## 7.6 Pruebas automáticas

```
pip install -r pruebas/requirements.txt
sh scripts/probar.sh            # o: powershell -ExecutionPolicy Bypass -File scripts\probar.ps1
sh scripts/probar.sh --todo     # además la maqueta 3D, las consultas de Grafana y la grabación (npm install)
```

*Tabla 7.4. Bloques de pruebas automáticas.*

| Bloque | Qué comprueba | Comprobaciones |
|---|---|---|
| `python -m pytest pruebas` | ET0 frente al FAO-56, KPI, escenarios, registro encadenado, trazabilidad | 14 |
| `node --test pruebas/flujo.test.js` | Las funciones reales del flujo de Node-RED: validación, clasificación, reglas, vigilante y fallos provocados | 19 |
| `sh pruebas/arranque_nodered.sh` | Carga del flujo en un volumen nuevo y respeto de un flujo propio | 5 |
| `trazabilidad.py --comprobar` | Ningún requisito sin capacidad, componente o prueba, y al revés | 1 |
| `--todo`: `grafana/pruebas`, `visor/pruebas`, `grabar.js` | 19 consultas Flux, 22 comprobaciones de la maqueta (con el directo) y la grabación idéntica | 3 bloques |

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

> **Pendiente:** archivar la captura de `docker compose ps` del PC del autor en `capturas/` (evidencia de PRU-15).

## 7.8 Demostración de extremo a extremo con fallos provocados

Guion de la demo en vivo (PRU-18). Recorre toda la cadena: activo → conector → plataforma → modelo → servicio →
usuario. La pestaña 1 de Node-RED tiene cinco botones ⚡ que cambian lo que manda la sonda o la pasarela, sin
tocar el CSV, para ver la respuesta del sistema.

*Tabla 7.5. Guion de la demo y resultado esperado (a 200 ms por fila: 10 min de datos cada 0,2 s).*

| Paso | Acción | Qué se ve y dónde |
|---|---|---|
| 1 | ▶ Demo: agosto (Node-RED, pestaña 1) | La maqueta en directo y los paneles se mueven; los estados cambian en la vista para quien decide |
| 2 | Preguntar al asistente «¿cuándo tengo que regar el calabacín?» | Respuesta con las horas hasta el umbral, la evidencia y la confianza |
| 3 | ⚡ Sonda S4 desconectada | En ~3 s, `sin_datos` de S4; la vista para quien decide pasa S4 a «Revisar la sonda: no decidir con este dato»; S4 en gris en la maqueta |
| 4 | ⚡ Se cae la red | Un único `red_caida`; datos caducados; luz roja en la antena de la maqueta |
| 5 | ✔ Quitar los fallos | `datos_recuperados` y `red_recuperada` con la fila siguiente |
| 6 | ⚡ Pulso sin registrar en S5 | Aviso del gemelo de subida en 1 h en S5: «agua que nadie ha apuntado» |
| 7 | `docker compose stop gemelo` | El panel R4 pasa a «caído» por el testamento MQTT; Node-RED sigue validando y avisando |
| 8 | `docker compose start gemelo` | Vuelve «en marcha»; los KPI tardan una hora de datos en volver (memoria nueva) |

Los pasos 3 a 6 tienen su parte automática en `pruebas/flujo.test.js`, que comprueba la misma lógica sin
Docker. Si algo falla en directo, la maqueta reproduce agosto sin conexión como respaldo.
