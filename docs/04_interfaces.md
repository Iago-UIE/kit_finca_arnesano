# 4. Interfaces y calidad del dato

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A4 · Especificación de interfaces y catálogo de tags | 1.3 | 8-dic-2026 | Iago Casalderrey Casalderrey |

## 4.1 Sistemas externos y su conector

*Tabla 4.1. Sistemas externos, sentido del dato y conector. Fuente: elaboración propia.*

| ID | Sistema externo | Qué da o qué recibe | Sentido | Conector |
|---|---|---|---|---|
| INT-01 | Plataforma IoT del ensayo de Arnesano (sondas, válvulas, clima del invernadero) | Lecturas de suelo, estado de las válvulas, clima interior y exterior | Entra | Reproductor (Node-RED, pestaña 1) → MQTT |
| INT-02 | Servicio meteorológico Open-Meteo (reanálisis ERA5) | Temperatura, humedad, lluvia, viento, radiación y presión | Entra | El mismo reproductor: el dataset ya trae el tiempo unido a cada fila |
| INT-03 | Usuarios (navegador) | Paneles, maqueta 3D, avisos y asistente | Sale | Grafana (3000), maqueta (WebSocket 9001), página del asistente (1880) |
| INT-04 | Modelo de lenguaje, opcional | Recibe una pregunta y devuelve filtros en JSON | Sale y entra | `asistente.py`, API compatible con OpenAI. Apagado por defecto |
| INT-05 | Servidor de correo (Gmail por defecto), desde la versión 7.2 | Recibe un correo por cada avería que hay que ir a arreglar | Sale | Servicio de avisos (`avisos_correo.py`) por SMTP con TLS. Ficha en §4.9 |

## 4.2 Fichas de interfaz

*Tabla 4.2. Ficha de la interfaz INT-01, plataforma IoT del ensayo. Fuente: README del dataset [8] y elaboración
propia.*

| Campo | Valor |
|---|---|
| Sistema y propietario | Plataforma IoT de la finca experimental de Arnesano (Lecce, Italia). Sin acceso en directo: se usa su exportación publicada [8] |
| Protocolo hacia el gemelo | MQTT 3.1.1 [14] sobre TCP (puerto 1883) y sobre WebSocket (9001) |
| Formato | JSON en UTF-8, un mensaje por equipo y lectura |
| Frecuencia | Una lectura cada 10 min (rejilla de la capa procesada). En bruto, la plataforma registra por eventos o por minutos |
| Identificadores | Los del dataset (`SUT0000n`, `SNPK0000n`, `AIRR0000n`, `STI`, `SUI`, `STE`, `SUE`), que la maqueta conserva. En MQTT, el sector va en el tema: `finca/sectorN/…` |
| Marca de tiempo | `ts`, puesta en origen: es la hora de la medida en el registro. Hora local de Italia sin zona (§4.5) |
| Calidad | El conector no limpia nada: publica huecos, picos y códigos de error tal como vienen. La validación es posterior (§4.5) |
| Acceso al histórico | El CSV del kit (`datos/finca_arnesano_10min.csv`), las capas en bruto y procesada del dataset e InfluxDB (§4.6) |
| Seguridad | Laboratorio: sin usuario. Diseño para producción en §4.7 |
| Si se desconecta | §4.8: aviso `sin_datos` a los 130 min de silencio de una sonda; `red_caida` si callan tres o más |
| Qué cambiaría con la plataforma real | Solo el conector: un cliente que traduzca los mensajes de la plataforma a estos temas |

Las demás interfaces tienen ficha con los mismos campos. La guía pide una especificación por sistema externo
[22]: la de INT-05 está en §4.9 (tabla 4.12).

*Tabla 4.3. Fichas de las interfaces INT-02 a INT-04, con los mismos campos que la de INT-01. Fuente:
elaboración propia; `python/asistente.py` y §8.4.7 para INT-04.*

