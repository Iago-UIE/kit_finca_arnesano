# Resumen

| Documento | Versión | Fecha | Autor |
|---|---|---|---|
| Gemelo digital del riego de la finca de Arnesano · documentación técnica | 1.9 | 9-dic-2026 | Iago Casalderrey Casalderrey |

## El problema y la decisión

Una finca experimental de Arnesano (Italia) tiene cinco sectores con sonda de humedad y válvula de riego. Los
datos llegan cada 10 minutos, pero no se convierten en decisiones. El gemelo quiere mejorar una: **cuándo regar
cada sector, y cuándo no decidir porque el dato o el modelo no son fiables**. Es para quien programa el riego.
No decide cuánto regar y no abre ninguna válvula: recomienda, y una persona decide (capítulo 1).

## Qué se ha construido

El registro real de la temporada de 2025 se reproduce por MQTT como si los sensores midieran en directo. Sobre
ese flujo hay seis piezas en marcha:

1. **Sombra digital** (Node-RED): guarda cada lectura en bruto, aparta lo imposible con su motivo, clasifica el
   estado de cada sector y lo guarda en InfluxDB.
2. **Reglas y vigilante**: 14 tipos de aviso. Cada uno salta una vez por episodio, después de confirmarse en varias lecturas.
3. **Gemelo** (servicio en Python): con cada lectura calcula la humedad que esperaba, el residuo, la previsión a
   24 h y las horas hasta el umbral de riego. Publica tres indicadores de confianza.
4. **Asistente**: contesta preguntas en castellano con su evidencia. No puede actuar.
5. **Paneles de Grafana y maqueta 3D**, con la edad de cada dato junto a su valor.
6. **Avisos por correo** (versión 7.2): las averías que alguien tiene que ir a arreglar llegan por correo, una vez
   cada una y como mucho dos por hora. Va aparte del gemelo, así que «Gemelo caído» llega aunque se caiga.

Aparte, y **solo en simulación**, hay una finca simulada con riego automático (§6.11): el mismo tiempo de
agosto, un suelo simulado y un controlador que riega cada sector cuando entra en estrés. Enseña el lazo completo
(estrés, decisión, riego y recuperación), que el registro real no deja ver porque en agosto el tomate no se regó.
Va siempre rotulada como simulación y no cambia nada de lo que se afirma sobre la finca real.

## Cuatro decisiones y lo que se descartó

| Decisión | Se descartó | Por qué (cifras en §3.3.2) |
|---|---|---|
| Recomendar con una persona en el lazo | Regar automáticamente | Ningún modelo sabe cuánto sube la humedad con un riego. Un riego equivocado cuesta más que un aviso tardío. El riego automático se enseña solo sobre una finca simulada (§6.11) |
| Física y ecuación descubierta (SINDy), un modelo por sector | Aprendizaje automático puro | A 72 h el modelo puro falla por 22,6 pp en el arándano; SINDy, por 0,74 |
| Avisos por umbral y confirmación en dos escalas | EWMA e Isolation Forest | EWMA detecta todos los eventos de S5, pero con 114 avisos por semana; Isolation Forest, con 13,6 en S4 y 30,8 en S5. Nadie atendería esa carga |
| El modelo de lenguaje solo traduce la pregunta | Que responda con los datos | No puede inventar una cifra que no calcula, y no recibe datos de la finca |

## Qué dice la evidencia

- **La cadena funciona de extremo a extremo.** El 3-dic se reprodujo agosto entero por el broker, Node-RED y el
  servicio del gemelo: 113 018 mensajes en 18 minutos, idénticos uno a uno a la grabación de referencia, con
  269 avisos y ninguno repetido (§8.4). Repetido el 4-dic con el broker sin espera de TCP, 10 de esos avisos
  salen una lectura antes que en la grabación (§8.4.2).
- **Responde a los fallos.** Con una sonda desconectada o la red caída, avisa en 2,6 s de demo (130 min de
  finca). Si muere el servicio del gemelo, se ve en menos de 0,1 s. Si cae el broker, todo se reconecta solo en
  5 s y el hueco se avisa (tabla 8.4). También responde a un fallo que nadie provoca: a los 18 s de la demo
  salta el aviso de un corte real, el del 25-jul-2025, y a los 25 s vuelven los datos (§8.4.2).
