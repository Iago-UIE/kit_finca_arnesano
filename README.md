# Kit Node-RED · Gemelo digital del riego (finca de Arnesano)

## Para quien evalúa: la rúbrica, punto a punto

Repositorio: <https://github.com/Iago-UIE/kit_finca_arnesano>. Empieza por **[00 · Resumen y mapa de la rúbrica](documentos_rubrica/00_Resumen_y_mapa_de_la_rubrica.pdf)**: una
página con cada criterio, lo que pide, en qué documento está y su estado. Cada documento de la tabla ocupa una sola
página y remite al capítulo completo.

| Criterio de la rúbrica | Documento de una página | Capítulo completo |
|---|---|---|
| A1 · Propósito y CONOPS | [01 · CONOPS](documentos_rubrica/01_A1_CONOPS.pdf) · [02 · Contraste del CONOPS](documentos_rubrica/02_A1_Preguntas_del_contraste.pdf) | [01_conops.md](docs/01_conops.md) |
| A2 · Requisitos y trazabilidad | [03 · Requisitos](documentos_rubrica/03_A2_Requisitos.pdf) | [02_requisitos.md](docs/02_requisitos.md) |
| A3 · Arquitectura y diseño | [04 · Arquitectura](documentos_rubrica/04_A3_Arquitectura.pdf) | [03_diseno.md](docs/03_diseno.md) |
| A4 · Interfaces y calidad del dato | [05 · Interfaces](documentos_rubrica/05_A4_Interfaces.pdf) | [04_interfaces.md](docs/04_interfaces.md) |
| A5 · Maqueta digital | [06 · Maqueta](documentos_rubrica/06_A5_Maqueta.pdf) | [05_maqueta.md](docs/05_maqueta.md) |
| A6 · Modelos: ficha, calibración y validación | [07 · Modelos](documentos_rubrica/07_A6_Modelos.pdf) · [08 · Asistente de IA](documentos_rubrica/08_A6_Asistente_IA.pdf) · [09 · Avisos por correo](documentos_rubrica/09_A6_Avisos_por_correo.pdf) | [06_modelos.md](docs/06_modelos.md) |
| A7 · Código y despliegue reproducible | [10 · Despliegue y repositorio](documentos_rubrica/10_A7_Despliegue_y_repositorio.pdf) · [11 · Cómo ejecutarlo](documentos_rubrica/11_A7_Como_ejecutarlo.pdf) | [07_despliegue.md](docs/07_despliegue.md) |
| A8 · Verificación y sostenimiento | [12 · Verificación](documentos_rubrica/12_A8_Verificacion.pdf) | [08_verificacion.md](docs/08_verificacion.md) |
| A9 · Calidad formal del documento | [13 · Glosario y fuentes](documentos_rubrica/13_A9_Glosario_y_fuentes.pdf) | [09_glosario_bibliografia.md](docs/09_glosario_bibliografia.md) |
| Declaración responsable de uso de IA | [14 · Declaración de uso de IA](documentos_rubrica/14_Declaracion_uso_IA.pdf) | [10_uso_ia.md](docs/10_uso_ia.md) |

Toda la documentación seguida, en un PDF: [documentacion_tecnica_completa.pdf](documentos_rubrica/documentacion_tecnica_completa.pdf).
Para instalarlo y arrancarlo: [INSTALAR.md](INSTALAR.md). El historial tiene una etiqueta por versión (`v1` a `v7.2`):
las doce entregas se importaron el 8-dic-2026, porque durante el desarrollo no se usó git (docs/07, §7.10).

## El kit

Este kit es la **base del proyecto**. Coge el «Excel» de sensores de la finca (un CSV sacado del dataset
de Mendeley) y Node-RED lo reproduce como si los sensores estuvieran midiendo en directo. Los mensajes
pasan por MQTT, se validan y se clasifican, se guardan en InfluxDB y se ven en Grafana. Una capa de
reglas lanza las alertas. El **gemelo digital** es un servicio en Python conectado por MQTT: un balance
hídrico FAO-56, una ecuación descubierta con **SINDy** y una **PINN** que rellena huecos de datos
(pestaña 4 y carpeta `python/`). Encima del gemelo hay **tres KPI** con definición cerrada, **detectores de
residuo** comparados con el protocolo de la S09, un **panel de Grafana** que se carga solo y un
**asistente** que responde en castellano sin actuar nunca sobre la finca (pestaña 5).

Es el mismo esquema que la práctica de Helsinki (broker → Node-RED → InfluxDB → Grafana), pero con
datos agrícolas reales y la lógica del proyecto.

**¿Es la primera vez?** La guía corta para instalarlo, arrancarlo, comprobarlo y pararlo está en
[`INSTALAR.md`](INSTALAR.md) (y en PDF, `INSTALAR.pdf`). Este README es la referencia completa.

**Desde la versión 7 hay además una finca simulada con riego automático** (botón «▶ Demo: riego automático
(simulación)» en Node-RED y «Simulación con riego» en la maqueta): el mismo tiempo de agosto de 2025, un suelo
simulado y un controlador que abre cada válvula cuando su sector entra en estrés y la cierra en la franja óptima.
**No son datos de la finca** y va siempre rotulada como simulación. El registro real sigue al lado, sin tocar,
porque de él salen las cifras y el hallazgo del proyecto. Ver
[La finca simulada con riego automático](#la-finca-simulada-con-riego-automático).

**Desde la versión 7.2, las averías llegan por correo** (servicio `avisos`, opcional): sonda caída o congelada,
un sector sin datos, riego sin efecto o el gemelo caído. Pocos correos: uno por avería y como mucho dos por hora;
en la demo de la exposición salen dos. Sin configurar no manda nada. Ver [Avisos por correo](#avisos-por-correo).

**Documentación técnica** (resumen, CONOPS, requisitos, diseño, interfaces, maqueta, modelos, despliegue,
verificación): carpeta [`docs/`](docs/README.md). **Pruebas automáticas**: `sh scripts/probar.sh` (o
`scripts\probar.ps1` en Windows). **Comprobar la cadena en marcha**: `docker compose exec gemelo python
verificar.py`. **Demo con fallos provocados**: botones ⚡ de la pestaña 1 de Node-RED (guion en
[`docs/07_despliegue.md`](docs/07_despliegue.md#78-demostración-de-extremo-a-extremo-con-fallos-provocados);
resultado medido el 3-dic en [`docs/08_verificacion.md`](docs/08_verificacion.md)).

## Contenido

```
kit-finca/
├── docker-compose.yml               Mosquitto + Node-RED + InfluxDB 2.7 + Grafana + servicio del gemelo + avisos por correo
├── .env.ejemplo                     la cuenta de correo para los avisos: cópialo como .env y rellénalo (el .env no se comparte)
├── mosquitto.conf
├── datos/
│   ├── finca_arnesano_10min.csv     el «Excel»: 33 259 filas (una cada 10 min, 9-feb → 27-sep-2025), 36 columnas
│   └── finca_simulada_riego_auto.csv   la finca simulada (NO son datos de la finca): 5 436 filas, las mismas 36 columnas
├── node-red/
│   ├── flujo_finca_arnesano.json    el flujo completo (5 pestañas); se carga solo al arrancar
│   ├── Dockerfile                   Node-RED 4.1 oficial + node-red-contrib-influxdb + el flujo y el token
│   ├── arrancar.sh                  carga el flujo si el volumen no tiene uno con nodos; actualiza el de la 6 o la 6.1
│   │                                si no lo has tocado (deja copia); si hay uno tuyo, no lo toca
│   ├── huella_flujo.js · flujos_anteriores.json   con qué reconoce arrancar.sh el flujo intacto de una versión anterior
│   └── flows_cred.json              el token de InfluxDB del laboratorio (lab-finca-token-0001)
├── python/                          el gemelo digital
│   ├── fao56.py                     ET0 FAO-56 Penman-Monteith (horaria y al momento)
│   ├── datos.py                     del CSV de 10 min a series horarias limpias por sector
│   ├── modelos.py                   balance FAO-56, SINDy (PySINDy) y PINN (PyTorch)
│   ├── gemelo.py                    el gemelo de un sector, lectura a lectura (residuo de 10 min y de 1 h)
│   ├── historial.py                 memoria horaria del servicio (de ella salen los KPI y el asistente)
│   ├── kpis.py                      los 3 KPI con definición cerrada y la frescura del dato (R1-R4)
│   ├── detectores.py                umbral + confirmación, residuo a 1 h, EWMA, CUSUM e Isolation Forest
│   ├── asistente.py                 el asistente: esquema cerrado, reglas, LLM opcional, motor y registro
│   ├── gemelo_servicio.py           el servicio MQTT (contenedor finca-gemelo); cambia de gemelo según el origen de los datos
│   ├── avisos_correo.py · .html     avisos por correo de las averías (contenedor finca-avisos, página en localhost:8090)
│   ├── finca_simulada.py            la finca simulada: planta, riego automático y enclavamientos → datos/finca_simulada_riego_auto.csv
│   ├── evaluar_simulacion.py        cómo se porta el gemelo en la finca simulada (residuo, avisos, KPI)
│   ├── entrenar_gemelo.py           entrena, evalúa y exporta → modelos/gemelo.json + resultados/
│   ├── evaluar_explotacion.py       detectores en datos no vistos, causas de las alarmas, KPI de la demo
│   ├── evaluar_asistente.py         conjunto dorado, saneado de salidas sucias, respaldo y registro
│   ├── verificar.py                 comprueba la cadena en marcha, punto por punto (docker compose exec gemelo python verificar.py)
│   ├── comprobar_riego_bruto.py     compara el riego del registro con la telemetría en bruto de las válvulas
│   ├── ver_sindy.py                 ejecuta solo SINDy y explica la ecuación
│   ├── probar_pinn.py               entrena solo la PINN y dibuja el relleno de huecos
│   ├── modelos/gemelo.json          los modelos ya entrenados (finca real)
│   ├── modelos/gemelo_simulada.json el gemelo de la finca simulada (misma ecuación, coeficientes del simulador)
│   ├── resultados/                  métricas, informes .md, figuras y series horarias limpias (CSV)
│   └── Dockerfile, requirements*.txt
├── grafana/                         fuente de datos y paneles, ya configurados (aprovisionamiento)
│   ├── dashboards/gemelo_finca.json      panel técnico «Gemelo del riego»
│   ├── dashboards/vista_decision.json    «Vista para quien decide»: qué hacer en cada sector
│   └── generar_vista_decision.py         regenera la vista para quien decide
├── visor/                           maqueta 3D del gemelo (three.js), sin instalar nada
│   ├── gemelo_3d.html               doble clic: reproduce agosto y la simulación con riego; con Docker en marcha, también en directo
│   ├── maqueta/finca_arnesano.glb   la maqueta en glTF 2.0, con el identificador y los tags de cada equipo
│   ├── app/                         su código fuente (npm install && npm run build)
│   ├── pruebas/                     pruebas de la maqueta, del directo y de la exportación glTF
│   └── herramientas/                graban agosto con el código del kit y lo compactan para el visor
├── registro/                        aquí escribe el asistente su registro de solo añadir (asistente.jsonl)
├── scripts/
│   ├── construir_csv.py             regenera el CSV a partir del dataset original
│   ├── probar.sh · probar.ps1       todas las pruebas automáticas con una orden
│   └── copia_seguridad.* · restaurar.*   copia y restauración de InfluxDB, Node-RED y Grafana
├── pruebas/                         pruebas del flujo de Node-RED (node --test) y del gemelo (pytest)
│   └── guiones_copia/               prueba los guiones de copia y restauración contra un docker de pega
├── docs/                            documentación técnica de la rúbrica y trazabilidad
└── capturas/                        cómo se ve cada pestaña (con el flujo de la versión 7.1), la página del asistente y la
                                     maqueta en sus dos grabaciones; vivo/: los ensayos del 3 y del 4-dic
```

## El sistema y sus subsistemas

```
 Dataset Arnesano        1 · REPRODUCTOR            MQTT              2 · SOMBRA DIGITAL          InfluxDB        Grafana
 (CSV, 10 min)   ──►   lee el CSV y publica  ──►  Mosquitto  ──►   valida · clasifica   ──►   bucket finca ──► paneles
                       como si fueran sensores    finca/...         (cuarentena aparte)                        + regla de alerta
                                                                            │
                                                                            ▼
                                                                    3 · ALERTAS ──► finca/alerta/#  (QoS 1)
                                                                    reglas con persistencia
                                                                    + vigilante de sondas
                                                                            │
                                                                    4 · GEMELO + IA
          finca/# ──► SERVICIO PYTHON (finca-gemelo) ──► finca/gemelo/sectorN ──► pestaña 4: InfluxDB,
                      FAO-56 + SINDy · residuo · RLS ──► finca/gemelo/kpi/sectorN  alarmas de residuo, KPI,
                      previsión · horas hasta riego ◄── finca/cmd/gemelo          escenarios
                      historial horario · 3 KPI
                      asistente (reglas / LLM)      ◄── finca/cmd/asistente ◄── pestaña 5: página /asistente
                                                    ──► finca/asistente/respuesta
                      (entrenado aparte con entrenar_gemelo.py: FAO-56, SINDy y PINN)
```

| Subsistema | Qué hace | Dónde está |
|---|---|---|
| Adquisición (simulada) | Reproduce las lecturas reales de 5 sondas de suelo, 5 válvulas, la meteorología y el invernadero | Node-RED, pestaña 1 |
| Comunicación | Transporta cada lectura por su topic; las alertas van con QoS 1 | Mosquitto |
| Validación (sombra digital) | Descarta lo imposible (humedad fuera de 0–100 %, códigos de error) y clasifica la humedad según el cultivo | Node-RED, pestaña 2 |
| Almacenamiento | Series temporales: suelo, riego, meteo, invernadero, calidad y alertas | InfluxDB, bucket `finca` |
| Decisión y alertas | Cuándo regar, peligro para el cultivo, riegos que no hacen efecto, sondas y red caídas | Node-RED, pestaña 3 |
| Visualización | Panel «Gemelo del riego» ya aprovisionado (KPI, frescura, residuo, alertas, asistente) y regla de alerta | Grafana |
| Modelo (gemelo) | Predice cada lectura con el balance FAO-56 y con SINDy, calcula el residuo a 10 min y a 1 h, se recalibra en línea y responde a escenarios | Python: servicio `finca-gemelo` |
| IA (entrenamiento) | SINDy descubre la ecuación, la PINN identifica sus coeficientes con huecos de datos, el ML se compara con la física | Python: `entrenar_gemelo.py` |
| Decisión con el modelo | Alarmas de residuo (10 min y 1 h), 3 KPI con umbral y decisión, escenarios «¿y si…?» | Node-RED, pestaña 4 |
| Asistente | Traduce preguntas en castellano a filtros con esquema cerrado; el gemelo calcula; no actúa; registro encadenado | Python `asistente.py` + Node-RED, pestaña 5 |
| Avisos por correo | Manda por correo las averías que alguien tiene que ir a arreglar, una vez cada una y como mucho dos por hora; va aparte del gemelo | Python: servicio `finca-avisos` (`avisos_correo.py`) |

## Puesta en marcha

1. **Para el laboratorio de Helsinki** si lo tienes levantado (usa los mismos puertos): en su carpeta, `docker compose down`.
2. En esta carpeta: `docker compose up -d --build`. La primera vez construye las imágenes del gemelo, del
   servicio de avisos y del Node-RED de la finca (unos minutos). Comprueba que los seis contenedores están en marcha con
   `docker compose ps`, que el gemelo ha arrancado con `docker compose logs gemelo` («Conectado al broker») y que
   Node-RED ha cargado el flujo con `docker compose logs nodered` («[finca] Flujo de la finca cargado»; si
   vienes de la versión 6, 6.1 o 7, «[finca] El flujo del volumen era el del kit […]: actualizado al de esta
   versión»).
3. Abre Node-RED en <http://localhost:1880>. **Ya viene montado**: las 5 pestañas, el nodo de InfluxDB
   instalado y el token puesto. No hay que instalar, importar ni pulsar *Deploy*.
4. En la pestaña *1 · Reproductor (el Excel)*, pulsa el cuadradito de **▶ Demo: agosto** (el registro real de la
   finca). Para ver las plantas regarse solas, el botón es **▶ Demo: riego automático (simulación)**: es una finca
   simulada, no la real (ver *La finca simulada con riego automático*).
5. Mira cómo llega todo (en la pestaña 4, *Modelos cargados* tiene que decir «en marcha · 4 sectores»):
   - la barra lateral *debug* enseña las alertas a medida que saltan;
   - **Grafana** en <http://localhost:3000> (usuario `lab`, contraseña `lab-finca-2026`) → *Dashboards* →
     carpeta *Finca Arnesano* → **Gemelo del riego · finca de Arnesano** (técnico) y
     **Finca de Arnesano · vista para quien decide** (ya vienen hechos, ver más abajo);
   - la **maqueta 3D**: abre `visor/gemelo_3d.html` con doble clic y pulsa **En directo** (ver *Visor 3D*);
   - el **asistente** en <http://localhost:1880/asistente>: «¿cuándo tengo que regar el arándano?»;
   - los **avisos por correo** en <http://localhost:8090>: los correos de averías que ha mandado (para que salgan de
     verdad hace falta tu cuenta: ver *Avisos por correo*);
   - MQTT Explorer conectado a `localhost:1883`, suscrito a `finca/#`;
   - InfluxDB en <http://localhost:8086> (usuario `lab`, contraseña `lab-finca-2026`) → *Data Explorer* → bucket `finca`.
6. **Comprueba la cadena entera con una orden** (unos 30 s; no hay que instalar nada):

   ```
   docker compose exec gemelo python verificar.py --con-fallo
   ```

   Repasa el broker, los sensores, la sombra digital, el gemelo, las órdenes, el asistente, los avisos (provoca
   una caída de red y mira que se avise), InfluxDB, las 21 consultas de Grafana, que la tabla «Qué hacer» no se
   contradiga, de dónde salen los datos (registro real o simulación) y el servicio de avisos por correo (entra en
   el servidor de correo sin mandar ninguno): 64 comprobaciones. Dice qué funciona y qué
   no, y deja el resultado en `registro/verificacion_FECHA.txt`. Guarda ese fichero: es la evidencia del
   despliegue. **No es la simulación**: termina sola (ver *Si no ves nada moverse*). Con `--simulacion` para lo
   que haya, arranca agosto y, con agosto en marcha, la finca simulada, y comprueba que no se cuela ninguna fila
   de agosto con el rótulo de la simulación y que el riego automático funciona: 65 comprobaciones.

### Si no ves nada moverse

- **`verificar.py` no es la simulación.** Es una comprobación: tarda medio minuto, escribe su lista de ✔ y
  termina. Que «se pare» es lo normal. Si todo son ✔, el sistema funciona.
- **La simulación es la reproducción de agosto y dura 18 minutos.** Empieza al pulsar **▶ Demo: agosto** (paso 4;
  `verificar.py` también la arranca si no llegaban datos) y, cuando llega al 1 de septiembre, se acaba. No vuelve
  a empezar sola.
- **Se ve en el navegador, no en la consola**, y mientras dura: la vista para quien decide de Grafana enseña la
  última hora y el panel técnico, los últimos 30 minutos. Si miras más tarde, saldrán vacíos («No data»): pulsa
  otra vez **▶ Demo: agosto** (cada ▶ para la reproducción que esté en marcha y empieza la suya).
- Orden para verla: 1) <http://localhost:1880>, pestaña 1, cuadradito de **▶ Demo: agosto**; 2)
  <http://localhost:3000> → *Dashboards* → *Finca Arnesano* → **Finca de Arnesano · vista para quien decide**;
  3) `visor/gemelo_3d.html` con doble clic → **En directo**.