| Campo | INT-02 · Meteorología | INT-03 · Usuarios (navegador) | INT-04 · Modelo de lenguaje (opcional) |
|---|---|---|---|
| Sistema y propietario | Open-Meteo, reanálisis ERA5 de la celda de la finca [12]. No se consulta en directo: el dataset ya trae el tiempo unido a cada fila | Los navegadores de los usuarios del gemelo (tabla 1.1) | Cualquier modelo con una API compatible con OpenAI. Probado con Ollama (`qwen2.5:3b`) en el portátil del autor (§8.4.7). Apagado por defecto |
| Protocolo hacia el gemelo | El de INT-01: lo publica el reproductor en MQTT, tema `finca/meteo` | HTTP: Grafana (3000), página del asistente (1880) y página de avisos (8090); la maqueta 3D, MQTT sobre WebSocket (9001) | HTTP, desde `asistente.py` |
| Formato | JSON, un mensaje por fila con las seis variables (§4.4) | Paneles y páginas web; la maqueta recibe los mismos JSON de MQTT | JSON: sale la pregunta con el esquema de salida y la fecha; vuelven unos filtros en JSON |
| Frecuencia | Cada 10 min, sin huecos | Al ritmo de los mensajes | A petición: una llamada por pregunta |
| Identificadores | Tema `finca/meteo` y nombre de cada variable (tabla 4.5) | Los sectores (S1 a S5) y los elementos de la maqueta (tabla 5.1) | El `id` de cada pregunta (`finca/cmd/asistente`) |
| Marca de tiempo | `ts` de la fila del registro | La hora de la finca junto a la del aviso | La de la pregunta, en el registro encadenado |
| Calidad | Sin validación: es reanálisis. Describe la celda de ERA5 que contiene la finca, no la finca: vale para la ET0, que varía poco en pocos kilómetros, y no para la lluvia de una tormenta local | Cada dato enseña su estado: «Sin datos», «caducado» o «Simulación» | La respuesta se comprueba contra el esquema; si no lo cumple, responden las reglas (PRU-12) |
| Acceso al histórico | El CSV del kit e InfluxDB (medida `meteo`) | Grafana, sobre InfluxDB | El registro encadenado de preguntas y respuestas (`registro/asistente.jsonl`) |
| Seguridad | La de MQTT en el laboratorio (§4.7) | Laboratorio: sin usuarios propios. Roles previstos en §4.7, sin implementar | No recibe ningún dato de la finca (PRU-24). La clave, si la hay, va en una variable de entorno, fuera del repositorio |
| Si se desconecta | Llega en la misma fila que el resto: si se para el reproductor, avisan los detectores de §4.8. No tiene aviso propio | La maqueta reintenta cada 3 s (PRU-16); Grafana sigue enseñando lo guardado | Si no contesta en 8 s (`ASISTENTE_LLM_ESPERA`), responden las reglas y la respuesta lo dice. La página espera 10 s, así que siempre llega una respuesta |
| Qué cambiaría con el sistema real | Un conector que consulte la API de Open-Meteo y publique en `finca/meteo` | Un único punto de acceso, con usuarios y roles (§4.7) | Nada en el gemelo: otro servicio compatible, cambiando dos variables de entorno |

**INT-05, correo (versión 7.2).** Tiene ficha propia en §4.9 (tabla 4.12). Comprobado con Gmail de verdad el
8-dic-2026 (§8.4.5, figura 8.3).

## 4.3 Catálogo de tags

Cada tag tiene su ficha, con los campos de la plantilla de la guía (su tabla 10.2) [22]. El nombre sigue la
nomenclatura de la guía, `EQUIPO.magnitud`, con el identificador del elemento de la maqueta (tabla 5.1). En el
sistema, el tag viaja como tema MQTT más el campo del mensaje, y ese es el segundo nombre de cada ficha. *n* es el
número de sector, de 1 a 5. Todos los mensajes llevan además `ts`, la hora de la medida. Ningún tag se escribe en
la finca: la lista blanca de escritura está vacía, porque el gemelo es una sombra digital (§1.7).

*Tabla 4.4. Fichas de tag de la sonda y la válvula de cada sector. Fuente: README y diccionario de datos del
dataset [8]; función «Validar sonda» del flujo de Node-RED.*