- **Está desplegado con Docker y comprobado.** El 3-dic, en el PC del autor y con la versión 6, `verificar.py`
  pasó sus 53 comprobaciones, con InfluxDB y las 19 consultas de los paneles de Grafana (§8.4.1). El 6-dic, con
  la versión 7 y la finca simulada, 61 de 61, ya con las 21 consultas, la tabla «Qué hacer» corregida y la
  franja del origen (§8.4.4). El 8-dic, en el portátil de la exposición y con la 7.2, 64 de 64 con agosto, después
  de arreglar lo que solo sale en otra máquina: un flujo de noviembre que seguía en Docker y el `.env` en otra
  carpeta (§8.4.6). El 9-dic, en el mismo portátil, `--simulacion` pasó 65 de 65; los paneles se vieron en
  pantalla, también con datos caducados y con el gemelo parado (§8.4.9), y se restauró una copia después de borrar
  el volumen de InfluxDB (§8.4.10). El 8-dic se probó también el asistente con un modelo de lenguaje real, Ollama: funciona, pero
  tradujo mal una de tres preguntas y no está evaluado (§8.4.7). Los avisos por correo se ensayaron con un servidor de correo de prueba (dos correos en 92 s en la
  demo) y el 8-dic llegó uno real a Gmail (§8.4.5).
- **Usándolo apareció un fallo que las pruebas no veían, y está corregido.** El 6-dic, al pulsar la simulación con
  agosto en marcha, la maqueta rotuló «Simulación» lecturas del registro real; al revés, la finca simulada salía
  rotulada como registro. La versión 7.1 hace que cada ▶ pare la demo en marcha, y una prueba lo comprueba en
  los dos sentidos (§8.4.4).
- **Un modelo está validado con datos que no vio.** En el arándano, la previsión a 24 h falla por 0,68 pp
  frente a 1,62 de «mañana igual que hoy» (habilidad 0,58), y a 72 h por 0,74 frente a 4,76 (§6.5).
- **El gemelo encontró un fallo del dato y una fuente independiente lo confirmó.** Su residuo decía que en el
  arándano entraba agua que el registro no explicaba. La telemetría en bruto de la válvula lo confirma: al
  registro le falta el 89 % del riego, porque se riega a pulsos de 5 minutos y el procesado del dataset descarta
  los riegos de menos de 15 (§6.8).

- **En simulación, el lazo se cierra.** En la finca simulada cada sector llega a «Óptimo» en 2,3 h como mucho
  desde que se enciende el riego y pasa allí entre el 96,9 y el 98,7 % del tiempo. La cadena del kit da un aviso
  «regar» por cada riego (128) y ninguna alarma más (§6.11 y §8.4.3). No es una validación del gemelo: la planta
  simulada usa su misma ecuación.

## Lo que no funciona o no se ha comprobado

- **La vista para quien decide puede juntar datos de dos pruebas.** Esa primera comprobación con Docker enseñó
  que la tabla decía «Sin datos» de sectores con datos (con la regla antigua, en el 71 % de la demo para S1) y
  «regar ya» junto a «Óptimo». Son tres fallos, corregidos en la versión 6.1 y comprobados con el analizador de
  Flux y con una emulación de agosto entero. Contra InfluxDB salió coherente el 6-dic y el 9-dic; el 8-dic, con
  agosto en el portátil, se contradijo una vez en una fila que no se ha podido reproducir (§8.4.6). El 9-dic, en
  pantalla, la fila del S3 enseñaba durante agosto la previsión del gemelo de la simulación, hecha un par de
  minutos antes, debajo de la franja «Registro real de la finca» (§8.4.9). Corregirlo cambia el flujo y la
  consulta, y no se ha hecho el día de la exposición.
- **La restauración se ha probado una vez y necesitó un arreglo a mano.** Los datos volvieron a InfluxDB y a
  Grafana, pero Grafana no arrancó hasta devolverle su base de datos. El guion ya lo hace, pero solo se ha probado
  contra un `docker` de pega (§8.4.10).
- **La finca simulada no está validada contra la finca.** Su agua útil y su superficie regada son supuestos, y el
  lazo se cierra dentro del simulador: la cadena reproduce un riego ya calculado y no manda ninguna orden (§6.11).
- **El gemelo no prevé el arándano cuando se riega.** En agosto su habilidad es −6,4, peor que no prever: el
  modelo no conoce el riego. El indicador lo marca y el asistente lo dice.
- **En el calabacín la previsión no mejora a la persistencia** (habilidad 0,06). No se decide con ella.
- **El arándano genera 3 avisos de residuo al día**, demasiados para atenderlos.
- **Seguridad de laboratorio**: broker sin usuario y sin cifrado (REQ-0033, no cumplido).
- **El CONOPS se ha contrastado con una sola persona, que no cultiva** (§1.10).