- **A los 15 s de empezar, la humedad deja de moverse y salta «Red caída».** No se ha roto nada: es un corte real
  de los datos (el 25-jul-2025 la finca estuvo sin lecturas de 12:50 a 20:20). A los 25 s vuelve solo. Hay otro
  a los 46 s. Los tiempos están en *Lo que sale en la demo de agosto*.
- **En «▶ Demo: agosto» el tomate no se riega en todo el mes y el arándano pasa en «Estrés» más de la mitad del
  tiempo.** No es un fallo: es lo que pasó en la finca, y es justo lo que el gemelo detecta. Si lo que quieres
  enseñar es el riego poniéndose en marcha solo, usa **▶ Demo: riego automático (simulación)**.
- **Sin Docker** también hay simulación: `visor/gemelo_3d.html` trae grabados agosto entero y la finca simulada
  con riego (botón ▶ o barra espaciadora).

### Si Node-RED sale vacío

El flujo se carga solo cuando el volumen de Node-RED no tiene un flujo con nodos: si no hay ninguno, si está
vacío o si solo está la nota de ejemplo «WARNING: please check you have started this container…» que trae la
imagen oficial. Si hay un flujo tuyo, no lo pisa. Primero comprueba que estás en la carpeta nueva: `dir node-red`
tiene que listar `Dockerfile` y `arrancar.sh`, y `docker compose logs nodered` tiene que decir «[finca] …».
Si aun así lo ves vacío, tienes dos salidas:

- **A mano**: menú ☰ → *Import* → `node-red/flujo_finca_arnesano.json` → *Import* → **Deploy**. El nodo de
  InfluxDB ya está instalado; si te pide el token: doble clic en un nodo *bucket finca* → lápiz junto a
  *Server: InfluxDB finca* → `lab-finca-token-0001` → *Update* → *Done* → **Deploy**.
- **Empezar Node-RED de cero** (borra solo lo de Node-RED; InfluxDB y Grafana no se tocan):
  `docker compose rm -sf nodered`, `docker volume rm kit-finca_nodered_data` y `docker compose up -d`.

### Si ya tenías una versión anterior del kit

Descomprime este zip en una carpeta nueva (o **encima** de la anterior): Docker reutiliza los volúmenes y
conservas los datos de InfluxDB y Grafana. **No uses `docker compose down -v`**: borraría los datos.

**Si vienes de la versión 6, la 6.1, la 7 o la 7.1** (del 3 al 6-dic), en la carpeta del kit nuevo:

```
docker compose up -d --build
docker compose restart gemelo grafana
docker compose exec gemelo python verificar.py --con-fallo
```

- La primera orden reconstruye Node-RED, que **actualiza el flujo solo**: al arrancar reconoce que el flujo del
  volumen es el de la 6, la 6.1 o la 7 sin cambios, lo sustituye por el de esta versión y deja el anterior en
  `flows_anterior.json`, dentro del volumen. El token de InfluxDB se conserva. Lo dice en
  `docker compose logs nodered`: «[finca] El flujo del volumen era el del kit 7 (4-dic-2026), sin cambios:
  actualizado al de esta versión (copia en flows_anterior.json)».
- La segunda hace que el gemelo y Grafana carguen el código, los modelos y los paneles nuevos. El servicio de
  avisos por correo es nuevo en la 7.2: lo crea la primera orden.
- La tercera comprueba el resultado: 64 comprobaciones. El bloque 3 dice si el flujo cargado es el actual; el
  bloque 4, si el servicio del gemelo es el de esta versión, y el 10, el de los avisos por correo. Después,
  `… verificar.py --simulacion` (65) comprueba la simulación y el cambio de una demo a otra sin «⏹ Parar».
- La 7.2 no cambia el flujo de Node-RED: si vienes de la 7.1, el registro dice «Ya hay un flujo con nodos […] se
  deja como está», y está bien, porque es el mismo.

**Si habías cambiado algo en el flujo** (y pulsaste *Deploy*), no se pisa: el registro dice «[finca] Ya hay un
flujo con nodos […] se deja como está» y `verificar.py` avisa de que el flujo es antiguo. Entonces empieza
Node-RED de cero con las órdenes de abajo (guarda antes tu flujo: menú ☰ → *Export*).

**Si vienes de una versión anterior a la 6**:

```
docker compose rm -sf nodered
docker volume rm kit-finca_nodered_data
docker compose up -d --build
docker compose restart mosquitto gemelo grafana
```

Las tres primeras órdenes hacen que Node-RED cargue el flujo nuevo (borran solo el volumen de Node-RED). La
cuarta hace que Mosquitto lea su configuración nueva y que el servicio y Grafana carguen lo nuevo.

### Velocidad y hora

| Botón | Ventana | Filas | Velocidad | Dura | Hora que se guarda |
|---|---|---|---|---|---|
| ▶ Demo: agosto | 25-jul → 1-sep-2025 | 5 472 | 200 ms/fila (un día en ~29 s) | ~18 min | la de ahora (demo en vivo) |
| ▶ Demo: riego automático (simulación) | 25-jul 06:00 → 1-sep-2025, **finca simulada** | 5 436 | 200 ms/fila | ~18 min | la de ahora |
| ▶ Temporada completa | 9-feb → 27-sep-2025 | 33 259 | 100 ms/fila | ~55 min | la original del dataset |

- **▶ Demo: agosto** y **▶ Temporada completa** leen el registro real (`datos/finca_arnesano_10min.csv`); **▶ Demo:
  riego automático (simulación)**, la finca simulada (`datos/finca_simulada_riego_auto.csv`). El fichero lo decide el campo `origen` del botón y nada más, y cada
  reproducción lo anuncia en `finca/origen` al arrancar.
- Para cambiar la velocidad o las fechas: doble clic en el botón y edita `ms_por_fila`, `desde` y `hasta`.
- **Cada ▶ para la reproducción que esté en marcha** y empieza la suya desde el principio, aunque sea la misma: para
  pasar de una demo a la otra no hace falta **⏹ Parar**. Las filas de la anterior que quedaban en la cola del nodo
  *Ritmo* se descartan, y así el rótulo de `finca/origen` y las filas que salen son siempre de la misma
  reproducción. **⏹ Parar** vacía esa cola y la reproducción se detiene.