| Campo | `SUT0000n.humedad` | `SNPK0000n.ec` | `SNPK0000n.ph` | `AIRR0000n.minutos` | `AIRR0000n.litros` | `AIRR0000n.valvula` |
|---|---|---|---|---|---|---|
| Tema · campo en MQTT | `finca/sectorN/suelo` · `humedad` | `finca/sectorN/suelo` · `ec` | `finca/sectorN/suelo` · `ph` | `finca/sectorN/riego` · `minutos` | `finca/sectorN/riego` · `litros` | `finca/sectorN/riego` · `valvula` |
| Elemento de la maqueta | `sectorN` › `SUT0000n` | `sectorN` › `SUT0000n` (la misma sonda mide conductividad y pH) | `sectorN` › `SUT0000n` | `sectorN` › `AIRR0000n` | `sectorN` › `AIRR0000n` | `sectorN` › `AIRR0000n` |
| Tipo y unidad | FLOAT · % (escala de la sonda) | FLOAT · µS/cm | FLOAT · sin unidad | INTEGER · min | FLOAT · L | BIT |
| Rango físico | 0 a 100 | 0 a 5000 | 3 a 9 | 0 a 10 en cada tramo de 10 min | ≥ 0 | 0 o 1 |
| Origen | Columna `sN_humedad` del CSV del kit, que sale de `SUT0000n` del dataset (INT-01) | `sN_ec`, de `SNPK0000n_CE` | `sN_ph`, de `SNPK0000n_PH` | `sN_riego_min`, de `AIRR0000n` | `sN_litros`: minutos × caudal nominal, calculado al hacer el CSV. No hay caudalímetro | La calcula el reproductor: 1 si los minutos son más de 0 |
| Periodo / disparo | 10 min, una fila del registro | 10 min | 10 min | 10 min | 10 min | 10 min |
| Sentido | Lectura | Lectura | Lectura | Lectura | Lectura | Lectura |
| Calidad (Q) y coherencia (K) | K: fuera de 0-100, cuarentena `humedad_fuera_de_rango`; 0 % durante 6 h, `sonda_caida`; el mismo valor 48 h, `sonda_congelada`; un salto suelto de más de 15 pp, `pico`. Q: más de 120 min sin una humedad válida, `sin_datos` (`red_caida` si callan tres sectores o más); el dato caduca a los 30 min | K: fuera de 0-5000, cuarentena `codigo_error_ec`. Q: la del mensaje de suelo | K: fuera de 3-9, cuarentena `ph_imposible`. Q: la del mensaje de suelo | Sin regla de K. Q: la de la fila | Sin regla de K. Q: la de la fila | Sin regla de K. Q: la de la fila |
| Servicios que la usan | Estado agronómico, reglas y vigilante, gemelo (M2, M3 y M4), KPI, paneles, maqueta, asistente y avisos por correo | Se guarda en `crudo` y `suelo`; ningún modelo ni panel la usa | Lo mismo que la conductividad | Se guarda en `riego` | El gemelo (M2) y la vista para quien decide | Las reglas (`regar` con la válvula cerrada, riego sin efecto) y la maqueta |

*Tabla 4.5. Fichas de tag del tiempo y del invernadero. Fuente: README del dataset [8] y flujo de Node-RED.*

| Campo | Tiempo: `ERA5.temp`, `.hr`, `.lluvia`, `.viento`, `.radiacion`, `.presion` | Invernadero: `STI00001.temp_int`, `SUI00001.hr_int`, `STE00001.temp_ext`, `SUE00001.hr_ext` |
|---|---|---|
| Tema · campo en MQTT | `finca/meteo` · `temp`, `hr`, `lluvia`, `viento`, `radiacion`, `presion` | `finca/invernadero` · `temp_int`, `hr_int`, `temp_ext`, `hr_ext` |
| Elemento de la maqueta | `finca_arnesano`: el tiempo es el de toda la finca | No está en la maqueta: el invernadero no se dibuja |
| Tipo y unidad | FLOAT · temperatura del aire a 2 m (°C), humedad relativa (%), lluvia (mm/h), viento a 10 m (km/h), radiación solar de onda corta (W/m²), presión (hPa) | FLOAT · °C y % |
| Rango físico | No se valida: es reanálisis, sin huecos | No se valida |
| Origen | Open-Meteo, reanálisis ERA5 (INT-02), que el dataset trae unido a cada fila: columnas `temp` a `presion` del CSV | Sensores del invernadero del dataset (INT-01): columnas `temp_int` a `hr_ext` del CSV |
| Periodo / disparo | 10 min | 10 min: dentro, desde el 21-jul; fuera, con huecos. Solo se publica si llega alguno |
| Sentido | Lectura | Lectura |
| Calidad (Q) y coherencia (K) | Sin regla propia: ni Q ni K | Sin regla propia |
| Servicios que la usan | El gemelo: la ET0 (M1), que entra en M2 y M3; la lluvia entra además en M2 | Se guarda en `invernadero`; ningún modelo ni panel la usa |

Las señales que calcula el gemelo no entran por el conector: las publica él y ninguna se escribe en la finca. Su
calidad la llevan los campos `valida`, `pico` y `caducado`.

*Tabla 4.6. Señales calculadas por el gemelo. Fuente: elaboración propia.*

