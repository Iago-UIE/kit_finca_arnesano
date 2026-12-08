# Resumen

| Documento | Versión | Fecha | Autor |
|---|---|---|---|
| Gemelo digital del riego de la finca de Arnesano · documentación técnica | 1.0 | 3-dic-2026 | Iago Casalderrey Casalderrey |

## El problema y la decisión

Una finca experimental de Arnesano (Italia) tiene cinco sectores con sonda de humedad y válvula de riego. Los
datos llegan cada 10 minutos, pero no se convierten en decisiones. El gemelo quiere mejorar una: **cuándo regar
cada sector, y cuándo no decidir porque el dato o el modelo no son fiables**. Es para quien programa el riego.
No decide cuánto regar y no abre ninguna válvula: recomienda, y una persona decide (capítulo 1).

## Qué se ha construido

El registro real de la temporada de 2025 se reproduce por MQTT como si los sensores midieran en directo. Sobre
ese flujo hay cinco piezas en marcha:

1. **Sombra digital** (Node-RED): guarda cada lectura en bruto, aparta lo imposible con su motivo, clasifica el
   estado de cada sector y lo guarda en InfluxDB.
2. **Reglas y vigilante**: 14 tipos de aviso. Cada uno salta una vez por episodio, después de confirmarse en varias lecturas.
3. **Gemelo** (servicio en Python): con cada lectura calcula la humedad que esperaba, el residuo, la previsión a
   24 h y las horas hasta el umbral de riego. Publica tres indicadores de confianza.
4. **Asistente**: contesta preguntas en castellano con su evidencia. No puede actuar.
5. **Paneles de Grafana y maqueta 3D**, con la edad de cada dato junto a su valor.

## Cuatro decisiones y lo que se descartó

| Decisión | Se descartó | Por qué (cifras en §3.6) |
|---|---|---|
| Recomendar con una persona en el lazo | Regar automáticamente | Ningún modelo sabe cuánto sube la humedad con un riego. Un riego equivocado cuesta más que un aviso tardío |
| Física y ecuación descubierta (SINDy), un modelo por sector | Aprendizaje automático puro | A 72 h el modelo puro falla por 22,6 pp en el arándano; SINDy, por 0,74 |
| Avisos por umbral y confirmación en dos escalas | EWMA e Isolation Forest | EWMA detecta todos los eventos de S5, pero con 114 avisos por semana; Isolation Forest, con 13,6 en S4 y 30,8 en S5. Nadie atendería esa carga |
| El modelo de lenguaje solo traduce la pregunta | Que responda con los datos | No puede inventar una cifra que no calcula, y no recibe datos de la finca |

## Qué dice la evidencia

- **La cadena funciona de extremo a extremo.** El 3-dic se reprodujo agosto entero por el broker, Node-RED y el
  servicio del gemelo: 113 018 mensajes en 18 minutos, idénticos uno a uno a la grabación de referencia, con
  269 avisos y ninguno repetido (§8.4).
- **Responde a los fallos.** Con una sonda desconectada o la red caída, avisa en 2,6 s de demo (130 min de
  finca). Si muere el servicio del gemelo, se ve en menos de 0,1 s. Si cae el broker, todo se reconecta solo en
  5 s y el hueco se avisa (tabla 8.4).
- **Un modelo está validado con datos que no vio.** En el arándano, la previsión a 24 h falla por 0,68 pp
  frente a 1,62 de «mañana igual que hoy» (habilidad 0,58), y a 72 h por 0,74 frente a 4,76 (§6.5).
- **El gemelo encontró un fallo del dato y una fuente independiente lo confirmó.** Su residuo decía que en el
  arándano entraba agua que el registro no explicaba. La telemetría en bruto de la válvula lo confirma: al
  registro le falta el 89 % del riego, porque se riega a pulsos de 5 minutos y el procesado del dataset descarta
  los riegos de menos de 15 (§6.8).

## Lo que no funciona o no se ha comprobado

- **InfluxDB y Grafana no se han ejecutado con esta versión**, ni el despliegue con Docker. Está comprobado lo
  que Node-RED escribe y que las consultas son válidas, pero ningún panel se ha visto con datos (tabla 8.7).
- **El gemelo no prevé el arándano cuando se riega.** En agosto su habilidad es −6,4, peor que no prever: el
  modelo no conoce el riego. El indicador lo marca y el asistente lo dice.
- **En el calabacín la previsión no mejora a la persistencia** (habilidad 0,06). No se decide con ella.
- **El arándano genera 3 avisos de residuo al día**, demasiados para atenderlos.
- **Seguridad de laboratorio**: broker sin usuario y sin cifrado (REQ-33, no cumplido).
- **El CONOPS no se ha contrastado** con nadie ajeno al proyecto.

Cada límite tiene su siguiente paso en la tabla 8.8. El primero de todos: reconstruir el riego desde la
telemetría en bruto y volver a calibrar.

## Nivel de madurez

Informativo (nivel 2) en los cuatro sectores con dato. Predictivo (nivel 3) solo en el arándano y solo cuando
no se riega. No llega a prescriptivo porque no sabe dosificar. No es autónomo por decisión de diseño. Por el
flujo de datos es una **sombra digital** con una persona en el lazo de retorno (§1.7 y §8.5).

## Cómo está organizado el documento

*Tabla 0.1. Capítulos y criterio de la rúbrica que cubre cada uno [17]. Estado a 3-dic-2026.*

| Capítulo | Criterio | Estado |
|---|---|---|
| 1. Propósito y CONOPS | A1 | Hecho. Sin contrastar con alguien ajeno (§1.10) |
| 2. Requisitos y trazabilidad | A2 | 37 requisitos: 28 cumplen, 8 en parte y 1 no |
| 3. Arquitectura y diseño | A3 | Hecho: 17 decisiones con su alternativa descartada |
| 4. Interfaces y calidad del dato | A4 | Hecho. La seguridad de la interfaz está diseñada y sin implementar |
| 5. Maqueta digital | A5 | Hecho: glTF validado. Faltan los datos *as-built* que el dataset no publica |
| 6. Modelos | A6 | Hecho: 5 fichas, validación y límites de validez |
| 7. Código y despliegue | A7 | Hecho. Sin historial de git; despliegue de esta versión sin ejecutar |
| 8. Verificación y sostenimiento | A8 | Hecho: matriz, ensayo del 3-dic, límites y plan |
| 9. Glosario y bibliografía | A9 | Hecho |
| 10. Uso de inteligencia artificial | — | Borrador: hay que pasarlo a la plantilla del campus |

*Tabla 0.2. Condiciones mínimas de la rúbrica y dónde está su evidencia.*

| Condición mínima | Dónde | Estado |
|---|---|---|
| Flujo de datos real y automático, con calidad y marca de tiempo | §4.5 y §8.4 | ✔ Comprobado el 3-dic, sin la base de datos real |
| Un modelo validado contra datos reales con una métrica declarada | §6.5 | ✔ Arándano: habilidad 0,58 a 24 h |
| Un servicio que entrega valor a un usuario identificado | Tabla 1.1 y tabla 8.4 | ✔ Avisos y recomendación al responsable de riego |
| Despliegue reproducible en otra máquina | §7.7 y §7.9 | En parte: hecho el 23-nov con una versión anterior y sin evidencia archivada |
| Decisiones documentadas y trazadas | §3.6 y capítulo 2 | ✔ |