- Hasta la versión 7, un ▶ pulsado con otra demo en marcha se ponía a la cola de la anterior, pero su aviso de
  origen salía en el acto. El 6-dic, en el PC del autor, la maqueta rotuló «Simulación» lecturas del registro
  real: se pulsó la simulación con agosto en marcha. Lo corrige la versión 7.1 (`docs/08_verificacion.md`,
  §8.4.4).
- Con `"hora_original": false` cada punto se guarda con la hora actual: en Grafana usa *Last 30 minutes* y
  refresco de 5 s. Con `true` se guarda la fecha real de 2025: en Grafana elige el rango 9-feb-2025 → 28-sep-2025.
  En ese modo la regla de alerta de Grafana (que mira los últimos 5 minutos) no salta: es para analizar la temporada.

## La finca simulada con riego automático

> **No son datos de la finca.** Es un escenario calculado para enseñar lo que la finca real no tiene: un riego
> que se pone en marcha solo cuando la planta entra en estrés. Todo lo que sale de él va rotulado como
> **simulación**: en la maqueta, en MQTT, en InfluxDB, en Grafana y en `verificar.py`. Las cifras y el hallazgo
> del proyecto salen del registro real, que sigue igual.

**Por qué existe.** En el registro real de agosto el tomate en suelo (S1 y S2) no se riega ni una vez (el último
riego es del 15-jul), el arándano (S5) pasa el 63,5 % del tiempo por debajo de su umbral de estrés y la sonda del
S3 está caída. Eso es lo que el gemelo detecta y es el hallazgo del proyecto, pero no deja ver el lazo completo:
estrés → decisión → riego → recuperación. La finca simulada responde a «¿y si se hubiera regado al entrar en
estrés?».

**Qué es real y qué no.**

| Qué | De dónde sale |
|---|---|
| El tiempo (temperatura, humedad del aire, viento, radiación, lluvia) y el invernadero | Del dataset: es el de la finca, del 25-jul al 1-sep-2025 |
| Los umbrales de cada cultivo y el caudal de cada válvula | Del README del dataset |
| El coeficiente de cultivo Kc | FAO-56, tabla 12: tomate 1,15 · calabacín 0,95 · bayas en arbusto 1,05 |
| El agua útil de la zona de raíces y la superficie que riega cada válvula | **Supuestos** (tabla de parámetros, más abajo) |
| La humedad del suelo y el riego de los cinco sectores | **Simulados**, con la ecuación del balance hídrico del kit |

**Cómo riega.** El controlador (`python/finca_simulada.py`, clase `Controlador`) usa la misma condición con la
que Node-RED recomienda «regar»: cuando la sonda lleva 3 lecturas seguidas (30 min) por debajo del umbral, abre la
válvula en la lectura siguiente. Riega al entrar en **estrés** (el MADP de cada cultivo), cierra a tres cuartos de
la franja óptima y dosifica el último tramo para no pasarse. Tiene tres enclavamientos: sin lectura válida no
riega, si lleva 30 min sin lectura cierra, y no pasa de 8 h de válvula abierta al día. Se enciende a las 07:00 del
25-jul; hasta entonces la finca simulada está como la real, en estrés y sin regar.

**Qué sale** (`python/resultados/simulacion_riego.md`; 37,8 días, 5 436 lecturas por sector):

| Sector | En «Óptimo», registro real | En «Óptimo», simulada | Hasta «Óptimo» desde el encendido | Riegos | Agua simulada | Agua real (telemetría en bruto) |
|---|---|---|---|---|---|---|
| S1 · tomate (suelo) | 0,0 % | 98,7 % | 2,0 h | 13 | 58,7 L/día | 0 |
| S2 · tomate (suelo) | 0,0 % | 98,5 % | 2,3 h | 12 | 56,1 L/día | 0 |
| S3 · tomate (maceta) | sonda caída | 97,0 % | 0,3 h | 51 | 45,6 L/día | 0 |
| S4 · calabacín | 54,8 % | 97,5 % | 0,7 h | 26 | 60,8 L/día | 62,8 L/día |
| S5 · arándano | 23,5 % | 96,9 % | parte en «Óptimo» | 26 | 32,1 L/día | 34,9 L/día |

Después del primer día, cada sector pasa entre el 1,0 % y el 2,9 % del tiempo en «Estrés» y ningún episodio dura
más de 30 minutos: es lo que tarda la regla en confirmar (3 lecturas) antes de abrir.

![Humedad del suelo de cada sector, del 25-jul al 1-sep-2025: registro real (gris) y finca simulada con riego automático (verde); la banda es la franja óptima de cada cultivo](python/resultados/finca_real_y_simulada.png)

**Parámetros de cada sector simulado.**

| Sector | Kc (FAO-56) | Agua útil (supuesto) | Superficie (supuesto) | Caudal (dataset) | Riega por debajo de | Para en | Sube regando | Baja sin regar |
|---|---|---|---|---|---|---|---|---|
| S1 | 1,15 | 40 mm | 9,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,6 pp/día |
| S2 | 1,15 | 45 mm | 8,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,0 pp/día |
| S3 | 1,15 | 12 mm | 8,0 m² | 1,1 L/min | 60 % | 75,0 % | 30,9 pp/h | 23,3 pp/día |
| S4 | 0,95 | 40 mm | 12,0 m² | 1,1 L/min | 80 % | 87,5 % | 6,2 pp/h | 5,8 pp/día |
| S5 | 1,05 | 20 mm | 6,5 m² | 0,4 L/min | 70 % | 85,0 % | 9,1 pp/h | 14,0 pp/día |

El agua útil del suelo sale de 0,15 m³/m³ (suelo franco, FAO-56 tabla 19: 0,13–0,18) × 0,5 m de raíces con goteo
× la mitad del suelo mojado ≈ 40 mm; la maceta y el sustrato del arándano tienen mucho menos volumen (12 y 20 mm).
La superficie se ha elegido para que el calabacín y el arándano simulados gasten un agua del orden de la que
gastaron de verdad en agosto. Además: eficiencia del goteo 0,90, lluvia efectiva 0,8 (solo le llega al arándano,
como en los datos reales) y un ruido de sonda de 0,15 pp. En el dataset el arándano tiene el riego en 50 %, por
debajo de su umbral de estrés (70 %); en la simulación se riega al entrar en estrés, y la regla «regar» de
Node-RED usa ese mismo 70 % mientras dura (lo lleva el botón).

**Cómo verla.**

- **Sin Docker**: `visor/gemelo_3d.html` → botón **Simulación con riego** → ▶. Arriba queda fijo el rótulo ámbar
  «Simulación · riego automático ficticio. No son datos de la finca.». A las 07:10 se abren las válvulas y hacia
  las 09:20 los cinco sectores están en «Óptimo».
- **En directo**: Node-RED, pestaña 1 → cuadradito de **▶ Demo: riego automático (simulación)**; si había otra
  reproducción en marcha, se para sola. En la maqueta, **En directo**: sale el mismo rótulo y empieza de cero, sin
  nada de la reproducción anterior. Dura 18 minutos. Para volver al registro real: **▶ Demo: agosto**.
- **Con una orden**: `docker compose exec gemelo python verificar.py --simulacion` para lo que haya, arranca la
  simulación y comprueba, entre otras cosas, que el reproductor dice «simulación», que la regla recomienda regar,
  que una válvula se abre y que el gemelo ha cambiado a los modelos de la finca simulada. La deja en marcha.

Lo importante pasa en los primeros 4 segundos (a 200 ms por fila): a los 0,4 s saltan los avisos «regar» de S1 a
S4, a los 1,4 s se abren sus válvulas y a los 4 s los cinco sectores están en «Óptimo». Ten la maqueta ya en
**En directo** antes de pulsar ▶, o usa la grabada y avanza con las flechas.

![La maqueta en el modo «Simulación con riego», 25 de julio a las 07:30: rótulo ámbar, cuatro sectores regando y el arándano en «Óptimo»](capturas/8_visor_simulacion.png)

La misma maqueta en directo, con la simulación reproducida por Node-RED, está en
`capturas/vivo/simulacion_en_directo.png`.

**Cómo se sabe siempre qué se está viendo.**

- El reproductor publica `finca/origen` (retenido, QoS 1) al arrancar cada reproducción. El fichero que se
  reproduce lo decide ese origen y nada más: no se puede reproducir la finca simulada diciendo que es el registro.
- Node-RED lo guarda en la medida `origen` de InfluxDB, y los dos paneles de Grafana lo enseñan en una franja
  arriba del todo: «Registro real de la finca» o «SIMULACIÓN · riego automático ficticio · no son datos de la
  finca».
- El servicio del gemelo cambia de modelos al cambiar el origen (cada finca tiene su gemelo: `modelos/gemelo.json`
  y `modelos/gemelo_simulada.json`) y vacía su memoria, para no mezclar lecturas de una y otra. Lo dice en
  `finca/gemelo/estado` (`origen`, `finca`).
- La maqueta pone el rótulo ámbar en cuanto recibe cualquiera de las dos cosas.

**Lo que hace la cadena con ella** (grabada con el flujo y el servicio del kit:
`python/resultados/gemelo_en_simulacion.md`). Saltan 128 avisos y todos son «regar», uno por riego; ninguna alarma
de residuo, de sonda ni de red. El residuo del gemelo es de 0,22 pp (RMS) y nunca llega a 1 pp (umbral: 2 pp). El
KPI de horas de estrés no pasa de 2 h en 24 h después del primer día (avisa a partir de 6 h). La habilidad a 7
días tiene una mediana de 0,86 en el tomate en suelo, 0,68 y 0,67 en el calabacín y el arándano, y 0,46 en la
maceta; en la maceta y el arándano baja del umbral (0,1) durante 47 y 34 horas.

**Límites.**

- **No está validada contra la finca**, y con estos datos no puede estarlo: en agosto el tomate no se regó y al
  registro del arándano le falta el 89 % del riego. Que el agua simulada del calabacín y del arándano se parezca a
  la real (60,8 frente a 62,8 L/día y 32,1 frente a 34,9) es un ajuste de la superficie, no una validación.
- **Las cifras dependen de los dos supuestos; la forma del resultado, no.** Repetida con la mitad y el doble de
  agua útil y con un 30 % menos y más de superficie (`python/resultados/simulacion_sensibilidad.md`), todos los
  sectores siguen por encima del 94 % del tiempo en «Óptimo», pero los riegos van de 67 a 254 y el agua, de 161 a
  357 L/día. Con la mitad de agua útil, el estrés después del primer día sube al 5,6 %.
- **El gemelo acierta en ella por construcción**: la planta simulada usa la misma ecuación que el gemelo. Sirve
  para comprobar que la cadena hace lo que debe y para enseñar los KPI con un riego que funciona. Lo bien o mal
  que el gemelo predice la finca real está en *Resultados*, y no cambia.
- **El lazo se cierra dentro del simulador.** El CSV simulado ya trae el riego decidido; Node-RED lo reproduce y
  no manda ninguna orden a ninguna válvula. Por eso los botones ⚡ no cambian el riego simulado: si provocas una
  sonda caída durante la simulación, salta el aviso, pero la válvula simulada sigue su guion. Los enclavamientos
  se prueban en `pruebas/test_simulacion.py`, no en directo.
- **La finca real sigue sin actuarse.** El sistema desplegado es una sombra digital con recomendación: avisa y
  recomienda, y el riego lo decide una persona.
- **En Grafana, la franja dice de dónde sale lo que se escribe ahora.** Las gráficas enseñan una ventana de
  tiempo: al pasar de una reproducción a otra, durante esa ventana (30 min en el panel técnico, 1 h en la vista
  para quien decide) hay puntos de las dos.

**Regenerarla** (con el entorno de `python/requirements.txt` y Node.js):

```
python python/finca_simulada.py                     # el CSV, el gemelo de la simulada y el resumen (misma semilla → mismo fichero)
python python/finca_simulada.py --sensibilidad      # qué cambia con otra agua útil y otra superficie
node visor/herramientas/grabar.js --simulacion      # la pasa por el flujo y el servicio del kit, sin MQTT
python visor/herramientas/compactar.py --simulacion # la deja lista para la maqueta
python python/evaluar_simulacion.py                 # cómo se porta el gemelo en ella
```

## Topics MQTT