| Tag (tema · campo) | Qué es | Unidad | Frecuencia | Lo produce |
|---|---|---|---|---|
| `finca/sectorN/estado` · `clase`, `etiqueta` | Estado agronómico: 0 Peligro, 1 Estrés, 2 Óptimo, 3 Exceso, 4 Saturación | — | Con cada humedad válida. Retenido | Sombra digital |
| `finca/gemelo/sectorN` · `fao`, `sindy` | Humedad que esperaba cada modelo para esta lectura | % | Con cada humedad válida de S1, S2, S4 y S5 | Servicio del gemelo |
| … · `residuo`, `residuo_1h` | Medida menos esperada, a 10 min y a 1 h | pp | Igual | Servicio del gemelo |
| … · `umbral_residuo`, `umbral_residuo_1h` | Banda de cada residuo | pp | Igual | `gemelo.json` |
| … · `prevision_24h` | Humedad prevista dentro de 24 h si no se riega | % | Igual | Servicio del gemelo |
| … · `horas_hasta_riego` | Horas hasta quedar **por debajo** del umbral de riego si no se riega. 0: ya está por debajo; justo en el umbral, todavía no. Nulo: más de 72 h | h | Igual | Servicio del gemelo |
| … · `b`, `et0` | Coeficiente recalibrado y ET0 del momento | 1/mm, mm/h | Igual | Servicio del gemelo |
| … · `pico`, `valida` | Marcas de calidad: salto suelto de más de 15 pp; lectura válida | sí o no | Igual | Servicio del gemelo |
| `finca/gemelo/kpi/sectorN` · `horas_estres_24h`, `disponibilidad_24h`, `habilidad_7d` | Los tres KPI (definición en §6.7) | h, %, — | Una vez por hora de datos | Servicio del gemelo |
| … · `ultima_lectura`, `edad_dato_min`, `edad_max_min`, `caducado` | Frescura: hora del último dato, su edad, la edad admisible (30 min) y si ha caducado | hora, min, min, sí o no | Igual | Servicio del gemelo |
| `finca/alerta/<tipo>/<sector>` · `tipo`, `nivel`, `mensaje`, `humedad` | Aviso (14 tipos; tabla 8.5) | — | Al saltar. QoS 1 | Node-RED |
| `finca/gemelo/estado` · `en_marcha` | Servicio del gemelo en marcha. `false` es su testamento | sí o no | Al arrancar y al caer. Retenido, QoS 1 | Servicio y broker |
| … · `origen`, `finca`, `version` | Con qué finca trabaja el gemelo (registro real o simulada) y de qué versión del kit es | — | Al arrancar y cada vez que cambia el origen | Servicio del gemelo |
| `finca/origen` · `origen`, `simulacion`, `nombre`, `desde`, `hasta` | **Procedencia** de lo que se reproduce: `registro` (la finca) o `simulacion` (la finca simulada, §6.11) | — | Al arrancar cada reproducción. Retenido, QoS 1 | Node-RED (reproductor) |
| `finca/aviso/correo` · `tipo`, `sector`, `asunto`, `estado`, `detalle` | Cada correo de avería y si ha salido (`enviado`, `error`, `sin_configurar`, `limite`) | — | Al decidir el correo y al saber si ha salido. QoS 1 | Servicio de avisos (7.2) |
| `finca/aviso/estado` · `en_marcha`, `correo_configurado`, `para`, `max_hora` | Servicio de avisos en marcha; la dirección va tapada (`a***@gmail.com`). `false` es su testamento | — | Al arrancar y al caer. Retenido, QoS 1 | Servicio de avisos (7.2) |

## 4.4 Mensajes, con ejemplos

Los ejemplos son mensajes reales, capturados del broker el 3-dic-2026 durante la reproducción de agosto.

```
finca/sector4/suelo          {"ts": "2025-08-13 07:00:00", "humedad": 78, "ec": 196, "ph": 7}
finca/sector4/riego          {"ts": "2025-08-13 07:00:00", "minutos": 6, "litros": 6.6, "valvula": 1}
finca/meteo                  {"ts": "2025-08-13 07:00:00", "temp": 25.77, "hr": 70.25, "lluvia": 0, "viento": 13.04,
                              "radiacion": 30.25, "presion": 1010.23}
finca/sector4/estado         {"ts": "2025-08-13 07:00:00", "sector": "sector4", "cultivo": "calabacín", "humedad": 78,
                              "clase": 1, "etiqueta": "Estrés"}
finca/gemelo/sector4         {"ts": "2025-08-13 07:00:00", "sector": "sector4", "medida": 78.0, "fao": 75.79,
                              "sindy": 75.43, "residuo": 2.21, "residuo_1h": 1.21, "umbral_residuo": 2.0,
                              "umbral_residuo_1h": 4.5, "pico": false, "b": 0.01297, "et0": 0.087, "prevision_24h": 72.2,
                              "horas_hasta_riego": 0, "umbral_riego": 80, "modelo_prevision": "fao_rls", "valida": true}
finca/alerta/regar/sector4   {"ts": "2025-08-13 20:30:00", "sector": "sector4", "cultivo": "calabacín", "humedad": 79,
                              "tipo": "regar", "nivel": "decision", "mensaje": "Regar: humedad 79 % por debajo del
                              umbral de riego (80 %) y la válvula está cerrada"}
finca/cmd/gemelo             {"sector": 4, "escenario": "sin_riego", "horas": 72}
finca/gemelo/escenario/sector4  {"ts": "2025-07-26 11:40:00", "escenario": "sin_riego", "humedad_ahora": 81.0,
                              "humedad_24h": 77.7, "horas_hasta_umbral_riego": 9, "resumen": "calabacín (4): 81 % ahora,
                              78 % en 24 h. Umbral de riego en 9 h, estrés en 9 h, marchitez no en 72 h."}
finca/cmd/asistente          {"id": "web-mx7a1xqd-tarqw", "pregunta": "¿Cuándo tengo que regar el arándano?"}
finca/asistente/respuesta    {"id": "web-mx7a1xqd-tarqw", "origen": "reglas", "confianza": "baja", "respuesta": "Cuándo
                              toca regar: S5 arándano: llegaría al umbral de riego (50 %) en 6 h […] Es una
                              recomendación: el riego lo decide y lo programa una persona.", "evidencia": {…},
                              "actua_sobre_la_finca": false, "registro_n": 1}
finca/gemelo/estado          {"en_marcha": true, "creado": "2026-11-22 20:55", "sectores": {…}}
```