Cada límite tiene su siguiente paso en la tabla 8.12. El primero de todos: reconstruir el riego desde la
telemetría en bruto y volver a calibrar.

## Nivel de madurez

Informativo (nivel 2) en los cuatro sectores con dato. Predictivo (nivel 3) solo en el arándano y solo cuando
no se riega. No llega a prescriptivo porque no sabe dosificar. No es autónomo por decisión de diseño. Por el
flujo de datos es una **sombra digital** con una persona en el lazo de retorno (§1.7 y §8.5). La finca simulada
no cambia este nivel: enseña el lazo cerrado sobre un modelo, no sobre la finca.

## Cómo está organizado el documento

*Tabla 0.1. Capítulos y criterio de la rúbrica que cubre cada uno [17]. Estado a 9-dic-2026.*

| Capítulo | Criterio | Estado |
|---|---|---|
| 1. Propósito y CONOPS | A1 | Hecho. Contrastado el 9-dic con una persona ajena al proyecto (§1.10) |
| 2. Requisitos y trazabilidad | A2 | 40 requisitos con la ficha de la guía (su tabla 10.1): 37 cumplen, 2 en parte y 1 no |
| 3. Arquitectura y diseño | A3 | Hecho, con la estructura del documento de diseño de la guía (apartado 10.4): 24 decisiones con su alternativa descartada |
| 4. Interfaces y calidad del dato | A4 | Hecho: una ficha por interfaz y por tag (tabla 10.2 de la guía) y la estructura V/Q/K. Q y K aún no viajan en cada mensaje, y la seguridad está diseñada y sin implementar |
| 5. Maqueta digital | A5 | Hecho: glTF validado. Faltan los datos *as-built* que el dataset no publica |
| 6. Modelos | A6 | Hecho: 8 fichas con los campos de la guía (su tabla 10.3; la sexta, la finca simulada; la séptima y la octava, el asistente y los avisos por correo), validación y límites de validez |
| 7. Código y despliegue | A7 | Hecho. Repositorio git con las doce entregas, importadas el 8-dic (sin git durante el desarrollo). Desplegado con Docker en el PC del autor el 3-dic (versión 6) y el 6-dic (versión 7), y en el portátil de la exposición el 8-dic (versión 7.2), con una copia de seguridad hecha allí y restaurada el 9-dic |
| 8. Verificación y sostenimiento | A8 | Hecho: matriz, ensayo del 3-dic, comprobaciones con Docker (también en el portátil, 8 y 9-dic, con capturas de Grafana y la restauración de una copia), la finca simulada por la cadena real, el fallo del cambio de demo, el asistente con Ollama, la copia de seguridad (su primer intento falló sin avisar: corregido), límites y plan |
| 9. Glosario y bibliografía | A9 | Hecho. El PDF, con el formato de la plantilla de documentos de la UIE |
| 10. Uso de inteligencia artificial | — | Versión larga de la declaración. La que se entrega es la de una página, que firma el autor (no se ha encontrado plantilla en el campus) |

*Tabla 0.2. Condiciones mínimas de la rúbrica y dónde está su evidencia.*

| Condición mínima | Dónde | Estado |
|---|---|---|
| Flujo de datos real y automático, con calidad y marca de tiempo | §4.5 y §8.4 | ✔ Comprobado el 3-dic: agosto entero sin Docker y, con Docker, las medidas llegan a InfluxDB (§8.4.1). El 9-dic, en el portátil, una lectura apartada en crudo y en calidad (§8.4.10) |
| Un modelo validado contra datos reales con una métrica declarada | §6.5 | ✔ Arándano: habilidad 0,58 a 24 h |
| Un servicio que entrega valor a un usuario identificado | Tabla 1.1 y tabla 8.4 | ✔ Avisos y recomendación al responsable de riego |
| Despliegue reproducible en otra máquina | §7.7, §7.9 y §8.4.6 | ✔ Con Docker en el PC Windows del autor (3-dic, versión 6: `verificar.py`, 53 de 53; 6-dic, versión 7: `--simulacion`, 61 de 61) y en el portátil de la exposición (8-dic, versión 7.2: `--con-fallo`, 64 de 64; 9-dic: `--simulacion`, 65 de 65) (`docs/evidencias/`) |
| Decisiones documentadas y trazadas | §3.3.2 y capítulo 2 | ✔ |