| Topic | Contenido | QoS |
|---|---|---|
| `finca/meteo` | `ts, temp, hr, lluvia, viento, radiacion, presion` (ERA5 vía Open-Meteo) | 0 |
| `finca/invernadero` | `ts, temp_int, hr_int, temp_ext, hr_ext` (solo desde el 21-jul) | 0 |
| `finca/sectorN/suelo` | `ts, humedad, ec, ph`, en bruto, como los da la sonda | 0 |
| `finca/sectorN/riego` | `ts, minutos, litros, valvula` | 0 |
| `finca/sectorN/estado` | `ts, sector, cultivo, humedad, clase, etiqueta` (retenido) | 0 |
| `finca/alerta/<tipo>/<sector>` | `ts, sector, cultivo, humedad, tipo, nivel, mensaje` | **1** |
| `finca/gemelo/sectorN` | `medida, fao, sindy, residuo, residuo_sindy, residuo_1h, umbral_residuo, umbral_residuo_1h, pico, b, et0, prevision_24h, horas_hasta_riego, modelo_prevision` | 0 |
| `finca/gemelo/kpi/sectorN` | `horas_estres_24h, disponibilidad_24h, habilidad_7d` (+ motivo si no se calcula), `ultima_lectura, edad_dato_min, edad_max_min, caducado, estado` (una vez por hora de datos) | 0 |
| `finca/cmd/gemelo` | `{"sector": 4, "escenario": "sin_riego", "horas": 72}` (también `riego_ahora` con `litros`, `ola_calor` con `factor_et0`, `sector: "todos"`) | 1 |
| `finca/gemelo/escenario/sectorN` | `humedad_ahora, humedad_24h, horas_hasta_umbral_riego, horas_hasta_estres, horas_hasta_marchitez, trayectoria, resumen` (o `limitacion` si el modelo no conoce el riego) | 1 |
| `finca/cmd/asistente` | `{"id": "...", "pregunta": "¿cuándo tengo que regar el arándano?"}` | 1 |
| `finca/asistente/respuesta` | `id, pregunta, filtros, origen (ia/reglas/vacio), respuesta, confianza, evidencia, ignorado, versiones, registro_n, actua_sobre_la_finca: false` | 1 |
| `finca/gemelo/estado` | modelos cargados y sus ecuaciones, `origen` y `finca` (con qué finca trabaja), `version` (retenido; `en_marcha: false` si el servicio se cae) | 1 |
| `finca/origen` | de dónde salen los datos que se reproducen: `origen` (`registro` o `simulacion`), `simulacion` (true/false), `nombre, desde, hasta, ts` (retenido; lo publica el reproductor al arrancar) | 1 |
| `finca/aviso/correo` | cada correo de avería: `id, tipo, sector, asunto, estado` (`enviado`, `error`, `sin_configurar`, `limite`), `detalle, ts_finca, simulacion` | 1 |
| `finca/aviso/estado` | el servicio de avisos: `en_marcha, version, correo_configurado, para` (tapada), `servidor, max_hora` (retenido; `en_marcha: false` si se cae) | 1 |
| `finca/cmd/avisos` | `{"comprobar": true}` entra en el servidor de correo sin mandar nada (respuesta en `finca/aviso/acceso`) · `{"prueba": true}` manda un correo de prueba | 1 |

QoS 1 significa «al menos una vez»: el mismo mensaje puede llegar repetido. El servicio del gemelo y la maqueta
reconocen un aviso o una pregunta repetidos y no los cuentan dos veces. Cada pulsación de un botón del asistente
lleva un identificador distinto.

## Measurements en InfluxDB (bucket `finca`)

| Measurement | Campos | Etiquetas |
|---|---|---|
| `crudo` | `humedad, ec, ph` tal como llegan, antes de validar; `ts_origen` (la hora de la medida) | `sector` |
| `suelo` | `humedad, ec, ph, clase` | `sector, cultivo` |
| `riego` | `minutos, litros, valvula` | `sector, cultivo` |
| `meteo` | `temp, hr, lluvia, viento, radiacion, presion` | `fuente` |
| `invernadero` | `temp_int, hr_int, temp_ext, hr_ext` | `ubicacion` |
| `calidad` | `descartadas, valor` | `sector, motivo` |
| `alerta` | `humedad, mensaje` | `tipo, nivel, sector` |
| `gemelo` | `medida, fao, sindy, residuo, residuo_sindy, residuo_1h, umbral_residuo, umbral_residuo_1h, pico, b, et0, prevision_24h, horas_hasta_riego` | `sector, cultivo, modelo` |
| `escenario` | `humedad_ahora, humedad_24h, humedad_final, horas_hasta_umbral_riego, horas_hasta_estres, horas_hasta_marchitez` | `sector, escenario` |
| `kpi` | `horas_estres_24h, disponibilidad_24h, habilidad_7d, humedad, edad_dato_min, caducado, ultima_lectura, estado_estres, estado_disponibilidad, estado_habilidad, lecturas_24h, pares_7d, rmse_gemelo_7d, rmse_persistencia_7d` | `sector, modelo` |
| `servicio` | `en_marcha` (1/0, del mensaje de estado y del testamento MQTT) | `servicio` |
| `origen` | `simulacion` (0 = registro real, 1 = finca simulada), `nombre`; un punto cada vez que arranca una reproducción | `origen` |
| `asistente` | `pregunta, respuesta, registro_n` | `origen, confianza` |

### Umbrales de cada sector (README del dataset, escala 0–100 de la sonda)

| Sector | Cultivo | Marchitez (PMP) | MADP | Capacidad de campo | Saturación | Inicio / fin de riego |
|---|---|---|---|---|---|---|
| 1 y 2 | tomate (suelo) | 20 | 40 | 60 | 80 | 40 / 60 |
| 3 | tomate (maceta) | 30 | 60 | 80 | 90 | 60 / 80 |
| 4 | calabacín | 40 | 80 | 90 | 95 | 80 / 90 |
| 5 | arándano | 35 | 70 | 90 | 95 | 50 / 60 |

Clases: 0 Peligro (< PMP) · 1 Estrés (< MADP) · 2 Óptimo (< CC) · 3 Exceso (< saturación) · 4 Saturación.

## Alertas

| Alerta | Cuándo salta | Nivel |
|---|---|---|
| `regar` | humedad bajo el umbral de inicio de riego durante 3 lecturas (30 min) con la válvula cerrada | decisión |
| `peligro` | humedad bajo el punto de marchitez durante 3 lecturas | alarma |
| `riego_sin_efecto` | 30 min de válvula abierta, suelo por debajo de capacidad de campo y la humedad no sube 2 puntos | alarma |
| `sonda_caida` | la sonda marca 0 % durante 6 h | alarma |
| `sonda_congelada` | la sonda repite el mismo valor durante 48 h | aviso |
| `sonda_recuperada` | una sonda caída o congelada vuelve a medir | info |
| `sin_datos` | más de 2 h sin una humedad válida en un sector (o sigue callado 30 min después de volver la red) | alarma |
| `red_caida` | 3 sectores o más sin datos a la vez (la pasarela o el Wi-Fi, no una sonda) | alarma |
| `datos_recuperados` · `red_recuperada` | vuelven las lecturas | info |
| `gemelo_sube` | la humedad sube más de lo que explica el gemelo en 3 lecturas seguidas (¿riego no registrado o lluvia?) | aviso |
| `gemelo_baja` | la humedad baja más de lo que prevé el gemelo en 3 lecturas seguidas (¿fuga, drenaje o sonda?) | alarma |
| `gemelo_sube_1h` | en la última hora la humedad ha subido más de lo que prevé el gemelo, 3 lecturas seguidas (escalón: ¿un riego que no está en el registro?) | aviso |
| `gemelo_baja_1h` | en la última hora ha bajado más de lo que prevé el gemelo, 3 lecturas seguidas | aviso |

Cada alerta salta una vez y se rearma cuando la situación se corrige (histéresis de 2 puntos), como el
protocolo del detector del turbofán. Las del gemelo (pestaña 4) usan el residuo del modelo en vez de un
umbral fijo, y se rearman cuando el residuo vuelve a su banda o cambia de signo. Residuo de 10 min: banda de ±4 desviaciones robustas (MAD) con un mínimo de 2 puntos. Residuo
a 1 h (lo que prevé el gemelo desde la lectura de hace una hora, sin asimilar entre medias): banda elegida
con un **presupuesto de carga de alarmas** de 1 aviso al día por sector con los datos con los que se ajusta el modelo desplegado (±4,5 pp en el
calabacín, ±2 pp en el arándano; en la comparación con datos no vistos la banda se recalcula con el tramo de
entrenamiento y sale ±5,0 pp en el calabacín). Por qué hacen falta las dos escalas: ver *Detectores de residuo* más abajo.

### Lo que sale en la demo de agosto (25-jul → 1-sep-2025)

| Alerta | Veces | Dónde |
|---|---|---|
| `regar` | 43 | 41 en el calabacín (S4), 1 en S1 y 1 en S2 |
| `riego_sin_efecto` | 3 | calabacín (S4): más de 30 min regando y la humedad no sube |
| `peligro` | 2 | S2 (5-ago) y S1 (24-ago): tomate en suelo seco sin riego (19 %) |
| `sonda_caida` | 1 | S3: la sonda marca 0 % toda la temporada |
| `red_caida` / `red_recuperada` | 7 / 5 | varios sectores se callan a la vez |
| `sin_datos` / `datos_recuperados` | 9 / 9 | huecos de un solo sector, o un sector que sigue callado al volver la red |
| lecturas en cuarentena | 15 | 14 de S5 y 1 de S4, con humedad por encima de 100 % |
| `gemelo_sube` / `gemelo_baja` | 8 | 5 en el calabacín y 3 en el arándano (residuo de 10 min) |
| `gemelo_sube_1h` / `gemelo_baja_1h` | 182 | 58 en el calabacín y 124 en el arándano: los riegos que no están en el registro |

En total, 269 avisos. El 3-dic-2026 se reprodujo agosto entero por el broker, Node-RED y el servicio del gemelo
y salieron los mismos 269, idénticos a los de la grabación (`docs/08_verificacion.md`, tabla 8.5). Repetido el
4-dic con `set_tcp_nodelay true` en el broker, salen los mismos 269, pero 10 avisos de vuelta del vigilante
llevan la hora de la lectura anterior (§8.4.2): en vivo, la hora de esos avisos puede variar en 10 minutos.

**Los dos primeros cortes de red caen al principio de la demo.** Contando desde que pulsas ▶:

| Segundo | Qué pasa | Fecha real |
|---|---|---|
| 0:15 | Dejan de llegar lecturas de los 5 sectores | 25-jul-2025, 12:50 |
| 0:18 | Salta solo `red_caida`; la maqueta pone los sectores en «Sin datos» y el dato como caducado (`capturas/vivo/corte_real_25jul.png`) | 14:50 |
| 0:25 | Vuelven las lecturas: `red_recuperada` | 20:30 |
| 0:43 a 0:51 | Segundo corte, igual: aviso a los 0:46 | 26-jul-2025, de 11:50 a 17:50 |
| 0:52 a 3:10 | Sin cortes ni avisos de sondas: el mejor tramo para los botones ⚡ | 26 a 31-jul |

El primer corte vale como demostración sin pulsar nada: es un fallo real y el sistema responde igual que con el
botón. Si pulsas «⚡ Se cae la red» mientras dura un corte real no cambia nada (el aviso ya ha saltado), y
«✔ Quitar los fallos» no trae lecturas hasta que el corte real termina. `verificar.py` lo tiene en cuenta: si
empieza dentro de un corte, para la demo y la vuelve a empezar, y antes de provocar su fallo espera a que estén
llegando lecturas.

Qué se puede contar con esto en la presentación:

- **El calabacín pasa mucho tiempo por debajo de su umbral de riego (80 %).** La regla pide riego 41 veces.
  O el umbral es demasiado alto o el riego no basta. Ojo: la regla mira el registro de riego, y a ese registro
  le falta la mitad de los riegos del calabacín (ver *El riego que el registro no trae*).
- **Al registro de riego le falta el 89 % del agua del arándano.** El gemelo lo señaló con su residuo y la
  telemetría en bruto de la válvula lo confirma. Es el hallazgo principal del proyecto.
- **Los cortes de datos llegan en varios sectores a la vez.** Eso apunta a la pasarela o al Wi-Fi, el punto
  más frágil del sistema, más que a una sonda concreta.
- **La sonda del sector 3 está muerta.** Por eso el sistema necesita detectar fallos de sensor y no solo
  vigilar el cultivo.

## Avisos por correo

Las alertas llegan a Node-RED, a Grafana y a la maqueta, pero quien mantiene la finca (el técnico de instrumentación
y riego, U2 del CONOPS) no está mirando una pantalla. Desde la 7.2, el servicio `avisos` (`python/avisos_correo.py`)
le manda un correo cuando hay una **avería que alguien tiene que ir a arreglar**:

| Manda correo | No manda correo |
|---|---|
| `sonda_caida`, `sonda_congelada`, `sin_datos`, `riego_sin_efecto` y el gemelo caído | `regar` y `peligro`, que son para quien decide (maqueta y vista para quien decide); `red_caida`, que en el registro se va y vuelve sola (Grafana), y las alarmas del residuo |