Y estos, del 4-dic-2026, con la finca simulada en marcha (versión 7). El aviso `regar` salta a las 06:20, con la
tercera lectura por debajo del umbral; la válvula no se abre hasta las 07:10, porque el riego automático de la
simulación se enciende a las 07:00:

```
finca/origen                 {"origen": "simulacion", "simulacion": true, "nombre": "Finca simulada con riego
                              automático", "desde": "2025-07-25 06:00:00", "hasta": "2025-09-01 00:00:00",
                              "ts": "2026-12-04T05:22:51.917Z"}
finca/gemelo/estado          {"en_marcha": true, "version": "7", "origen": "simulacion", "finca": "Finca simulada
                              con riego automático", "creado": "2026-12-04 05:20", "sectores": {…}}
finca/alerta/regar/sector1   {"ts": "2025-07-25 06:20:00", "sector": "sector1", "cultivo": "tomate (suelo)",
                              "humedad": 24.2, "tipo": "regar", "nivel": "decision", "mensaje": "Regar: humedad
                              24.2 % por debajo del umbral de riego (40 %) y la válvula está cerrada"}
finca/sector1/riego          {"ts": "2025-07-25 07:10:00", "minutos": 10, "litros": 11, "valvula": 1}
```

## 4.5 Valor, calidad, coherencia y marca de tiempo (V/Q/K)

La guía pide que cada tag lleve tres componentes y su marca de tiempo [22]: **V**, el valor; **Q**, la calidad
de la comunicación (si el camino de la sonda al gemelo está sano), y **K**, la coherencia del valor (si tiene
sentido físico). La tabla 4.7 dice cómo se decide cada uno aquí.

**Valor.** El número tal como lo da la sonda. No se redondea ni se suaviza.

**Marca de tiempo.** La pone el origen: `ts` es la hora de la medida en el registro, y viaja en todos los
mensajes. Las reglas, el vigilante, los modelos y los KPI usan esa hora, nunca la del ordenador. Por eso el
resultado es el mismo a velocidad real que acelerado, y un retraso de la red no cambia ninguna cuenta. InfluxDB
admite dos modos. En la temporada completa (`hora_original: true`) cada punto se guarda con su hora de origen,
pasada a UTC con la zona del contenedor (comprobado: 2025-02-09 00:00 local se escribe como 2025-02-08 23:00 UTC). En
la demo en vivo se guarda con la hora de llegada, porque de otro modo los datos caerían en 2025 y el panel de los
«últimos 30 minutos» saldría vacío; en ese modo la hora de origen se conserva en el propio dato (`ts_origen` en la
medida `crudo` y `ultima_lectura` en los KPI). Dos límites: la hora es la local de Italia y no lleva zona, tal
como viene en el dataset («naive timestamps, no DST correction»); y los relojes de las sondas no se pueden
comprobar, porque solo se dispone del registro.

**Procedencia.** Desde la versión 7 hay dos orígenes posibles, el registro real y la finca simulada, y el dato
tiene que decir cuál es el suyo. No viaja en cada mensaje: el reproductor lo anuncia una vez, retenido, en
`finca/origen`, y el fichero que lee lo decide ese origen y nada más. Quien se suscribe después lo recibe igual.
Node-RED lo guarda en la medida `origen`, el servicio del gemelo cambia de modelos y lo repite en su estado, y la
maqueta y los paneles lo rotulan (REQ-0039). Límite: en InfluxDB el origen queda apuntado en el tiempo, no en cada
punto (§3.8.1).

