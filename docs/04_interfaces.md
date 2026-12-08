# 4. Interfaces y calidad del dato

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A4 · Especificación de interfaces y catálogo de tags | 1.2 | 4-dic-2026 | Iago Casalderrey Casalderrey |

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

**INT-02, meteorología.** Las seis variables llegan en `finca/meteo` cada 10 min, sin huecos (son de reanálisis,
no de una estación). No miden la finca: describen la celda de ERA5 que la contiene. Es suficiente para la ET0,
que varía poco en pocos kilómetros, y no lo es para la lluvia de una tormenta local. **INT-04, modelo de
lenguaje.** Solo se le envía un texto fijo (el esquema de salida), la fecha y la pregunta del usuario. No recibe
ningún dato de la finca (PRU-24). Si no contesta en 8 s (`ASISTENTE_LLM_ESPERA`), responden las reglas y la respuesta lo indica: la página del
asistente espera 10 s, así que siempre llega una respuesta.
**INT-05, correo (versión 7.2).** Tiene ficha propia en §4.9 (tabla 4.10). Comprobado con Gmail de verdad el
8-dic-2026 (§8.4.5, figura 8.3).

## 4.3 Catálogo de tags

Un tag es un tema MQTT más el campo del mensaje. *n* es el número de sector, de 1 a 5.

*Tabla 4.3. Señales del campo (entran por el conector). Fuente: README y diccionario de datos del dataset [8];
rangos de validación de la sombra digital.*

| Tag (tema · campo) | Equipo | Magnitud | Unidad | Rango válido | Frecuencia | Si está fuera de rango |
|---|---|---|---|---|---|---|
| `finca/sectorN/suelo` · `humedad` | `SUT0000n` | Humedad del suelo, en la escala de la sonda | % (0-100) | 0 a 100 | 10 min | Cuarentena: `humedad_fuera_de_rango` |
| `finca/sectorN/suelo` · `ec` | `SNPK0000n_CE` | Conductividad eléctrica del suelo | µS/cm | 0 a 5000 | 10 min | Cuarentena: `codigo_error_ec` |
| `finca/sectorN/suelo` · `ph` | `SNPK0000n_PH` | pH del suelo | — | 3 a 9 | 10 min | Cuarentena: `ph_imposible` |
| `finca/sectorN/riego` · `minutos` | `AIRR0000n` | Minutos de válvula abierta en el tramo | min | 0 a 10 | 10 min | — |
| `finca/sectorN/riego` · `litros` | `AIRR0000n` | Agua aplicada = minutos × caudal nominal (calculada, no medida) | L | ≥ 0 | 10 min | — |
| `finca/sectorN/riego` · `valvula` | `AIRR0000n` | Válvula abierta en el tramo | 0 o 1 | 0 o 1 | 10 min | — |
| `finca/meteo` · `temp` | ERA5 | Temperatura del aire a 2 m | °C | — | 10 min | — |
| `finca/meteo` · `hr` | ERA5 | Humedad relativa | % | — | 10 min | — |
| `finca/meteo` · `lluvia` | ERA5 | Lluvia | mm/h | — | 10 min | — |
| `finca/meteo` · `viento` | ERA5 | Velocidad del viento a 10 m | km/h | — | 10 min | — |
| `finca/meteo` · `radiacion` | ERA5 | Radiación solar de onda corta | W/m² | — | 10 min | — |
| `finca/meteo` · `presion` | ERA5 | Presión atmosférica | hPa | — | 10 min | — |
| `finca/invernadero` · `temp_int`, `hr_int` | `STI00001`, `SUI00001` | Temperatura y humedad del aire dentro del invernadero | °C, % | — | 10 min, desde el 21-jul | — |
| `finca/invernadero` · `temp_ext`, `hr_ext` | `STE00001`, `SUE00001` | Lo mismo, fuera | °C, % | — | 10 min, con huecos | — |

Todos los mensajes llevan además `ts`, la hora de la medida.

*Tabla 4.4. Señales calculadas por el gemelo. Fuente: elaboración propia.*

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

## 4.5 Valor, calidad y marca de tiempo

Cada medida tiene que llevar tres cosas: el valor, su calidad y cuándo se midió.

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
maqueta y los paneles lo rotulan (REQ-39). Límite: en InfluxDB el origen queda apuntado en el tiempo, no en cada
punto (§3.9).

**Calidad.** Hay tres niveles, aunque todavía no viajan en un campo propio de cada mensaje.

*Tabla 4.5. Calidad de una lectura: cómo se decide y qué se hace con ella. Fuente: elaboración propia.*

| Calidad | Cuándo | Qué se hace | Dónde queda |
|---|---|---|---|
| Buena | Dentro de su rango físico | Se clasifica, llega a los modelos y cuenta para la disponibilidad | Medidas `crudo` y `suelo` |
| Mala | Fuera de rango (humedad de 104 %, código de error de la conductividad) | No se clasifica ni llega a los modelos. **No se borra**: se guarda con su valor y su motivo | `crudo` y `calidad` (con `motivo` y `valor`) |
| Dudosa | En rango, pero la sonda marca 0 % durante 6 h, repite el mismo valor 48 h o da un salto suelto de más de 15 pp | Aviso `sonda_caida` o `sonda_congelada`; el sector pasa a «revisar la sonda: no decidir con este dato»; el gemelo marca `pico` y no usa esa lectura para recalibrar | Medida `alerta`; campo `pico` del gemelo |
| Sin dato | Más de 120 min sin una humedad válida | Aviso `sin_datos` (o `red_caida`); el valor mostrado se marca como caducado a los 30 min | Medida `alerta`; campos `edad_dato_min` y `caducado` |

En la demo de agosto hay 15 lecturas malas (14 de S5 y 1 de S4, con humedad por encima de 100 %). Siguen todas en
la base de datos. Siguiente paso: añadir a cada mensaje validado un campo `calidad` con estos valores, para que
quien se suscriba no tenga que deducirla.

## 4.6 Suscripción y acceso al histórico

**En directo.** Cualquier cliente MQTT se suscribe en `localhost:1883` (o por WebSocket en `ws://localhost:9001`)
a `finca/#`, o a una parte: `finca/+/suelo` (todas las sondas), `finca/alerta/#` (todos los avisos),
`finca/alerta/+/sector4` (los de un sector). Quien se conecta tarde recibe al momento los mensajes retenidos: el
último estado de cada sector y el del servicio del gemelo.

*Tabla 4.6. Garantía de entrega de cada tipo de mensaje. Fuente: flujo de Node-RED y servicio del gemelo;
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

*Tabla 4.7. Medidas de InfluxDB. Fuente: lo que Node-RED escribió el 3-dic-2026 (88 009 puntos en la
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
(CC BY 4.0, sin datos personales). **REQ-33 no se cumple** y se declara así. La contraseña del correo (7.2) es la
excepción: va en el fichero `.env`, fuera del código y del repositorio (`.gitignore`), viaja cifrada (TLS), y la página de los correos y
MQTT solo enseñan la dirección tapada. La página solo se abre en el propio ordenador (`127.0.0.1:8090`).

*Tabla 4.8. Usuarios y permisos previstos para producción. Fuente: elaboración propia. Sin implementar.*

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

*Tabla 4.9. Qué pasa cuando falla cada pieza. Tiempos medidos el 3-dic-2026 con la demo a 200 ms por fila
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

*Tabla 4.10. Ficha de la interfaz INT-05, servidor de correo. Fuente: `python/avisos_correo.py`, `.env.ejemplo` y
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