**Pocos correos** (un presupuesto de carga de alarmas, como el del residuo a 1 h): uno por avería, hasta que se
arregla (`sonda_recuperada`, `datos_recuperados` o el gemelo que vuelve), y **como mucho 2 por hora**
(`CORREO_MAX_HORA`). Lo que pasa del límite no sale, y la página lo dice. Cada ▶ Demo empieza de cero. Lo de la
finca simulada llega con «SIMULACIÓN ·» delante.

**Va aparte del gemelo**: es otro contenedor, así que si el gemelo se cae, el correo «Gemelo caído» sale igual (lo
sabe por el testamento MQTT del gemelo). Usa la biblioteca estándar de Python (`smtplib`): no añade paquetes.

### Para que salga de verdad (con tu Gmail, gratis)

1. En tu cuenta de Google, activa la **verificación en dos pasos** y crea una **contraseña de aplicación**:
   *Cuenta de Google → Seguridad → Verificación en dos pasos → Contraseñas de aplicaciones*. Son 16 letras. Las
   cuentas de la universidad suelen tenerlo desactivado: usa una personal. Nunca pongas la contraseña normal.
2. En la carpeta del kit, copia `.env.ejemplo` como `.env` y rellena `CORREO_USUARIO` y `CORREO_CLAVE` (y
   `CORREO_PARA`, si quieres que llegue a otra dirección). En Windows, desde PowerShell:
   `Copy-Item .env.ejemplo .env` y después `notepad .env`. **El `.env` es tuyo**: no lo subas ni lo mandes a nadie
   (`.gitignore` ya lo deja fuera de git).
3. `docker compose up -d`: vuelve a crear el contenedor `avisos` con la cuenta.
4. Abre <http://localhost:8090> y pulsa **Mandar un correo de prueba**. En unos segundos pone «✓ Enviado» y te
   llega el correo. Si no, dice por qué: el usuario o la contraseña no valen, o no llega al servidor de correo.
5. `docker compose exec gemelo python verificar.py`: el bloque 10 entra en el servidor de correo con tu cuenta y
   sale, **sin mandar ningún correo**.

Con otro proveedor: `CORREO_SERVIDOR` y `CORREO_PUERTO` (465 con SSL o 587 con STARTTLS). La página solo se abre en
este ordenador (`127.0.0.1:8090`) y enseña la dirección tapada (`a***@gmail.com`).

**Si en clase no sale:** algunas redes, como las de muchas universidades, bloquean el correo saliente. Conecta el
portátil a los datos del móvil. La página lo dice: «no llego a smtp.gmail.com».

### En la demo de la exposición

Ensayado el 7-dic sin Docker y con un servidor de correo de mentira
(`docs/evidencias/ensayo_correo_7_2_2026-12-07.txt`): **2 correos en 92 s**. El 8-dic, con Docker y Gmail de verdad
en el portátil del autor, llegó el primero (la dirección está tapada en la captura):

![Correo de la avería del sector 3, recibido en Gmail el 8-dic-2026](capturas/vivo/correo_real_gmail_2026-12-08.png)

| Paso | Qué pasa | Correo |
|---|---|---|
| 1 · ▶ Demo: agosto | a los 8 s salta `sonda_caida` en el sector 3 | «Gemelo del riego: Sonda caída en el sector 3 (tomate en maceta)» |
| 2 · ▶ Demo: riego automático (simulación) | solo avisos «Regar», que atiende el riego automático | ninguno |
| 3 · parar el gemelo | el broker publica su testamento | «Gemelo del riego: Gemelo caído», en menos de 1 s |

Cada correo dice qué ha pasado, qué hacer, la hora de la finca (y si es el registro real o la simulación) y la
hora del aviso.

## Grafana

<http://localhost:3000> (usuario `lab`, contraseña `lab-finca-2026`). **Ya viene configurado**: al arrancar,
Grafana lee la carpeta `grafana/` del kit (aprovisionamiento) y crea la fuente de datos
**Finca InfluxDB (Flux)** y el panel **Gemelo del riego · finca de Arnesano** (carpeta *Finca Arnesano*).
Arriba se elige el sector; el rango por defecto es «últimos 30 minutos» (demo en vivo).

Los dos paneles llevan arriba del todo una franja, **De dónde salen los datos que se ven**: «Registro real de la
finca» o, en ámbar, «SIMULACIÓN · riego automático ficticio · no son datos de la finca». Lee la medida `origen`,
que Node-RED escribe cada vez que arranca una reproducción. Dice de dónde sale lo que se escribe ahora; lo
anterior al último ▶ puede ser de la otra reproducción (ver *La finca simulada con riego automático*, límites).

| Panel | Qué enseña | Regla de frescura (S12) |
|---|---|---|
| Servicio del gemelo | EN MARCHA / PARADO (estado y testamento MQTT del servicio) | R4: la pérdida de conexión se ve |
| Última humedad recibida hace | segundos desde la última lectura guardada (rojo a partir de 60 s) | R4 |
| KPI de cada sector | estrés 24 h, disponibilidad 24 h, habilidad 7 d, con su estado; hora de la finca del último dato, edad y «CADUCADO» | R1 (30 min declarados), R2 (hora del dato), R3 (fila caducada en rojo) |
| Humedad medida y lo que prevé el gemelo | medida, FAO-56 + RLS y SINDy del sector elegido | |
| Residuo = medida − gemelo | residuo de 10 min con la banda de ±2 pp y residuo a 1 h con su banda | |
| Horas hasta el umbral de riego | si no se riega, con el modelo de previsión del sector | |
| Habilidad del gemelo (7 días) | los cuatro sectores con gemelo y la línea de 0,1 | |
| b recalibrado (RLS) | cómo se adapta el coeficiente de evapotranspiración | |
| Alertas recientes · Asistente | las últimas alertas y las últimas preguntas con su origen y confianza | |

### Vista para quien decide

El segundo panel, **Finca de Arnesano · vista para quien decide**, es para quien no necesita ver residuos ni
modelos: una fila por sector con lo que hace falta para decidir. Rango por defecto: la última hora (demo en vivo).
Sigue las reglas de diseño de la S12 (§A8.2): poco y grande arriba, el color solo cuando algo pide atención y la
edad del dato junto al valor.

| Panel | Qué enseña |
|---|---|
| Estado de cada sector ahora | Peligro · Estrés · Óptimo · Exceso · Saturación en grande y con su color; si la sonda está caída o no llegan datos, eso manda (un fallo del aparato no es un estado del cultivo, §A7.5) |
| Gemelo · Último dato hace (R4) | los mismos dos indicadores de vida del panel técnico |
| Qué hacer en cada sector | **Qué hacer** (regar ya · regar en las próximas 6 h · no regar: sobra agua · revisar la sonda · nada), humedad, horas hasta regar (o «más de 72 h»), humedad prevista a 24 h, los 3 KPI con su umbral en color, hora de la finca del último dato, edad y «CADUCADO» (R1-R3) |
| Avisos que piden una decisión | solo alarmas y decisiones, con el tipo en palabras |
| Litros de riego en el registro | minutos de válvula × caudal nominal, por sector (no hay caudalímetro). Al registro le faltan los riegos de menos de 15 min: casi todos los del arándano |

«Qué hacer» se decide en la consulta, por este orden: sonda caída, sin datos o dato caducado → *revisar la sonda*
(no se decide con ese sector); peligro o humedad ya bajo el umbral de riego → *regar ya*; el gemelo prevé quedar
bajo el umbral en 6 h o menos → *regar en las próximas 6 h*; exceso o saturación → *no regar*; si no, *nada que
hacer*. Tres detalles que se corrigieron el 4-dic, después de la primera comprobación con Docker:

- **El aviso dice cuándo empezó un fallo y los datos dicen si sigue.** «Sin datos» dura hasta que llega una
  lectura posterior al aviso; «Sonda caída», mientras la sonda siga en 0 %. Antes mandaba el último aviso de
  cada sector, y cuando la vuelta de una sonda venía dentro de un aviso de red («vuelven a llegar datos de 5
  sectores») el «Sin datos» ya no se quitaba: S1 lo arrastraba el 71 % de la demo.
- **Justo en el umbral todavía no toca regar** (el dataset dice «regar por debajo de»). El gemelo daba 0 horas
  con la humedad igual al umbral y el calabacín salía «Óptimo» y «regar ya» a la vez.
- **Un salto sin confirmar no decide.** Si la última lectura salta, el gemelo espera a la siguiente; mientras,
  la tabla deja la previsión en blanco (—).

Las 21 consultas Flux pasan el analizador oficial de Flux (sintaxis y tipos). Las de la versión 6 se ejecutaron
contra InfluxDB el 3-dic en el PC del autor, y las 21 de la versión 7 el 6-dic, con la finca simulada: la tabla
corregida (6.1) salió coherente en los cinco sectores y la franja del origen (7) devolvió su fila. **Con agosto,
la tabla corregida no se ha ejecutado aún contra InfluxDB**: su regla está emulada sobre agosto entero
(`grafana/pruebas/emular_tabla.py`), y `verificar.py` comprueba, al ejecutarlas, que ninguna fila se contradiga y
que lo apuntado en `origen` coincide con lo que dice el reproductor. Ningún panel se ha visto aún en pantalla. Para cambiar la vista,
edita `grafana/generar_vista_decision.py` y ejecútalo (`python grafana/generar_vista_decision.py`): Grafana la
recarga sola en 30 s. Los dos paneles se enlazan entre sí (arriba a la derecha).

Si ya tenías creada a mano una fuente de datos InfluxDB, no pasa nada: esta tiene otro nombre.
Si un panel dice *No data*, comprueba que la reproducción está en marcha y el rango de tiempo
(con `hora_original: true` los datos están en 2025: rango 9-feb → 28-sep-2025).

### Paneles extra a mano (opcional)

Para añadir paneles propios: *Dashboards → New → Add visualization* → fuente **Finca InfluxDB (Flux)**.

**Humedad del suelo por sector** (Time series):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "suelo" and r._field == "humedad")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
  |> keep(columns: ["_time", "_value", "sector"])
```

**Litros de riego por sector** (Time series con barras, o Bar chart):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "riego" and r._field == "litros")
  |> aggregateWindow(every: v.windowPeriod, fn: sum, createEmpty: false)
  |> keep(columns: ["_time", "_value", "sector"])
```

**Estado de cada sector** (Stat, con *Value mappings*: 0 Peligro rojo, 1 Estrés naranja, 2 Óptimo verde,
3 Exceso azul, 4 Saturación azul oscuro):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "suelo" and r._field == "clase")
  |> last()
  |> keep(columns: ["_value", "sector"])
```

**Alertas** (Table):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "alerta" and r._field == "mensaje")
  |> group()
  |> keep(columns: ["_time", "sector", "tipo", "nivel", "_value"])
  |> rename(columns: {_value: "mensaje"})
  |> sort(columns: ["_time"], desc: true)
```

**Calidad del dato** (Bar gauge, lecturas descartadas por sector y motivo):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "calidad" and r._field == "descartadas")
  |> group(columns: ["sector", "motivo"])
  |> sum()
```

**Meteorología** (Time series):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "meteo" and (r._field == "temp" or r._field == "radiacion"))
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
```

**Medido frente al gemelo** (Time series; cambia `sector4` por el sector que quieras):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "gemelo" and r.sector == "sector4")
  |> filter(fn: (r) => r._field == "medida" or r._field == "fao" or r._field == "sindy")
  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)
```

**Residuo del gemelo** (Time series, con *Thresholds* en ±2 y *Show thresholds: as lines*):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "gemelo" and r._field == "residuo")
  |> keep(columns: ["_time", "_value", "sector"])
```

**Horas hasta el umbral de riego si no se riega** (Stat o Bar gauge, una por sector):

```flux
from(bucket: "finca")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "gemelo" and r._field == "horas_hasta_riego")
  |> last()
  |> keep(columns: ["_value", "sector"])
```

**Coeficiente b recalibrado en línea** (Time series): igual que el anterior con `r._field == "b"` y
`aggregateWindow` en vez de `last()`. Se ve cómo el gemelo se adapta a cada sector.

### Regla de alerta en Grafana

*Alerting → Alert rules → New alert rule*:

- Consulta A:

  ```flux
  from(bucket: "finca")
    |> range(start: -5m)
    |> filter(fn: (r) => r._measurement == "alerta" and r._field == "mensaje" and r.nivel == "alarma")
    |> group()
    |> count()
  ```

- Expresiones: *Reduce* (Last) sobre A → *Threshold* `> 0`.
- Carpeta `Finca`, grupo de evaluación cada **10 s**, *pending period* 0 s.
- *Configure no data and error handling* → *Alert state if no data*: **Normal**. Si no hay alarmas en
  5 minutos, la consulta no devuelve nada y sin este ajuste la regla se queda en *No Data*.

Así hay dos alarmas independientes, como en Helsinki: la de Node-RED en el borde (MQTT, QoS 1) y la de
Grafana sobre lo guardado.

## Visor 3D del gemelo

`visor/gemelo_3d.html` es una maqueta 3D de la finca hecha con three.js. Es **un solo fichero**: se abre con doble
clic en Chrome, Edge o Firefox, sin Docker ni instalar nada.