**Calidad (Q) y coherencia (K).** Una lectura cae en uno de cuatro casos.

*Tabla 4.7. Calidad y coherencia de una lectura: cómo se decide y qué se hace con ella. Fuente: elaboración
propia; la estructura V/Q/K es la de la guía [22].*

| Caso | Cuándo | Q (comunicación) | K (coherencia) | Qué se hace | Dónde queda |
|---|---|---|---|---|---|
| Buena | Llega y está dentro de su rango físico | Sana | Correcta | Se clasifica, llega a los modelos y cuenta para la disponibilidad | Medidas `crudo` y `suelo` |
| Mala | Fuera de rango (humedad de 104 %, código de error de la conductividad) | Sana | Fuera de rango o fallo de la sonda: `humedad_fuera_de_rango`, `codigo_error_ec`, `ph_imposible` | No se clasifica ni llega a los modelos. **No se borra**: se guarda con su valor y su motivo | `crudo` y `calidad` (con `motivo` y `valor`) |
| Dudosa | En rango, pero la sonda marca 0 % durante 6 h, repite el mismo valor 48 h o da un salto suelto de más de 15 pp | Sana | Fallo de la sonda (`sonda_caida`), sonda congelada (`sonda_congelada`) o pico (`pico`) | Aviso `sonda_caida` o `sonda_congelada`; el sector pasa a «revisar la sonda: no decidir con este dato»; el gemelo marca `pico` y no usa esa lectura para recalibrar | Medida `alerta`; campo `pico` del gemelo |
| Sin dato | Más de 120 min sin una humedad válida | Fallo: `sin_datos`, o `red_caida` si callan tres sectores o más | — | Aviso `sin_datos` (o `red_caida`); el valor mostrado se marca como caducado a los 30 min | Medida `alerta`; campos `edad_dato_min` y `caducado` |

En la demo de agosto hay 15 lecturas malas (14 de S5 y 1 de S4, con humedad por encima de 100 %). Siguen todas en
la base de datos. **Límite.** Q y K no viajan todavía como campos `q` y `k` de cada mensaje, como en el ejemplo de
la guía: se deducen en Node-RED y en el servicio del gemelo y quedan en las medidas `calidad`, `alerta` y
`gemelo`. Siguiente paso: añadirlos a cada mensaje validado, para que quien se suscriba no tenga que deducirlos.

## 4.6 Suscripción y acceso al histórico

**En directo.** Cualquier cliente MQTT se suscribe en `localhost:1883` (o por WebSocket en `ws://localhost:9001`)
a `finca/#`, o a una parte: `finca/+/suelo` (todas las sondas), `finca/alerta/#` (todos los avisos),
`finca/alerta/+/sector4` (los de un sector). Quien se conecta tarde recibe al momento los mensajes retenidos: el
último estado de cada sector y el del servicio del gemelo.

*Tabla 4.8. Garantía de entrega de cada tipo de mensaje. Fuente: flujo de Node-RED y servicio del gemelo;
comprobado en vivo el 3-dic-2026.*

| Mensajes | QoS al publicar | Quién se suscribe con QoS 1 | Si llega repetido |
|---|---|---|---|
| Lecturas, estado, salida del gemelo y KPI | 0: como mucho una vez | Nadie. Si se pierde una, llega otra en 10 min | No puede repetirse |
| Avisos | 1: al menos una vez | El servicio del gemelo. Node-RED los escribe en InfluxDB directamente, sin pasar por MQTT | El gemelo y la maqueta reconocen el duplicado por hora, sector y tipo (PRU-23) |
| Órdenes de escenario | 1 | El servicio del gemelo | Da la misma respuesta: un escenario no cambia nada (PRU-23) |
| Preguntas al asistente | 1, con identificador único | El servicio del gemelo | Devuelve la primera respuesta y no la apunta otra vez (PRU-23) |
| Respuestas y estado del servicio | 1 | Node-RED se suscribe con QoS 0 | Límite declarado: en ese tramo la entrega es «como mucho una vez» |
| Origen de los datos | 1, retenido | Node-RED (para guardarlo) y el servicio del gemelo | No pasa nada: el servicio solo cambia de modelos si el origen es distinto del que tenía |

En agosto entero se publicaron 269 avisos con QoS 1 y no llegó ninguno repetido. Los consumidores están
preparados igualmente, porque QoS 1 permite la repetición.

**Histórico.** InfluxDB, bucket `finca`, sin caducidad. Se consulta desde Grafana, desde el *Data Explorer* de
InfluxDB (puerto 8086) o por su API con el token. Ejemplo, la humedad de S4 de la última hora:

```flux
from(bucket: "finca") |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "suelo" and r._field == "humedad" and r.sector == "sector4")
```

*Tabla 4.9. Medidas de InfluxDB. Fuente: lo que Node-RED escribió el 3-dic-2026 (88 009 puntos en la
reproducción de agosto, sin conflictos de tipo).*

| Medida | Campos | Etiquetas | Puntos en agosto |
|---|---|---|---|
| `crudo` | `humedad`, `ec`, `ph` tal como llegan; `ts_origen` | `sector` | Uno por lectura de sonda (añadida después de la reproducción) |
| `suelo` | `humedad`, `ec`, `ph`, `clase` | `sector`, `cultivo` | 25 041 |
| `calidad` | `descartadas`, `valor` | `sector`, `motivo` | 15 |
| `riego` | `minutos`, `litros`, `valvula` | `sector`, `cultivo` | 27 360 |
| `meteo` | `temp`, `hr`, `lluvia`, `viento`, `radiacion`, `presion` | `fuente` | 5472 |
| `invernadero` | `temp_int`, `hr_int`, `temp_ext`, `hr_ext` | `ubicacion` | 5318 |
| `gemelo` | `medida`, `fao`, `sindy`, `residuo`, `residuo_1h`, bandas, `b`, `et0`, `prevision_24h`, `horas_hasta_riego`, `pico` | `sector`, `cultivo`, `modelo` | 19 977 |
| `kpi` | Los tres KPI y su estado, `humedad`, `edad_dato_min`, `caducado`, `ultima_lectura` | `sector`, `modelo` | 4555 |
| `alerta` | `mensaje`, `humedad` | `tipo`, `nivel`, `sector` | 269 |
| `escenario`, `asistente`, `servicio` | Resultado de cada escenario; pregunta y respuesta; `en_marcha` | Las suyas | A petición |
| `origen` (versión 7; no existía el 3-dic) | `simulacion` (0 = registro real, 1 = finca simulada), `nombre` | `origen` | Uno cada vez que arranca una reproducción |

## 4.7 Seguridad de la interfaz

**Estado actual (laboratorio).** El broker acepta conexiones sin usuario. El token de InfluxDB y las contraseñas
están en el repositorio. No hay cifrado. Es aceptable solo porque todo corre en un PC y los datos son públicos
(CC BY 4.0, sin datos personales). **REQ-0033 no se cumple** y se declara así. La contraseña del correo (7.2) es la
excepción: va en el fichero `.env`, fuera del código y del repositorio (`.gitignore`), viaja cifrada (TLS), y la página de los correos y
MQTT solo enseñan la dirección tapada. La página solo se abre en el propio ordenador (`127.0.0.1:8090`).

*Tabla 4.10. Usuarios y permisos previstos para producción. Fuente: elaboración propia. Sin implementar.*

| Usuario del broker | Quién | Puede publicar | Puede leer |
|---|---|---|---|
| `pasarela` | El conector del campo | `finca/meteo`, `finca/invernadero`, `finca/+/suelo`, `finca/+/riego` | Nada |
| `borde` | Node-RED | `finca/+/estado`, `finca/alerta/#`, `finca/cmd/#` | `finca/#` |
| `gemelo` | Servicio de los modelos | `finca/gemelo/#`, `finca/asistente/respuesta` | `finca/#` |
| `visor` | Maqueta y paneles | Nada | `finca/#` |
| `avisos` | Servicio de avisos por correo (7.2) | `finca/aviso/#` | `finca/alerta/#`, `finca/gemelo/estado`, `finca/origen`, `finca/cmd/avisos` |

Pasos, por orden: (1) fichero de contraseñas y lista de permisos de Mosquitto con la tabla anterior; (2) el token
y las contraseñas, en variables de entorno fuera del repositorio; (3) TLS en los puertos 8883 y 9443 con
certificado del servidor; (4) un token de InfluxDB de solo escritura para Node-RED y otro de solo lectura para
Grafana. Nadie tiene permiso para publicar una orden a una válvula, porque ese tema no existe.

**Datos personales.** No hay: el dataset solo contiene medidas ambientales y telemetría de máquinas. Si el
sistema registrase quién riega o quién atiende un aviso, eso sería un tratamiento de datos personales y
necesitaría finalidad y base jurídica antes de añadirlo.

## 4.8 Comportamiento ante una desconexión