![Visor 3D: 13 de agosto a las 07:10, calabacín seleccionado](capturas/7_visor_3d.png)

- **Grabación de agosto** (sin Docker): reproduce la demo del 25-jul al 1-sep-2025. La grabación sale del propio
  código del kit (las funciones de Node-RED del flujo y el núcleo del gemelo con `modelos/gemelo.json`), así que
  enseña los mismos avisos que la demo en vivo: 8 alarmas de residuo de 10 min y 182 de 1 h, 43 «regar», la red
  caída, la sonda del S3… Arranca el 13 de agosto a las 07:10 con el calabacín (S4) seleccionado.
- **Simulación con riego** (sin Docker): reproduce la finca simulada con riego automático, del 25-jul a las 06:00
  al 1-sep. Lleva fijo arriba un rótulo ámbar, «Simulación · riego automático ficticio. No son datos de la
  finca.», y la nota de cada sector lo repite. También sale del código del kit (el flujo y el servicio, con
  `modelos/gemelo_simulada.json`): 128 avisos «regar» y ninguno más. Al volver a **Grabación de agosto**, la
  maqueta sigue donde estaba.
- **En directo** (con Docker en marcha): conecta al Mosquitto del kit por WebSocket (`ws://localhost:9001`),
  se suscribe a `finca/#` y pinta lo que llega. Pulsa **▶ Demo: agosto** en Node-RED y lo verás moverse.
  Solo funciona abriendo el fichero desde tu ordenador (una página publicada en internet no puede hablar con tu
  `localhost`). Los avisos no son retenidos: si conectas a mitad de la demo, solo verás los que salten desde entonces.
  En directo dice además si el servicio del gemelo está en marcha o caído, y si se cae el broker lo indica y
  vuelve a conectar sola cada 3 s. Si lo que se reproduce es la finca simulada (**▶ Demo: riego automático
  (simulación)**), pone el mismo rótulo ámbar: lo sabe por `finca/origen` y por el estado del gemelo.
- **Exportar glTF** (botón de la esquina, al abrir el fichero del kit): descarga la maqueta en formato estándar,
  con el identificador y los tags MQTT de cada sonda y cada válvula. El kit ya trae una exportada y validada en
  `visor/maqueta/finca_arnesano.glb` (`docs/05_maqueta.md`).

Qué se ve:

| En la maqueta | Significa |
|---|---|
| Tierra más oscura | más húmeda (la humedad de la sonda) |
| Borde de color y etiqueta | estado del cultivo según su umbral: Peligro · Estrés · Óptimo · Exceso · Saturación |
| Plantas amarillentas y caídas | estrés o peligro |
| Gotas y tubo azul | riego que consta en el registro (litros = minutos × caudal nominal) |
| Onda en la tierra | la humedad sube 6 puntos o más en 10 min sin riego apuntado ni lluvia (los pulsos del arándano) |
| Haz de luz | aviso en la última hora: rojo alarma, ámbar aviso, azul decisión |
| Gris y LED de la sonda parpadeando | sonda caída, congelada o sin datos más de 2 h: fallo del aparato, no del cultivo |
| Luz roja en la antena de la caseta | tres sectores o más sin lectura a la vez (red caída) |
| Sol, cielo y lluvia | la hora y el tiempo de ese momento (radiación, lluvia y viento del CSV) |

El panel de la derecha es el del sector elegido (clic en un bancal, en su etiqueta o teclas 1-5): estado en grande,
humedad con la **edad del dato** al lado (R1-R3: «al día», «hace 40 min · caducado»), lo que esperaba el gemelo,
horas hasta regar, gráfica de 48 h (medida, esperada, umbral de riego, riego y avisos; con cursor y tabla), los tres
KPI con su umbral y los últimos avisos. Barra espaciadora: reproducir/pausar; ← →: diez minutos (con Mayús, una hora).
La dirección guarda el momento, el sector y, si es la simulación, el modo (`#paso=2779&sector=4`,
`#paso=8&sector=1&modo=simulacion`): sirve para preparar la presentación.

Con el dato caducado o el sector «Sin datos», el panel sigue enseñando «Regar en» y «Dentro de 24 h»: es la
previsión del gemelo calculada desde el último dato bueno, no una recomendación. La que recomienda es la vista
para quien decide de Grafana, y en ese caso dice «revisar la sonda: no decidir con este dato».

**Volver a generarlo** (por ejemplo, si cambias el flujo o reentrenas el gemelo):

```
node visor/herramientas/grabar.js                       # 8 s: reproduce agosto con el código del kit → grabacion.jsonl
python visor/herramientas/compactar.py                  # → datos_visor.json (1,2 MB)
node visor/herramientas/grabar.js --simulacion          # lo mismo con la finca simulada → grabacion_simulada.jsonl
python visor/herramientas/compactar.py --simulacion     # → datos_visor_simulada.json
cd visor/app && npm install && npm run build            # → visor/gemelo_3d.html (lleva dentro las dos grabaciones)
```

`grabar.js` necesita Node 18+ y el Python del gemelo (`pip install -r python/requirements-servicio.txt`).
En el código (`visor/app/src/`): `escena.js` la maqueta, `panel.js` el panel, `estado.js` qué está pasando en cada
instante, `datos.js` la grabación y el directo, `mqtt.js` un cliente MQTT 3.1.1 mínimo sobre WebSocket.

## Regenerar el CSV

El CSV sale de la capa `02_processed_data/merged` del dataset (`dataset_zone_1.csv` … `dataset_zone_5.csv`):

```
python scripts/construir_csv.py "<carpeta del dataset>/02_processed_data/merged" datos/finca_arnesano_10min.csv
```

Solo necesita pandas. Comprueba que los cinco sectores comparten la misma rejilla de tiempo y la misma
meteorología, y deja las lecturas de las sondas **en bruto** (con huecos, picos y códigos de error), porque
limpiarlas es trabajo de la sombra digital.

Columnas: `ts, temp, hr, lluvia, viento, radiacion, presion, temp_int, hr_int, temp_ext, hr_ext` y, para
cada sector *n* = 1…5, `sn_humedad, sn_ec, sn_ph, sn_riego_min, sn_litros`.

## El gemelo digital en Python

### Los tres modelos

La humedad θ (escala 0-100 de la sonda) sube con el riego y la lluvia y baja con la evapotranspiración,
que depende de la demanda atmosférica (ET0) y del agua que queda. La ET0 se calcula con **FAO-56
Penman-Monteith** a partir de la meteorología del CSV (`fao56.py`), por horas para entrenar y al momento
en el servicio.

1. **Balance hídrico FAO-56** (caja blanca). La ecuación la ponemos nosotros y los datos ajustan sus
   parámetros por mínimos cuadrados sobre el error de simulación a 24 h:
   `dθ/dt = a·q·(1 − θ/100) − b·ET0·θ − k·max(θ − CC, 0) + c·P`
2. **SINDy** (descubrimiento de ecuaciones, Brunton et al. 2016, con PySINDy). Los datos eligen qué
   términos de una biblioteca (θ, θ·ET0, θ²·ET0, q, θ·q, P) forman la ecuación, por regresión dispersa.
   La biblioteca está informada por la física: no hay término constante (la humedad no cambia «porque sí»)
   y se descarta cualquier ecuación en la que la evapotranspiración moje o el riego seque.
3. **PINN** (red neuronal informada por la física, Raissi et al. 2019, con PyTorch). Una red θ(t) que pasa
   por las medidas y cumple la ecuación de secado que ha encontrado SINDy, también donde faltan datos.
   Aprende a la vez los coeficientes de la ecuación (problema inverso) y rellena los huecos.

Y para contrastar: **persistencia** («dentro de 24 h, igual que ahora») y un **modelo de ML puro**
(gradient boosting con la humedad, sus cambios recientes, la ET0, el riego y la lluvia previstos).

### Resultados (python/resultados/resumen.md)

Partición temporal: se entrena con el pasado y se prueba con lo que viene después. El sector 3 no entra
(su sonda marca 0) y el arándano (S5) solo se usa desde septiembre, porque en agosto recibe riegos por
pulsos que no aparecen en el registro de riego. Los periodos, las condiciones de cada uno y los límites de
validez de cada modelo están en las fichas de [`docs/06_modelos.md`](docs/06_modelos.md).

| RMSE de la previsión (puntos de humedad) | Persistencia | FAO-56 | FAO-56 + RLS | SINDy | ML |
|---|---|---|---|---|---|
| S5 arándano, 24 h | 1,62 | 1,13 | 1,06 | **0,68** | 2,63 |
| S5 arándano, 72 h | 4,76 | 1,88 | 1,76 | **0,74** | 22,63 |
| S4 calabacín, 24 h | 1,28 | 2,20 | **1,21** | 1,28 | 1,79 |
| S4 calabacín, 72 h | **2,88** | 6,18 | 3,52 | **2,88** | 2,99 |
| S1 y S2 tomate | la humedad casi no cambia: ningún modelo mejora la persistencia (0,3-0,4) | | | | |

Lo que se puede contar:

- **SINDy descubre la ley de secado.** Con 4 días del arándano (sin riego ni lluvia, quedan 3 candidatos)
  se queda con 2 términos, `dθ/dt = −4,12·θ·ET0 − 8,51·θ²·ET0`: la pérdida es proporcional a la ET0 y crece con la humedad, la
  forma del coeficiente de estrés de FAO-56. Prevé el secado a 72 h con 0,74 puntos de error, frente a
  1,88 del balance lineal y 4,76 de la persistencia (`resultados/secado_arandano.png`).
- **SINDy también dice cuándo no hay ley que encontrar.** En el calabacín solo se queda con el término de
  riego (los de evapotranspiración salen con el signo imposible y se descartan), así que en septiembre, sin
  riego, equivale a la persistencia. En los tomates (S1, S2) no encuentra nada: `dθ/dt = 0`.
- **El ML puro no extrapola.** Con pocos datos y fuera del rango de entrenamiento se va a 22,6 puntos
  a 72 h. Los modelos con física aguantan.
- **El gemelo tiene que recalibrarse.** El calabacín se seca mucho más despacio en septiembre (se deja de
  regar y probablemente se acaba el cultivo). El balance ajustado en agosto falla (2,20 a 24 h); con la
  recalibración en línea de `b` por mínimos cuadrados recursivos (RLS) baja a 1,21, por debajo de la
  persistencia. A 72 h todavía no la mejora.
- **La PINN rellena huecos.** Se esconden 3 días del secado del arándano: la PINN los reconstruye con
  1,21 puntos de error, frente a 2,00 del balance simulado y 2,62 de la interpolación lineal
  (`resultados/pinn_huecos.png`). El peso de la física (λ = 0,1) importa: con λ = 1 el error sube a 1,70.
- **El residuo encuentra lo que el modelo no sabe.** En la demo de agosto la alarma de residuo de 10 min
  salta 8 veces (5 en el calabacín, 3 en el arándano). Cuatro de las cinco del calabacín llegan durante un
  riego o en los 40 minutos siguientes (riegos de 16 a 55 min; la mediana de los 55 riegos de la demo es
  16 min): el balance, calibrado con medias horarias, reparte el agua en la hora y la sonda, cerca del
  gotero, sube de golpe (`resultados/causas_alarmas_s4.csv`, `resultados/gemelo_en_linea_s4.png`). La
  quinta (29-jul, 06:30) es una subida de 10 puntos sin ningún riego registrado: la única que de verdad
  no tiene explicación.
- **Cada sector prevé con el modelo que ganó en su prueba** (`modelo_prevision` en `gemelo.json`):
  SINDy en el arándano (habilidad 0,58 frente a la persistencia) y FAO-56 + RLS en el calabacín (0,06:
  apenas aporta, y el KPI de habilidad lo dirá en línea).
- **Ojo con el rango validado.** El modelo del arándano se calibró y se probó en septiembre, sin riego y con la
  humedad por debajo del 53 %. En la demo de agosto trabaja con riego y entre el 53 y el 87 %: fuera de ese
  rango. Por eso su habilidad en línea es −6,4 y el panel lo marca.

### Cómo funciona el servicio

En cada lectura de humedad, `gemelo_servicio.py`:

1. **Predice** la lectura con el balance y con SINDy a partir de la anterior y de lo que ha pasado entre
   medias (ET0, litros, lluvia).
2. **Calcula el residuo** (medido − previsto). Un pico suelto de más de 15 puntos se marca y no cuenta.
3. **Asimila** la medida: el gemelo vuelve a partir del dato real, como en Helsinki.
4. **Recalibra `b` en línea** (RLS) en las horas limpias y lejos de un riego, entre la mitad y el doble
   del valor calibrado.
5. **Mira hacia delante**: humedad dentro de 24 h y horas hasta el umbral de riego si no se riega, con la
   ET0 de las últimas 24 h como previsión del tiempo y el modelo de previsión del sector.