*Tabla 4.11. Qué pasa cuando falla cada pieza. Tiempos medidos el 3-dic-2026 con la demo a 200 ms por fila
(10 min de finca cada 0,2 s) sobre Mosquitto, Node-RED y el servicio del gemelo en marcha (§8.4).*

| Qué falla | Cómo se detecta | Tiempo medido | Qué ve el usuario | Al volver |
|---|---|---|---|---|
| Una sonda deja de enviar | Vigilante: más de 120 min de datos sin humedad válida | 2,6 s de demo (130 min de finca) | Aviso `sin_datos`; sector en gris en la maqueta; «revisar la sonda» en el panel | `datos_recuperados` en 0,2 s |
| La pasarela o la red (callan 3 sectores o más) | Vigilante | 2,6 s de demo | Un único aviso `red_caida`; luz roja en la antena; datos caducados | `red_recuperada` en 0,4 s. Si un sector sigue callado 30 min más, recibe su propio `sin_datos` |
| Una sonda se queda clavada | Regla: el mismo valor durante 48 h | 59 s de demo (288 lecturas) | Aviso `sonda_congelada`; etiqueta «Sonda congelada» | `sonda_recuperada` cuando el valor vuelve a cambiar (4,6 s en la prueba) |
| El servicio del gemelo se cae | Testamento MQTT | Menos de 0,1 s | «Gemelo caído» en el panel y en la maqueta; el asistente contesta que el servicio no responde, y no inventa | Vuelve a anunciarse en 0,1 s y publica en 0,4 s. Los KPI tardan una hora de datos |
| El broker se cae | Los clientes pierden la conexión | Inmediato | La maqueta dice «Sin conexión» y reintenta cada 3 s | Node-RED y el gemelo se reconectan solos en 5 s. **Las lecturas de ese rato se pierden** y el vigilante avisa del hueco |
| El modelo de lenguaje no contesta | Tiempo de espera de 8 s, menos que los 10 s que espera la página | PRU-24 | La respuesta sale con `origen: reglas` | Automático |
| InfluxDB o Grafana se caen | El nodo de Node-RED da error; el panel no carga | **Sin ejecutar aquí** | Los avisos siguen saliendo por MQTT; se pierde lo que no se escribió | Sin cola de reintento: límite declarado |

## 4.9 Ficha de la interfaz de correo (INT-05)

*Tabla 4.12. Ficha de la interfaz INT-05, servidor de correo. Fuente: `python/avisos_correo.py`, `.env.ejemplo` y
§8.4.5.*

| Campo | Valor |
|---|---|
| Sistema y propietario | El servidor de correo de la cuenta que se configura en `.env`; por defecto, Gmail (Google). Lo usa solo el servicio de avisos (contenedor `finca-avisos`) |
| Protocolo | SMTP con SSL/TLS en el puerto 465, o con STARTTLS en el 587, con la biblioteca estándar de Python (`smtplib`) |
| Autenticación | Usuario y contraseña de aplicación de la cuenta (Gmail exige la verificación en dos pasos). Van en `.env`, fuera del código y de git (`.gitignore`); nunca la contraseña normal de la cuenta |
| Qué se envía | Un correo de texto por avería. Asunto: «Gemelo del riego: <avería> en el sector N (cultivo)». Cuerpo: qué ha pasado, qué hacer, la hora de la finca (y si es la simulación) y la hora del aviso |
| Cuándo y cuánto | Sonda caída o congelada, sector sin datos, riego sin efecto y gemelo caído. Uno por avería hasta que se arregla, otra vez como mucho a las 12 h, y como mucho 2 por hora |
| Interfaz del servicio | MQTT: escucha `finca/alerta/#`, `finca/gemelo/estado`, `finca/origen` y `finca/cmd/avisos`; publica `finca/aviso/correo`, `finca/aviso/acceso` y `finca/aviso/estado` (retenido, con testamento). Web en `127.0.0.1:8090`: `GET /` (la página), `GET /correos` (la lista, en JSON), `POST /prueba` (un correo de prueba, uno por minuto) y `POST /vaciar` (vacía la lista) |
| Datos personales | Solo la dirección de destino, que pone quien lo instala. La página y los mensajes MQTT la enseñan tapada |
| Si falla | Sin red, con la cuenta mal o con el correo saliente bloqueado: ese correo queda con su estado y su motivo, la página lo dice y el resto del sistema sigue igual. Si se cae el gemelo, «Gemelo caído» sale igual, porque el servicio va aparte |
| Comprobado | Con un servidor de correo de prueba (7-dic: 15 pruebas y la demo, 2 correos en 92 s) y con Gmail de verdad (8-dic, portátil del autor, Docker: llegó «Sonda caída en el sector 3», figura 8.3) |