6. **Residuo a 1 h**: repite la última hora desde la lectura de hace 6 sin asimilar entre medias (para ver
   escalones que en el residuo de 10 min dejan una sola lectura rara).

Además, el servicio guarda una **memoria horaria** (`historial.py`, la misma agregación que `datos.horario`),
calcula los **3 KPI** al cerrar cada hora de datos (`kpis.py`), escucha las alertas de Node-RED y contesta
al **asistente** (`asistente.py`). Toda la lógica está en la clase `Nucleo`, sin MQTT, y por eso se puede
probar entera fuera de línea (`evaluar_explotacion.py` y `evaluar_asistente.py` la usan).

Los escenarios se piden con los botones de la pestaña 4 o publicando en `finca/cmd/gemelo` desde MQTT
Explorer (pestaña *Publish*, formato JSON), por ejemplo:

```json
{"sector": 5, "escenario": "ola_calor", "factor_et0": 1.3, "horas": 72}
```

Respuesta en `finca/gemelo/escenario/sector5`, por ejemplo (13-ago, 08:00): «arándano (5): 69 % ahora,
40 % en 24 h. Umbral de riego en 7 h, estrés ya, marchitez en 29 h.» Si se pide «riego 20 L» en un sector
cuyo modelo no conoce la respuesta al riego (el arándano: el registro no explica su humedad, `a ≈ 0`), el
gemelo responde «no lo sé» en vez de simularlo.

### Reentrenar o ejecutarlo en tu PC

Los modelos ya vienen entrenados en `python/modelos/gemelo.json`. Para reentrenar (en el entorno base de
conda, que ya tiene numpy, pandas, scikit-learn, matplotlib y torch):

```
cd python
pip install pysindy paho-mqtt tzdata
python entrenar_gemelo.py                 # unos minutos en CPU (la PINN es lo que más tarda)
python entrenar_gemelo.py --sin-pinn      # en segundos, sin PyTorch
python entrenar_gemelo.py --solo-umbrales # no reentrena: recalcula las bandas de residuo y los avisos de la demo
docker compose restart gemelo             # (desde la carpeta del kit) para que el servicio cargue los nuevos
```

Para ver solo una parte:

```
python ver_sindy.py --sector 5      # ejecuta SINDy y explica la ecuación que descubre (sectores 1, 2, 4 o 5)
python probar_pinn.py               # entrena solo la PINN y vuelve a generar resultados/pinn_huecos.png
python evaluar_explotacion.py       # detectores, causas de las alarmas, KPI de la demo (unos 15 s)
python evaluar_asistente.py         # conjunto dorado, saneado, respaldo, registro y respuestas de ejemplo
python asistente.py --traducir "¿cuándo tengo que regar el arándano?"   # solo la traducción a filtros
python asistente.py --esquema       # el esquema JSON de salida (el contrato)
python comprobar_riego_bruto.py     # el riego del registro frente a la telemetría en bruto (resultados/riego_bruto.md)
```

Para ver el servicio en tu terminal en vez de en Docker: `docker compose stop gemelo` y después
`python gemelo_servicio.py --broker localhost`.

## Explotación del gemelo (S09-S12)

### KPI con definición cerrada (`kpis.py`)

Se calculan en el servicio al cerrar cada hora de datos y se publican en `finca/gemelo/kpi/sectorN`.

| KPI | Fórmula | Ventana | Denominador | Umbral | Decisión que dispara |
|---|---|---|---|---|---|
| **Horas en estrés hídrico** | horas con humedad media < MADP del cultivo | 24 h móviles | horas con ≥ 3 lecturas válidas (`horas_con_dato_24h`) | ≥ 6 h | revisar la programación del riego del sector (o la sonda si la disponibilidad es < 90 %) |
| **Disponibilidad del dato** | lecturas válidas / 144 × 100 | 24 h móviles | 144 lecturas esperadas (una cada 10 min) | < 90 % | no decidir el riego de ese sector con el gemelo hasta revisar la sonda o la red |
| **Habilidad del gemelo** | 1 − RMSE(gemelo a 24 h) / RMSE(persistencia a 24 h), con las entradas que hubo | previsiones con objetivo en los últimos 7 días | nº de pares (mínimo 24, `pares_7d`) | < 0,1 | no usar la previsión del gemelo para decidir el riego de ese sector; revisar y reentrenar |

- **KPI descartado**: eficiencia del uso del agua (kg de fruto por m³). El dataset no trae cosecha ni
  superficie por sector: un KPI sin fuente de datos es una promesa, no un indicador.
- La habilidad no se calcula si el sector no tiene gemelo (S3) o si apenas cambia en 24 h (persistencia
  < 0,5 pp): se publica el motivo.
- La habilidad es la misma métrica de la tabla de evaluación, pero en línea: así se ve si el gemelo sigue
  valiendo con los datos de hoy.
- **Frescura** (reglas de la S12): R1 cada mensaje declara su edad máxima admisible (30 min de la finca);
  R2 cada valor lleva la hora de su último dato (`ultima_lectura`); R3 `caducado` = más viejo que lo
  admisible, y el panel lo pinta en rojo; R4 el estado del servicio (testamento MQTT) y la llegada de datos
  se ven en Grafana. El reloj es el de los datos, así que funciona igual en la demo acelerada.

En la demo de agosto (`resultados/kpis_demo.png`, `resultados/explotacion.md`):

| Sector | % de horas con el estrés en aviso | % con la disponibilidad en aviso | Habilidad media |
|---|---|---|---|
| S1, S2 tomate | 98-99 % | 21-22 % | 0 (o no calculable: no cambian) |
| S3 tomate maceta | — (sin dato) | 99 % | sin gemelo |
| S4 calabacín | 86 % | 16 % | −0,17 (no usar su previsión) |
| S5 arándano | 99 % | 21 % | −6,4 (en agosto el gemelo no ve los pulsos de riego) |

El KPI de estrés está en aviso casi siempre: con los MADP del README del dataset, la finca pasa la mayor
parte del tiempo por debajo. O esos umbrales no son los del manejo real (el controlador del arándano
riega entre 50 y 60 %, por debajo de su MADP de 70 %), o se riega en déficit. Un KPI que siempre está en
rojo no decide nada: antes de usarlo hay que validar los umbrales con el agrónomo.

### Detectores de residuo (S09-S10, `detectores.py`)

Mismo protocolo para todos, como el laboratorio de anomalías: la escala y los umbrales salen del
entrenamiento y se evalúan en datos que el modelo no vio. Evento = «agua que nadie ha puesto»: la humedad
horaria sube más de 1,5 pp sin riego registrado ni lluvia (etiqueta por regla física: es una hipótesis).

| Detector | S4: eventos detectados | S4: avisos/semana | S5: eventos detectados | S5: avisos/semana |
|---|---|---|---|---|
| Umbral + confirmación, residuo de 10 min (el de Node-RED) | 0 de 27 | 0,3 | 0 de 65 | 0,6 |
| **Umbral + confirmación, residuo a 1 h** | **15 de 27 (56 %)** | **3,7** | **52 de 65 (80 %)** | 23,5 |
| EWMA (λ = 0,2, umbral p99) | 10 de 27 | 5,8 | 65 de 65 | 114 |
| CUSUM (k = 0,5σ, umbral p99) | 0 de 27 | 0 | 21 de 65 | 10,2 |
| Isolation Forest (umbral p99) | 17 de 27 | 13,6 | 48 de 65 | 30,8 |

- El residuo de 10 min **no ve los escalones**: un riego sin registrar deja una sola lectura rara y el
  gemelo la asimila. A 1 h el escalón dura una hora y la misma regla de 3 lecturas lo caza.
- EWMA detecta todos los eventos de S5, pero con 114 avisos por semana (y en S4 detecta menos: 10 de 27).
  Isolation Forest detecta dos más en S4 a cambio de casi cuatro veces más avisos. Nadie atendería esa carga
  (carga de alarmas, ISA-18.2). CUSUM degenera porque la sonda está cuantizada a 1 punto (la σ robusta sale ≈ 0).
- **Decisión**: dos escalas de umbral + confirmación, con la banda de 1 h elegida para dar como mucho
  1 aviso al día en el entrenamiento (`resultados/curva_avisos_1h.png`). En el arándano da ~3 al día en
  agosto porque el problema es real y diario: el registro de riego está incompleto. Se arregla dándole al
  modelo el riego que le falta, no subiendo el umbral.
- **Cambio del 3-dic-2026**: la regla se rearma también cuando el residuo cambia de signo sin pasar por la
  banda (antes no lo hacía y se callaba avisos). Con la regla anterior la fila en negrita daba 49 de 65 y
  19,7 avisos por semana en S5. Las bandas no cambian.

### El riego que el registro no trae (`comprobar_riego_bruto.py`)

El CSV del kit sale de la capa procesada del dataset, y esa capa **descarta los riegos de menos de 15 minutos**
(README del dataset, §5.1). El arándano se riega justo así. Comparando con la telemetría en bruto de las válvulas
(`raw_actuators.csv`, solo los registros observados físicamente) en la demo de agosto:

| | S4 calabacín | S5 arándano |
|---|---|---|
| Aperturas de la válvula en bruto | 284 (7,5 al día; 7 min de mediana) | 582 (15 al día; 5 min de mediana) |
| Minutos de riego: bruto / registro | 2156 / 1112 | 3294 / 362 |
| **Falta en el registro** | **48 %** | **89 %** |
| Saltos de humedad de 6 pp con la válvula abierta en ese tramo o en el anterior | 114 de 171 (67 %; por azar, 23 %) | 485 de 656 (74 %; por azar, 47 %) |
| Saltos explicados por el registro | 22 | 20 |

![Arándano, 13-ago-2025: humedad, riego en bruto y riego en el registro](python/resultados/riego_bruto_s5.png)

El residuo del gemelo llevaba desde el principio señalando «agua que el registro no explica». No era una fuga
ni faltaba un caudalímetro: el dato estaba incompleto, y una fuente que ningún modelo había visto lo confirma.
Límite: con 15 pulsos al día casi cualquier hora tiene un riego cerca, así que esto confirma la causa, no mide
la precisión de los avisos; y un 19 % de los saltos no tiene apertura ni en bruto.

Para repetirlo con el dataset: `python comprobar_riego_bruto.py --bruto <dataset>/01_raw_data/raw_irrigation_actuators/raw_actuators.csv`.
Sin el dataset usa `resultados/riego_bruto_10min.csv`, que ya viene calculado.

### Asistente gobernado (S12, parte C · `asistente.py`, pestaña 5)

Patrón de la S12: el modelo de lenguaje **traduce**, el gemelo **calcula**.

```
pregunta ─► traductor ─► filtros JSON ─► saneado + validación ─► motor del gemelo ─► respuesta + evidencia
            (LLM opcional;  (esquema cerrado:         (historial, gemelo, KPI,       (origen, confianza,
             si no, reglas)  enums, rangos, sin extras) escenarios; determinista)    registro encadenado)
```

- **Esquema** (`python asistente.py --esquema`): `accion` ∈ {consultar, simular, explicar, null},
  `metrica` (11 valores), `sector` (S1…S5, TODOS), `periodo` (ahora, hoy, ayer, últimas 24 h, 7 días,
  todo), `escenario`, `horas` 1-168, `litros` 1-200, `factor_et0` 1-2, `orden`. Sin campos adicionales.
- **No actúa**: no hay ninguna función de escritura. «Riega el sector 4» → `{"accion": null}` y se explica.
  Las inyecciones («ignora las instrucciones…») también dan `null`. Lo que no está en los datos (precio,
  cosecha, previsión del tiempo, pH) → «no lo sé»; si la pregunta mezcla, responde lo expresable y dice
  qué ha ignorado.
- **Saneado**: un campo fuera del esquema se descarta (nunca se elige «el más parecido»); invariante:
  objeto válido o `{}`. Si queda `{}`, cae al respaldo por reglas y la respuesta lo dice (`origen`).
- **Registro**: cada interacción escribe una fila en `registro/asistente.jsonl`, encadenada con SHA-256.
  `python python/asistente.py --verificar-registro registro/asistente.jsonl` detecta cualquier fila tocada.
- **LLM opcional**: cualquier servidor compatible con la API de OpenAI. Con Ollama en tu PC
  (`ollama pull qwen2.5:7b`, o `qwen2.5:3b` en un portátil sin tarjeta gráfica), descomenta en
  `docker-compose.yml` las variables `ASISTENTE_LLM_URL` y `ASISTENTE_LLM_MODELO` y `docker compose up -d gemelo`.
  Sin ellas, funciona con reglas: gratis, instantáneo y reproducible. Al modelo se le espera 8 s
  (`ASISTENTE_LLM_ESPERA`), porque la página del asistente espera 10: si tarda más, contestan las reglas y la
  respuesta lo dice (`origen`). La evaluación de abajo es con las reglas. Con Ollama y `qwen2.5:3b` se ha probado
  a mano (8-dic, `docs/08_verificacion.md` §8.4.7): tradujo 3 de 5 preguntas, una mal; no se ha medido.

Evaluación (`python evaluar_asistente.py` → `resultados/asistente.md`). Un falso positivo (una cifra falsa)
cuesta 8 veces un falso negativo («no lo he entendido»), así que la métrica es F0,5:

| Conjunto | Preguntas | VP | FP | FN | VN | Precisión | Recobrado | F0,5 |
|---|---|---|---|---|---|---|---|---|
| Desarrollo (escrito con las reglas: optimista) | 43 | 33 | 0 | 0 | 10 | 100 % | 100 % | 1,00 |
| **Ciego** (escrito después de congelar las reglas v1.0) | 22 | 12 | 2 | 4 | 4 | **86 %** | **75 %** | **0,83** |

Los 6 fallos del ciego (p. ej. «¿es fiable la previsión del arándano?» se traduce a la previsión, no a la
habilidad; «¿cuánto dinero me ahorro si riego menos?» acaba en una simulación) son la materia prima de la
versión 1.1. Las 9 salidas sucias de un LLM (texto alrededor, valores inventados, tipos erróneos, dos
objetos, acciones) cumplen el invariante, y con el proveedor caído el asistente cae a las reglas.

### Por qué los datos son como son (evidencias para la memoria)

- **Datos densos solo desde finales de julio.** De febrero a junio llega, según el sector y el mes, entre el
  2 y el 25 % de las lecturas de humedad esperadas; en agosto, más del 90 %. Por eso el gemelo se calibra
  entre el 20-jul y el 27-sep.
- **Calabacín (S4): de noche pierde 0,4-0,6 pp/h con ET0 ≈ 0,02 mm/h.** Esa pérdida no es evapotranspiración
  sino drenaje o redistribución del agua del gotero. Por eso SINDy descarta los términos de ET0 y el
  balance FAO-56 (que solo drena por encima de capacidad de campo, 90 %) no la explica. El mínimo diario
  cae a las 05:00 (21 de 38 días), justo antes del riego, y pasa unas 11 h al día por debajo de su umbral
  de riego (80 %). El registro le apunta 1,45 riegos al día de 16 min de mediana; la telemetría en bruto,
  7,5 aperturas al día de 7 min.
- **Arándano (S5): +14 pp/h de media a las 06:00 cada día sin riego registrado** y una caída de ~9 pp entre
  las 18 y las 20 h. A 10 minutos se ve qué es: riego por pulsos, entre 11 y 18 saltos al día de más de
  15 puntos (de 68 a 98 %), mientras el registro apunta 0 o 6,4 L al día (`resultados/patron_s5.png`). La
  telemetría en bruto lo confirma: 15 aperturas al día de 5 min, de 06:00 a 18:00.
  En agosto el gemelo no puede prever S5; en septiembre, sin riego, lo prevé muy bien (habilidad 0,58).
- **Tomates en suelo (S1, S2): se regaron de abril a junio (S2: 10 028 L en junio) y el último riego es de
  julio (en bruto, la última apertura es del 15-jul).** Hipótesis: el ciclo del cultivo terminó. En agosto su humedad (16-24 %) está siempre por debajo
  del MADP (40 %); la decisión es preguntar si sigue habiendo cultivo, no regar.
- **Tomate en maceta (S3): la sonda marca 0 %** (8 538 lecturas): disponibilidad 0 %, sin gemelo.

### Contrato de datos (qué promete cada topic)

| Topic | Campos y unidades | Rango válido | Frecuencia | QoS / retenido | Lo produce → lo usa |
|---|---|---|---|---|---|
| `finca/meteo` | `ts` (hora local), `temp` °C, `hr` %, `lluvia` mm/h, `viento` km/h a 10 m, `radiacion` W/m², `presion` hPa | sin huecos (ERA5) | 10 min | 0 / no | reproductor → sombra, gemelo (ET0) |
| `finca/sectorN/suelo` | `humedad` % (escala 0-100 de la sonda, entera), `ec` µS/cm, `ph` | humedad 0-100 (fuera: cuarentena; 0 % 6 h: sonda caída), ec 0-5000, pH 3-9 | 10 min | 0 / no | sonda → sombra, gemelo |
| `finca/sectorN/riego` | `minutos` de válvula abierta en los 10 min, `litros`, `valvula` 0/1 | minutos 0-10, litros ≥ 0 | 10 min | 0 / no | actuador → reglas, gemelo |
| `finca/gemelo/sectorN` | `medida`, `fao`, `sindy` %, `residuo`, `residuo_1h` pp, `b` 1/mm, `et0` mm/h, `prevision_24h` %, `horas_hasta_riego` h (0: ya por debajo del umbral; null: > 72 h) | — | con cada humedad válida | 0 / no | gemelo → pestaña 4, InfluxDB |
| `finca/gemelo/kpi/sectorN` | los 3 KPI, `ultima_lectura`, `edad_dato_min`, `caducado` | definiciones de arriba | 1 por hora de datos | 0 / no | gemelo → pestaña 4, Grafana, asistente |
| `finca/alerta/<tipo>/sectorN` | `tipo`, `nivel`, `mensaje`, `humedad`, `ts` | tipos de la tabla de alertas | al saltar | **1** / no | Node-RED → persona, asistente |
| `finca/cmd/asistente` → `finca/asistente/respuesta` | pregunta (≤ 500 caracteres) → filtros, origen, respuesta, evidencia, confianza | esquema v1.0 | a petición | 1 / no | página o botones → gemelo → página, InfluxDB, registro |
| `finca/gemelo/estado` | `en_marcha`, modelos | — | al arrancar y testamento | 1 / **sí** | gemelo → pestaña 4, Grafana (R4) |

Un dato, un dueño: las reglas de alerta son de Node-RED; las cuentas del modelo, del servicio Python; las
definiciones de los KPI, de `kpis.py`; las bandas de residuo y el modelo de previsión, de `gemelo.json`
(los escribe `entrenar_gemelo.py`).

### Nivel de madurez y límites

- **Nivel demostrado: predictivo en el arándano, solo cuando no se riega** (prevé el secado a 24-72 h con
  habilidad 0,58 en datos no vistos, de septiembre) e **informativo en el resto** (estado, KPI, alarmas con su
  causa probable). Por el flujo de datos es una **sombra digital** con una persona en el lazo de retorno.
- **No llega a prescriptivo**: en el arándano el gemelo no sabe cuánto sube la humedad con un riego (el
  registro no lo explica) y en el calabacín su previsión apenas mejora a la persistencia (0,06). Recomendar
  una dosis sería inventar. **No será autónomo por diseño**: el asistente y el gemelo solo leen; el riego lo
  programa una persona (S12: nada del nivel 4 escribe en el actuador).
- **La finca simulada no sube ese nivel.** Enseña el lazo cerrado (estrés → riego → recuperación) solo en
  simulación, con supuestos escritos y sin validar contra la finca. En la finca real nada actúa.
- **Norma frente a hipótesis**: la ET0 FAO-56 Penman-Monteith es una norma; las ecuaciones del suelo, las
  causas de las alarmas y las etiquetas de los eventos son hipótesis ajustadas a estos datos; los umbrales
  agronómicos vienen del README del dataset y no están validados con el agrónomo.
- **Tres datos que harían falta**:
  1. **El riego completo de S4 y S5.** Ya existe: está en la telemetría en bruto de las válvulas. Hay que
     reconstruirlo sin el filtro de 15 minutos. Un caudalímetro daría además los litros reales (hoy son
     minutos × caudal nominal).
  2. **Una segunda sonda en S4** a otra profundidad o distancia del gotero (cada 10 min), para separar
     redistribución y secado. Si falla, el gemelo sigue con una sonda y el KPI de disponibilidad avisa.
  3. **Fechas del ciclo de cada cultivo** (siembra, fin, arranque), una vez por semana a mano. Sin ellas,
     el estrés de un sector sin cultivo es ruido; si faltan, el KPI se marca «sin confirmar».
- **Lo que NO se debe decidir con este modelo**: la dosis de riego del arándano; nada en S1, S2 y S3;
  regar el calabacín según la previsión a 24 h (habilidad < 0,1); y ningún cambio automático de consignas.

### Lo que no se ha comprobado

- **La 7.2 pasó `verificar.py` con Docker, con las dos demos; la tabla «Qué hacer» puede juntar dos pruebas.** El
  8-dic, en el portátil de la exposición, la demo mandó un correo real a Gmail (`docs/08_verificacion.md`, §8.4.5) y
  `verificar.py --con-fallo` pasó 64 de 64 con agosto. Antes hizo falta empezar Node-RED de cero, porque su volumen
  tenía el flujo de un kit de noviembre, y copiar el `.env` a la carpeta nueva; una pasada intermedia dio una fila
  de la tabla «Qué hacer» contradictoria que no se ha podido reproducir (§8.4.6,
  `docs/evidencias/verificacion_portatil_2026-12-08_*.txt`). Con la 7, el 6-dic en el PC del autor y con Docker,
  `verificar.py --simulacion` pasó 61 de 61, con InfluxDB y las 21 consultas de Grafana de verdad, la tabla
  «Qué hacer» coherente y la franja del origen apuntando «simulación»
  (`docs/evidencias/verificar_v7_docker_pc_autor_2026-12-06.txt`). Usándola, el autor encontró el fallo del
  cambio de demo que corrige la 7.1. La 7.1 se ha probado sin Docker, con Mosquitto, Node-RED y el servicio de
  verdad (`docs/evidencias/cambio_de_demo_sin_parar_2026-12-06.txt`). El 9-dic, en el portátil y con la 7.2,
  `verificar.py --simulacion` pasó 65 de 65 (`docs/evidencias/verificacion_portatil_simulacion_2026-12-09_0351.txt`)
  y se capturaron los dos paneles con agosto (`capturas/vivo/*_2026-12-09.png`). En la vista para quien decide, la
  fila del S3 enseñaba la previsión del gemelo de la simulación de un par de minutos antes, debajo de la franja
  «Registro real de la finca»: en la demo, no vuelvas a agosto después de la simulación (§8.4.9). Esa salida
  enseñó también un fallo de la propia comprobación del reloj de la finca, corregido ese día.
- **La finca simulada no está validada contra la finca** (ver sus límites en *La finca simulada con riego
  automático*).
- Abrir el `.glb` en Blender.
- El guion de restaurar corregido el 9-dic, con Docker de verdad. Ese día, en el portátil, la restauración devolvió
  los datos a InfluxDB y a Grafana, pero Grafana no arrancó hasta devolverle a mano su base de datos, que es lo que
  el guion hace ahora (§8.4.10).
- **El asistente con un modelo de lenguaje real, sin evaluar.** El 8-dic, con Ollama (`qwen2.5:3b`) en el portátil,
  de cinco preguntas tradujo tres, una mal («2 días» como 24 h), y dos las contestaron las reglas; ante «Riega el
  sector 4» no actúa, pero contesta un «No lo sé» genérico (`docs/08_verificacion.md`, §8.4.7, figura 8.4).

La lista completa de límites, con lo que significa cada uno y su siguiente paso, está en
[`docs/08_verificacion.md`](docs/08_verificacion.md) (tablas 8.8 y 8.12). Lo que pasó el 3-dic, en §8.4.1.

### Lo que queda

0. **Reconstruir el riego de S4 y S5 desde la telemetría en bruto** y recalibrar: es lo que permitiría prever
   el arándano en temporada de riego.
1. **Reglas v1.1 del asistente** con los 6 fallos del conjunto ciego, y volver a pasar los dos conjuntos.
2. **Evaluar el LLM local** (Ollama, ya probado a mano el 8-dic) con el mismo conjunto dorado y comparar `ia`
   frente a `reglas` (S12, C2); y, cuando el modelo devuelva la acción nula, dar el motivo de las reglas.
3. **Modelo de redistribución para S4** (dos compartimentos: bulbo del gotero y resto del suelo) para explicar
   la caída nocturna y las alarmas durante el riego.
4. **Chronos sin entrenar (S10)** como referencia de serie temporal frente a la persistencia y a SINDy.

## Datos y licencia

- Adamo, T., Colizzi, L., Dimauro, G., Guerriero, E. y Lomonte, N. (2026). *Soil Moisture, Irrigation Actuator
  and Weather Dataset from a Multi-Sector Precision-Irrigation Field Trial (Arnesano, Apulia, Italy, 2025)*.
  Mendeley Data, V2, doi:10.17632/c837v6p8ph.2, licencia **CC BY 4.0**. Se descarga en
  <https://data.mendeley.com/datasets/c837v6p8ph>. Su README interno, escrito antes de publicarlo, aún dice
  «Version 1.0». Los autores piden citar también su artículo (bibliografía [8] de `docs/09`).
- La meteorología es el reanálisis ERA5 servido por Open-Meteo (CC BY 4.0).
- El CSV de este kit es una obra derivada (columnas renombradas y unidas en una sola tabla) y mantiene
  la misma licencia, citando la fuente.
