# 2. Especificación de requisitos y trazabilidad

| Entregable | Versión | Fecha | Autor | Fuente |
|---|---|---|---|---|
| A2 · Lista de requisitos y fichas REQ | 1.3 | 6-dic-2026 | Iago Casalderrey Casalderrey | `docs/trazabilidad/trazabilidad.yaml` |

## 2.1 Cómo se han obtenido

Cada requisito sale de una capacidad del CONOPS (tabla 1.3) y se redacta como una obligación verificable:
**qué** hará el sistema, **cómo se sabe** que lo hace (criterio de aceptación con número) y **con qué método**
se comprueba. Los métodos son los cuatro clásicos de la ingeniería de sistemas:

- **Inspección**: se mira el código, la configuración o el dato.
- **Análisis**: se calcula una métrica sobre datos que el modelo no ha visto.
- **Demostración**: se enseña funcionando.
- **Prueba**: una prueba repetible, automática si es posible, con resultado sí o no.

La prioridad tiene dos valores. **Imprescindible**: sin él no se cumple el propósito o una condición mínima.
**Deseable**: aporta valor, pero el gemelo sirve sin él.

Cada requisito se asigna a los componentes que lo implementan (capítulo 3) y a las pruebas que lo verifican
(capítulo 8). Así la trazabilidad se puede recorrer en los dos sentidos: capacidad → requisito → componente →
prueba, y al revés. Todas las tablas de este capítulo se generan desde una única fuente,
`docs/trazabilidad/trazabilidad.yaml`, con `python docs/herramientas/trazabilidad.py`. La misma orden con
`--comprobar` falla si un requisito se queda sin capacidad, componente o prueba, o si una capacidad, un
componente o una prueba no tiene requisito (prueba PRU-20).

Los requisitos REQ-34 a REQ-37 se añadieron el 3-dic-2026, después del ensayo de la cadena real (§8.4): el lago
de datos, los mensajes repetidos, lo que sale hacia el modelo de lenguaje y la reconexión. Se escribieron después
de ver cómo se comportaba el sistema, y se declara así.

## 2.2 Resumen

<!-- inicio:resumen -->
*Tabla 2.1. Resumen de los 40 requisitos.*

| Aspecto | Reparto |
|---|---|
| Prioridad | Imprescindible 24, Deseable 16 |
| Método de verificación | Prueba 21, Análisis 6, Demostración 9, Inspección 4 |
| Estado a 2026-12-07 | Cumple 31, Parcial 8, Pendiente 0, No cumple 1 |
| Tipo | Funcional 14, Datos 5, Interfaz 5, Modelo 4, Seguridad 4, Despliegue 3, Interfaz de usuario 2, Mantenimiento 2, Rendimiento 1 |
<!-- fin:resumen -->

## 2.3 Lista de requisitos

<!-- inicio:lista -->
*Tabla 2.2. Lista de requisitos.*

| ID | Requisito | Tipo | Prioridad | Verificación | Capacidad | Estado |
|---|---|---|---|---|---|---|
| **REQ-01** | Publicación de cada fila como sensores | Interfaz | Imprescindible | Prueba | CAP-01 | Cumple |
| **REQ-02** | Reproducción configurable | Funcional | Imprescindible | Demostración | CAP-01 | Cumple |
| **REQ-03** | Validación y cuarentena | Datos | Imprescindible | Prueba | CAP-01 | Cumple |
| **REQ-04** | Almacenamiento con sector y hora | Datos | Imprescindible | Inspección | CAP-01, CAP-02 | Parcial |
| **REQ-05** | Clase agronómica | Funcional | Imprescindible | Prueba | CAP-02 | Cumple |
| **REQ-06** | Salida del gemelo con cada lectura | Funcional | Imprescindible | Prueba | CAP-03 | Cumple |
| **REQ-07** | Previsión mejor que la persistencia | Modelo | Imprescindible | Análisis | CAP-03 | Cumple |
| **REQ-08** | ET0 normalizada | Modelo | Imprescindible | Prueba | CAP-03 | Cumple |
| **REQ-09** | Relleno de huecos con física | Modelo | Deseable | Análisis | CAP-03 | Cumple |
| **REQ-10** | Recalibración en línea | Modelo | Deseable | Análisis | CAP-03 | Cumple |
| **REQ-11** | Recomendación de riego | Funcional | Imprescindible | Prueba | CAP-04 | Cumple |
| **REQ-12** | Peligro por marchitez | Funcional | Imprescindible | Prueba | CAP-04 | Cumple |
| **REQ-13** | Riego sin efecto | Funcional | Imprescindible | Prueba | CAP-04 | Cumple |
| **REQ-14** | Fallos de la sonda | Funcional | Imprescindible | Prueba | CAP-04 | Cumple |
| **REQ-15** | Sin datos y red caída | Funcional | Imprescindible | Prueba | CAP-04, CAP-06 | Cumple |
| **REQ-16** | Formato y entrega de las alertas | Interfaz | Imprescindible | Inspección | CAP-04 | Cumple |
| **REQ-17** | Carga de avisos acotada | Rendimiento | Deseable | Análisis | CAP-04, CAP-05 | Cumple |
| **REQ-18** | Detección del agua no registrada | Funcional | Deseable | Análisis | CAP-05 | Cumple |
| **REQ-19** | Tres KPI cada hora | Funcional | Imprescindible | Prueba | CAP-06 | Cumple |
| **REQ-20** | Frescura del dato (R1-R4) | Datos | Imprescindible | Demostración | CAP-06 | Parcial |
| **REQ-21** | Estado del servicio y testamento | Interfaz | Imprescindible | Demostración | CAP-06 | Parcial |
| **REQ-22** | Escenarios «¿y si…?» | Funcional | Deseable | Prueba | CAP-07 | Cumple |
| **REQ-23** | Preguntas en castellano con evidencia | Funcional | Deseable | Análisis | CAP-08 | Cumple |
| **REQ-24** | El asistente no actúa | Seguridad | Imprescindible | Prueba | CAP-08 | Cumple |
| **REQ-25** | Registro inalterable | Seguridad | Deseable | Prueba | CAP-08 | Cumple |
| **REQ-26** | Vista para quien decide | Interfaz de usuario | Imprescindible | Demostración | CAP-09, CAP-06 | Parcial |
| **REQ-27** | Maqueta 3D con datos | Interfaz de usuario | Deseable | Prueba | CAP-09 | Cumple |
| **REQ-28** | Maqueta en formato estándar vinculada a los tags | Datos | Deseable | Prueba | CAP-09 | Cumple |
| **REQ-29** | Despliegue con una orden | Despliegue | Imprescindible | Demostración | CAP-10 | Cumple |
| **REQ-30** | Operación documentada | Despliegue | Imprescindible | Demostración | CAP-10 | Parcial |
| **REQ-31** | Pruebas automáticas con una orden | Mantenimiento | Deseable | Inspección | CAP-10 | Cumple |
| **REQ-32** | Versiones fijadas y reproducibles | Mantenimiento | Imprescindible | Prueba | CAP-10 | Parcial |
| **REQ-33** | Credenciales y accesos | Seguridad | Deseable | Inspección | CAP-10, CAP-01 | No cumple |
| **REQ-34** | Lago de datos | Datos | Deseable | Prueba | CAP-01 | Parcial |
| **REQ-35** | Mensajes repetidos | Interfaz | Deseable | Prueba | CAP-04, CAP-08 | Cumple |
| **REQ-36** | Datos que salen hacia el modelo de lenguaje | Seguridad | Imprescindible | Prueba | CAP-08 | Cumple |
| **REQ-37** | Reconexión tras caer el broker | Funcional | Deseable | Demostración | CAP-10, CAP-06 | Cumple |
| **REQ-38** | Finca simulada con riego automático y enclavamientos | Funcional | Deseable | Prueba | CAP-07, CAP-04 | Cumple |
| **REQ-39** | Lo simulado va siempre rotulado y cada finca tiene su gemelo | Interfaz | Imprescindible | Demostración | CAP-07, CAP-09, CAP-03 | Parcial |
| **REQ-40** | Actualización del flujo sin pasos manuales | Despliegue | Deseable | Demostración | CAP-10 | Cumple |
<!-- fin:lista -->

## 2.4 Trazabilidad

<!-- inicio:capacidades -->
*Tabla 2.3. Trazabilidad hacia delante: de cada capacidad del CONOPS a sus requisitos.*

| Capacidad | Nombre | Prioridad | Requisitos |
|---|---|---|---|
| **CAP-01** | Adquirir y validar los datos del campo, con su calidad y su hora | Imprescindible | REQ-01, REQ-02, REQ-03, REQ-04, REQ-33, REQ-34 |
| **CAP-02** | Clasificar el estado agronómico de cada sector y guardar el histórico | Imprescindible | REQ-04, REQ-05 |
| **CAP-03** | Prever la humedad y las horas hasta el umbral de riego | Imprescindible | REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-39 |
| **CAP-04** | Avisar a quien corresponde, con confirmación | Imprescindible | REQ-11, REQ-12, REQ-13, REQ-14, REQ-15, REQ-16, REQ-17, REQ-35, REQ-38 |
| **CAP-05** | Detectar lo que el modelo no explica y dar su causa probable | Deseable | REQ-17, REQ-18 |
| **CAP-06** | Medir la confianza: frescura, disponibilidad y habilidad | Imprescindible | REQ-15, REQ-19, REQ-20, REQ-21, REQ-26, REQ-37 |
| **CAP-07** | Simular escenarios «¿y si…?» sin tocar la finca | Deseable | REQ-22, REQ-38, REQ-39 |
| **CAP-08** | Responder en lenguaje natural sin actuar | Deseable | REQ-23, REQ-24, REQ-25, REQ-35, REQ-36 |
| **CAP-09** | Representar la finca en 3D y en paneles por usuario | Deseable | REQ-26, REQ-27, REQ-28, REQ-39 |
| **CAP-10** | Desplegarse y mantenerse de forma reproducible | Imprescindible | REQ-29, REQ-30, REQ-31, REQ-32, REQ-33, REQ-37, REQ-40 |
<!-- fin:capacidades -->

<!-- inicio:directa -->
*Tabla 2.4. Capacidad → requisito → componente → prueba.*

| Requisito | Capacidad | Componentes | Pruebas | Estado |
|---|---|---|---|---|
| **REQ-01** | CAP-01 | COMP-01, COMP-02 | PRU-01, PRU-25 | Cumple |
| **REQ-02** | CAP-01 | COMP-01 | PRU-01, PRU-18 | Cumple |
| **REQ-03** | CAP-01 | COMP-03 | PRU-02, PRU-01 | Cumple |
| **REQ-04** | CAP-01, CAP-02 | COMP-03, COMP-05 | PRU-25, PRU-26 | Parcial |
| **REQ-05** | CAP-02 | COMP-03 | PRU-03 | Cumple |
| **REQ-06** | CAP-03 | COMP-06 | PRU-01, PRU-25, PRU-29 | Cumple |
| **REQ-07** | CAP-03 | COMP-07 | PRU-07 | Cumple |
| **REQ-08** | CAP-03 | COMP-07 | PRU-06 | Cumple |
| **REQ-09** | CAP-03 | COMP-07 | PRU-08 | Cumple |
| **REQ-10** | CAP-03 | COMP-06, COMP-07 | PRU-07 | Cumple |
| **REQ-11** | CAP-04 | COMP-04 | PRU-04, PRU-01 | Cumple |
| **REQ-12** | CAP-04 | COMP-04 | PRU-04, PRU-01 | Cumple |
| **REQ-13** | CAP-04 | COMP-04 | PRU-04, PRU-01 | Cumple |
| **REQ-14** | CAP-04 | COMP-04 | PRU-04, PRU-01 | Cumple |
| **REQ-15** | CAP-04, CAP-06 | COMP-04 | PRU-05, PRU-18 | Cumple |
| **REQ-16** | CAP-04 | COMP-04, COMP-05 | PRU-01, PRU-25 | Cumple |
| **REQ-17** | CAP-04, CAP-05 | COMP-07, COMP-08, COMP-15 | PRU-09, PRU-36, PRU-38 | Cumple |
| **REQ-18** | CAP-05 | COMP-08, COMP-04 | PRU-09, PRU-01, PRU-27 | Cumple |
| **REQ-19** | CAP-06 | COMP-09, COMP-06 | PRU-10, PRU-01 | Cumple |
| **REQ-20** | CAP-06 | COMP-09, COMP-11, COMP-12 | PRU-16, PRU-18 | Parcial |
| **REQ-21** | CAP-06 | COMP-06, COMP-02, COMP-11 | PRU-18, PRU-16 | Parcial |
| **REQ-22** | CAP-07 | COMP-06 | PRU-11 | Cumple |
| **REQ-23** | CAP-08 | COMP-10 | PRU-12 | Cumple |
| **REQ-24** | CAP-08 | COMP-10 | PRU-12 | Cumple |
| **REQ-25** | CAP-08 | COMP-10 | PRU-13 | Cumple |
| **REQ-26** | CAP-09, CAP-06 | COMP-11 | PRU-17, PRU-18, PRU-26, PRU-30 | Parcial |
| **REQ-27** | CAP-09 | COMP-12, COMP-02 | PRU-16 | Cumple |
| **REQ-28** | CAP-09 | COMP-12 | PRU-21 | Cumple |
| **REQ-29** | CAP-10 | COMP-13 | PRU-14, PRU-15, PRU-26 | Cumple |
| **REQ-30** | CAP-10 | COMP-13 | PRU-19 | Parcial |
| **REQ-31** | CAP-10 | COMP-13 | PRU-20, PRU-02, PRU-06 | Cumple |
| **REQ-32** | CAP-10 | COMP-13, COMP-12 | PRU-01 | Parcial |
| **REQ-33** | CAP-10, CAP-01 | COMP-02, COMP-13, COMP-15 | PRU-22, PRU-37 | No cumple |
| **REQ-34** | CAP-01 | COMP-03, COMP-05 | PRU-02, PRU-26 | Parcial |
| **REQ-35** | CAP-04, CAP-08 | COMP-06, COMP-10, COMP-12 | PRU-23 | Cumple |
| **REQ-36** | CAP-08 | COMP-10 | PRU-24 | Cumple |
| **REQ-37** | CAP-10, CAP-06 | COMP-02, COMP-04, COMP-06, COMP-12 | PRU-28, PRU-16 | Cumple |
| **REQ-38** | CAP-07, CAP-04 | COMP-14, COMP-03, COMP-04, COMP-06 | PRU-31, PRU-33, PRU-34 | Cumple |
| **REQ-39** | CAP-07, CAP-09, CAP-03 | COMP-01, COMP-03, COMP-06, COMP-11, COMP-12, COMP-14 | PRU-32, PRU-35, PRU-16, PRU-17, PRU-34, PRU-26 | Parcial |
| **REQ-40** | CAP-10 | COMP-13 | PRU-14, PRU-34, PRU-35, PRU-26 | Cumple |
<!-- fin:directa -->

<!-- inicio:inversa -->
*Tabla 2.5. Trazabilidad hacia atrás: qué requisitos justifican cada componente.*

| Componente | Nombre | Requisitos |
|---|---|---|
| **COMP-01** | Reproductor del CSV (simulador del activo) | REQ-01, REQ-02, REQ-39 |
| **COMP-02** | Broker MQTT | REQ-01, REQ-21, REQ-27, REQ-33, REQ-37 |
| **COMP-03** | Sombra digital: validar, clasificar y guardar | REQ-03, REQ-04, REQ-05, REQ-34, REQ-38, REQ-39 |
| **COMP-04** | Reglas de alerta y vigilante | REQ-11, REQ-12, REQ-13, REQ-14, REQ-15, REQ-16, REQ-18, REQ-37, REQ-38 |
| **COMP-05** | Base de series temporales | REQ-04, REQ-16, REQ-34 |
| **COMP-06** | Servicio del gemelo en línea | REQ-06, REQ-10, REQ-19, REQ-21, REQ-22, REQ-35, REQ-37, REQ-38, REQ-39 |
| **COMP-07** | Modelos y entrenamiento | REQ-07, REQ-08, REQ-09, REQ-10, REQ-17 |
| **COMP-08** | Detectores de residuo | REQ-17, REQ-18 |
| **COMP-09** | KPI y frescura del dato | REQ-19, REQ-20 |
| **COMP-10** | Asistente gobernado | REQ-23, REQ-24, REQ-25, REQ-35, REQ-36 |
| **COMP-11** | Paneles de Grafana | REQ-20, REQ-21, REQ-26, REQ-39 |
| **COMP-12** | Maqueta 3D | REQ-20, REQ-27, REQ-28, REQ-32, REQ-35, REQ-37, REQ-39 |
| **COMP-13** | Despliegue y operación | REQ-29, REQ-30, REQ-31, REQ-32, REQ-33, REQ-40 |
| **COMP-14** | Finca simulada con riego automático | REQ-38, REQ-39 |
| **COMP-15** | Servicio de avisos por correo | REQ-17, REQ-33 |

*Tabla 2.6. Trazabilidad hacia atrás: qué requisitos verifica cada prueba.*

| Prueba | Nombre | Requisitos |
|---|---|---|
| **PRU-01** | Reproducción de agosto con el código del kit (recuentos por tema y avisos) | REQ-01, REQ-02, REQ-03, REQ-06, REQ-11, REQ-12, REQ-13, REQ-14, REQ-16, REQ-18, REQ-19, REQ-32 |
| **PRU-02** | Validación, cuarentena y lago de datos con valores límite | REQ-03, REQ-31, REQ-34 |
| **PRU-03** | Clasificación agronómica en los umbrales de cada cultivo | REQ-05 |
| **PRU-04** | Reglas de alerta con secuencias de lecturas | REQ-11, REQ-12, REQ-13, REQ-14 |
| **PRU-05** | Vigilante: sin datos y red caída | REQ-15 |
| **PRU-06** | ET0 FAO-56 horaria frente al ejemplo 19 del FAO-56 | REQ-08, REQ-31 |
| **PRU-07** | Error de previsión y habilidad en el periodo de prueba | REQ-07, REQ-10 |
| **PRU-08** | Relleno de huecos de 72 h (PINN frente a lineal y FAO-56) | REQ-09 |
| **PRU-09** | Detectores de residuo en datos no vistos | REQ-17, REQ-18 |
| **PRU-10** | Definición de los tres KPI y de la frescura con datos sintéticos | REQ-19 |
| **PRU-11** | Escenarios: no cambian el estado y responden en el sentido físico | REQ-22 |
| **PRU-12** | Asistente: conjunto de desarrollo, conjunto ciego y salidas sucias | REQ-23, REQ-24 |
| **PRU-13** | Registro encadenado: detecta una fila alterada | REQ-25 |
| **PRU-14** | Arranque de Node-RED: carga el flujo en volumen nuevo, actualiza el de una versión anterior intacto y respeta uno propio | REQ-29, REQ-40 |
| **PRU-15** | Despliegue en otra máquina (PC y portátil del autor) | REQ-29 |
| **PRU-16** | Maqueta 3D: tres anchos, interacción y directo con un broker local | REQ-20, REQ-21, REQ-27, REQ-37, REQ-39 |
| **PRU-17** | Consultas Flux de Grafana con el analizador oficial de Flux | REQ-26, REQ-39 |
| **PRU-18** | Fallos provocados en directo: sonda, red, pulso y servicio del gemelo | REQ-02, REQ-15, REQ-20, REQ-21, REQ-26 |
| **PRU-19** | Copia de seguridad y restauración | REQ-30 |
| **PRU-20** | Trazabilidad completa en los dos sentidos | REQ-31 |
| **PRU-21** | Maqueta glTF válida y con los tags de cada elemento | REQ-28 |
| **PRU-22** | Revisión de credenciales y accesos | REQ-33 |
| **PRU-23** | Mensajes repetidos (QoS 1): avisos, preguntas y escenarios | REQ-35 |
| **PRU-24** | Qué sale hacia el modelo de lenguaje y qué pasa si no contesta | REQ-36 |
| **PRU-25** | Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación | REQ-01, REQ-04, REQ-06, REQ-16 |
| **PRU-26** | Comprobación de la cadena desplegada, punto por punto | REQ-04, REQ-26, REQ-29, REQ-34, REQ-39, REQ-40 |
| **PRU-27** | Riego en la telemetría en bruto frente al registro procesado | REQ-18 |
| **PRU-28** | Caída del broker con la demo en marcha | REQ-37 |
| **PRU-29** | Umbral de riego estricto en el gemelo: justo en el umbral todavía no toca regar | REQ-06 |
| **PRU-30** | Regla de la tabla «Qué hacer» emulada sobre agosto entero | REQ-26 |
| **PRU-31** | Finca simulada: formato, determinismo, controlador, enclavamientos y parámetros | REQ-38 |
| **PRU-32** | Origen de los datos: el botón, el aviso retenido, el fichero y el gemelo de cada finca | REQ-39 |
| **PRU-33** | Finca simulada por el flujo y el servicio del kit, sin MQTT | REQ-38 |
| **PRU-34** | Finca simulada por la cadena real, sin Docker: flujo que se actualiza, botón, origen, cambio de gemelo, rótulo y vuelta al registro | REQ-38, REQ-39, REQ-40 |
| **PRU-35** | Cambiar de demo sin «⏹ Parar»: el rótulo y las filas son de la misma reproducción | REQ-39, REQ-40 |
| **PRU-36** | Avisos por correo: solo averías, una vez cada una, como mucho 2 por hora y de cero en cada ▶ Demo | REQ-17 |
| **PRU-37** | Avisos por correo: el correo sale por SMTP, o dice por qué no, sin enseñar la dirección entera | REQ-33 |
| **PRU-38** | La demo de la exposición con el servicio de avisos: con un servidor de correo local y con Gmail | REQ-17 |
<!-- fin:inversa -->

## 2.5 Fichas de requisito

Una ficha por requisito, con el enunciado, el criterio de aceptación, el método de verificación, su origen en
el CONOPS, los componentes que lo implementan, las pruebas que lo verifican y su estado con la evidencia.

<!-- inicio:fichas -->
#### REQ-01 · Publicación de cada fila como sensores

| Campo | Valor |
|---|---|
| Enunciado | El reproductor publicará por MQTT, por cada fila del registro, la meteorología en finca/meteo y, por sector, el riego en finca/sectorN/riego y el suelo en finca/sectorN/suelo, todos con la marca temporal ts de la fila. |
| Tipo · prioridad | Interfaz · Imprescindible |
| Criterio de aceptación | En la demo de agosto: 5472 mensajes de meteorología, 27 360 de riego (5 por fila) y un mensaje de suelo por cada fila con lectura. Todos los mensajes de una fila llevan el mismo ts. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora |
| Componentes | COMP-01 Reproductor del CSV (simulador del activo); COMP-02 Broker MQTT |
| Pruebas | PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos); PRU-25 Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación |
| Estado y evidencia | **Cumple**. grabar.js: 5472 meteo, 27 360 riego, 25 041 suelo, 25 026 estados. En vivo (3-dic y 4-dic): los mismos mensajes de sensores, idénticos uno a uno. |

#### REQ-02 · Reproducción configurable

| Campo | Valor |
|---|---|
| Enunciado | La reproducción admitirá una ventana de fechas, una velocidad en milisegundos por fila y la elección entre guardar la hora original del dato o la del momento. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Con 200 ms por fila, la demo de agosto (5472 filas) dura ≤ 20 min; con hora_original=true, InfluxDB guarda la fecha de 2025. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora |
| Componentes | COMP-01 Reproductor del CSV (simulador del activo) |
| Pruebas | PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos); PRU-18 Fallos provocados en directo: sonda, red, pulso y servicio del gemelo |
| Estado y evidencia | **Cumple**. Medido el 3-dic: 5472 filas en 18 min 24 s, con 200,2 ms por fila (p95: 201,4). Con la temporada completa, Node-RED escribe cada punto con su hora de 2025 pasada a UTC (2025-02-09 00:00 local = 2025-02-08 23:00 UTC). |

#### REQ-03 · Validación y cuarentena

| Campo | Valor |
|---|---|
| Enunciado | Cada lectura se validará contra su rango físico (humedad 0-100 %, CE 0-5000 µS/cm, pH 3-9). Un valor fuera de rango irá a cuarentena con su motivo y su valor, y nunca se clasificará ni llegará a los modelos. |
| Tipo · prioridad | Datos · Imprescindible |
| Criterio de aceptación | Ningún valor fuera de rango en el measurement suelo; cada descarte en el measurement calidad con sector y motivo. Agosto: 15 lecturas en cuarentena. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora |
| Componentes | COMP-03 Sombra digital: validar, clasificar y guardar |
| Pruebas | PRU-02 Validación, cuarentena y lago de datos con valores límite; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-02 pasa con los valores límite. Agosto: 15 descartes (14 en S5, 1 en S4) con humedad > 100 %. |

#### REQ-04 · Almacenamiento con sector y hora

| Campo | Valor |
|---|---|
| Enunciado | Se guardará en InfluxDB cada lectura válida y cada descarte, con su sector, su cultivo y su hora, en los measurements suelo, riego, meteo, invernadero y calidad. |
| Tipo · prioridad | Datos · Imprescindible |
| Criterio de aceptación | Los cinco measurements existen con la etiqueta sector; la retención del bucket no borra la temporada. |
| Método de verificación | Inspección |
| Origen (CONOPS) | CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora; CAP-02 Clasificar el estado agronómico de cada sector y guardar el histórico |
| Componentes | COMP-03 Sombra digital: validar, clasificar y guardar; COMP-05 Base de series temporales |
| Pruebas | PRU-25 Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación; PRU-26 Comprobación de la cadena desplegada, punto por punto |
| Estado y evidencia | **Parcial**. En InfluxDB real (PC del autor, 3-dic, PRU-26): suelo, riego, meteo e invernadero reciben puntos y las consultas por sector devuelven los cinco. Falta ver calidad en InfluxDB real: en los 40 s de la comprobación no hubo ninguna lectura apartada (en agosto entero son 15, vistas contra la API de escritura, PRU-25). |

#### REQ-05 · Clase agronómica

| Campo | Valor |
|---|---|
| Enunciado | Cada lectura válida de humedad se clasificará en Peligro, Estrés, Óptimo, Exceso o Saturación con los umbrales de su cultivo (PMP, MADP, CC, SAT del dataset) y el estado se publicará retenido en finca/sectorN/estado. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Clase correcta en los cuatro límites de cada cultivo; mensaje retenido (retain=true). |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-02 Clasificar el estado agronómico de cada sector y guardar el histórico |
| Componentes | COMP-03 Sombra digital: validar, clasificar y guardar |
| Pruebas | PRU-03 Clasificación agronómica en los umbrales de cada cultivo |
| Estado y evidencia | **Cumple**. PRU-03 pasa en los cuatro umbrales de los cinco sectores; el estado sale retenido. |

#### REQ-06 · Salida del gemelo con cada lectura

| Campo | Valor |
|---|---|
| Enunciado | Con cada humedad válida de S1, S2, S4 y S5, el gemelo publicará en finca/gemelo/sectorN la humedad esperada, el residuo, la previsión a 24 h y las horas hasta el umbral de riego (nulo si son más de 72 h). |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Una salida por cada lectura válida de esos cuatro sectores, en menos de 1 s. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-06 Servicio del gemelo en línea |
| Pruebas | PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos); PRU-25 Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación; PRU-29 Umbral de riego estricto en el gemelo: justo en el umbral todavía no toca regar |
| Estado y evidencia | **Cumple**. 19 977 salidas para 19 977 lecturas válidas. En vivo: 43 ms de mediana, 48 ms en el p95 y 128 ms como máximo. Las horas hasta el umbral son 0 solo por debajo del umbral, como en la regla de riego (corregido el 4-dic, PRU-29). |

#### REQ-07 · Previsión mejor que la persistencia

| Campo | Valor |
|---|---|
| Enunciado | La previsión a 24 h mejorará a la persistencia («mañana igual que hoy») en datos no vistos, con habilidad ≥ 0,1, en al menos un sector. Donde no lo haga, se marcará como no apta para decidir. |
| Tipo · prioridad | Modelo · Imprescindible |
| Criterio de aceptación | Habilidad = 1 − RMSE(modelo)/RMSE(persistencia) a 24 h en el periodo de prueba. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-07 Modelos y entrenamiento |
| Pruebas | PRU-07 Error de previsión y habilidad en el periodo de prueba |
| Estado y evidencia | **Cumple**. S5: 0,58 (SINDy). S4: 0,06, marcado como no apto en el KPI y en el CONOPS. |

#### REQ-08 · ET0 normalizada

| Campo | Valor |
|---|---|
| Enunciado | La evapotranspiración de referencia se calculará con FAO-56 Penman-Monteith horaria a partir de temperatura, humedad relativa, viento, radiación y presión. |
| Tipo · prioridad | Modelo · Imprescindible |
| Criterio de aceptación | Reproduce el ejemplo 19 del FAO-56 (0,63 mm/h a las 14-15 h y ≈ 0 mm/h de noche) con un error ≤ 0,02 mm/h. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-07 Modelos y entrenamiento |
| Pruebas | PRU-06 ET0 FAO-56 horaria frente al ejemplo 19 del FAO-56 |
| Estado y evidencia | **Cumple**. PRU-06: reproduce el ejemplo 19 del FAO-56 (0,63 mm/h de día y ≈ 0 de noche). |

#### REQ-09 · Relleno de huecos con física

| Campo | Valor |
|---|---|
| Enunciado | Los huecos de datos se podrán reconstruir con una PINN que cumple la ecuación de secado descubierta por SINDy. |
| Tipo · prioridad | Modelo · Deseable |
| Criterio de aceptación | En S5 (1-12 sep), con 72 h escondidas, RMSE de la PINN menor que el de la interpolación lineal y el del balance FAO-56. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-07 Modelos y entrenamiento |
| Pruebas | PRU-08 Relleno de huecos de 72 h (PINN frente a lineal y FAO-56) |
| Estado y evidencia | **Cumple**. PINN 1,21 pp frente a lineal 2,62 y FAO-56 2,00. |

#### REQ-10 · Recalibración en línea

| Campo | Valor |
|---|---|
| Enunciado | El parámetro b del balance (respuesta del suelo a la ET0) se recalibrará en línea con mínimos cuadrados recursivos (RLS). |
| Tipo · prioridad | Modelo · Deseable |
| Criterio de aceptación | En S4, el balance con RLS mejora al balance fijo a 24 h en el periodo de prueba. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-06 Servicio del gemelo en línea; COMP-07 Modelos y entrenamiento |
| Pruebas | PRU-07 Error de previsión y habilidad en el periodo de prueba |
| Estado y evidencia | **Cumple**. S4 a 24 h: 1,21 pp con RLS frente a 2,20 sin RLS. |

#### REQ-11 · Recomendación de riego

| Campo | Valor |
|---|---|
| Enunciado | Se emitirá el aviso regar (nivel decisión) cuando la humedad esté por debajo del umbral de inicio del cultivo durante 3 lecturas seguidas con la válvula cerrada. No se repetirá hasta que la humedad supere el umbral más 2 puntos o se abra la válvula. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Una sola alerta por episodio en una secuencia de prueba; rearme con histéresis de 2 puntos. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-04 Reglas de alerta con secuencias de lecturas; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-04: una alerta a la tercera lectura, sin repetición y con rearme a umbral + 2. Agosto: 41 en S4 (43 en total). |

#### REQ-12 · Peligro por marchitez

| Campo | Valor |
|---|---|
| Enunciado | Se emitirá la alarma peligro cuando la humedad esté por debajo del punto de marchitez durante 3 lecturas seguidas, con rearme a PMP + 2 puntos. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Una alarma por episodio en una secuencia de prueba. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-04 Reglas de alerta con secuencias de lecturas; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-04 pasa. Agosto: 2 alarmas (S2 el 5-ago, S1 el 24-ago). |

#### REQ-13 · Riego sin efecto

| Campo | Valor |
|---|---|
| Enunciado | Se emitirá la alarma riego_sin_efecto cuando la válvula lleve 30 min abierta, el suelo esté por debajo de capacidad de campo y la humedad no haya subido 2 puntos. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Detección en ≤ 30 min de riego en una secuencia de prueba. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-04 Reglas de alerta con secuencias de lecturas; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-04: salta a los 30 min si sube menos de 2 puntos y no salta si sube 2. Agosto: 3 en S4. |

#### REQ-14 · Fallos de la sonda

| Campo | Valor |
|---|---|
| Enunciado | Se emitirá sonda_caida si la sonda marca 0 % durante 6 h y sonda_congelada si repite el mismo valor 48 h, con un aviso de recuperación cuando vuelva a medir. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Detección a las 36 lecturas (caída) y a las 288 (congelada) en secuencias de prueba. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-04 Reglas de alerta con secuencias de lecturas; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-04: caída a la lectura 36, congelada a la 289 y aviso de recuperación en los dos casos. Agosto: S3. En vivo: congelada provocada en 59 s y recuperada en 4,6 s. |

#### REQ-15 · Sin datos y red caída

| Campo | Valor |
|---|---|
| Enunciado | Si un sector pasa más de 120 min sin humedad válida se emitirá sin_datos. Si se callan 3 sectores o más a la vez, se emitirá un único red_caida. Habrá aviso de vuelta en ambos casos. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Detección en ≤ 130 min (el vigilante comprueba cada 10 min de datos). |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación; CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-05 Vigilante: sin datos y red caída; PRU-18 Fallos provocados en directo: sonda, red, pulso y servicio del gemelo |
| Estado y evidencia | **Cumple**. PRU-05: sin_datos a los 130 min y un único red_caida. Agosto: 7 red_caida y 9 sin_datos. En vivo (PRU-18): los dos avisos en 2,6 s de demo, que son 130 min de finca. |

#### REQ-16 · Formato y entrega de las alertas

| Campo | Valor |
|---|---|
| Enunciado | Toda alerta se publicará en finca/alerta/<tipo>/<sector> con QoS 1 y los campos ts, sector, cultivo, tipo, nivel y mensaje, y se guardará en el measurement alerta. |
| Tipo · prioridad | Interfaz · Imprescindible |
| Criterio de aceptación | Payload con los seis campos y QoS 1 en todas las alertas de la reproducción. |
| Método de verificación | Inspección |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-04 Reglas de alerta y vigilante; COMP-05 Base de series temporales |
| Pruebas | PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos); PRU-25 Agosto entero por la cadena real, comparado mensaje a mensaje con la grabación |
| Estado y evidencia | **Cumple**. PRU-04 comprueba tema, QoS 1, sin retener y los seis campos. En vivo: 269 avisos recibidos con QoS 1, ninguno repetido, y 269 puntos en la medida alerta. |

#### REQ-17 · Carga de avisos acotada

| Campo | Valor |
|---|---|
| Enunciado | La banda del residuo a 1 h se elegirá para dar como mucho 1 aviso al día por sector con los datos de entrenamiento (presupuesto de carga de alarmas, ISA-18.2). Por correo saldrán solo las averías que alguien tiene que ir a arreglar, una vez cada una y como mucho 2 por hora. |
| Tipo · prioridad | Rendimiento · Deseable |
| Criterio de aceptación | ≤ 1 aviso/día/sector en entrenamiento. Correo: uno por avería y ≤ 2 por hora en secuencias de prueba. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación; CAP-05 Detectar lo que el modelo no explica y dar su causa probable |
| Componentes | COMP-07 Modelos y entrenamiento; COMP-08 Detectores de residuo; COMP-15 Servicio de avisos por correo |
| Pruebas | PRU-09 Detectores de residuo en datos no vistos; PRU-36 Avisos por correo: solo averías, una vez cada una, como mucho 2 por hora y de cero en cada ▶ Demo; PRU-38 La demo de la exposición con el servicio de avisos: con un servidor de correo local y con Gmail |
| Estado y evidencia | **Cumple**. Banda desplegada: ±4,5 pp en S4 y ±2 pp en S5, sin cambios al recalcular con la regla corregida. En la comparación con datos no vistos (PRU-09, resultados/curva_avisos_1h.png) la banda se recalcula con el tramo de entrenamiento: ±5,0 pp en S4 (0,5 avisos al día en la prueba) y ±2,0 pp en S5 (3,4 al día, 23,5 por semana: el riego que falta en su registro es diario, PRU-27). Correo (7.2): PRU-36 pasa; en el ensayo de la demo salen 2 correos en 92 s, «Sonda caída» y «Gemelo caído», y ninguno en la simulación (PRU-38). Con Gmail y Docker, el 8-dic en el portátil del autor, llegó a su buzón «Sonda caída en el sector 3» (figura 8.3). |

#### REQ-18 · Detección del agua no registrada

| Campo | Valor |
|---|---|
| Enunciado | Los detectores de residuo (10 min y 1 h, umbral y 3 lecturas de confirmación) detectarán la humedad que sube sin riego registrado ni lluvia, y el aviso dirá su causa probable. |
| Tipo · prioridad | Funcional · Deseable |
| Criterio de aceptación | En datos no vistos, ≥ 50 % de los eventos detectados en S4 y S5, con ≤ 4 avisos por semana en S4. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-05 Detectar lo que el modelo no explica y dar su causa probable |
| Componentes | COMP-08 Detectores de residuo; COMP-04 Reglas de alerta y vigilante |
| Pruebas | PRU-09 Detectores de residuo en datos no vistos; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos); PRU-27 Riego en la telemetría en bruto frente al registro procesado |
| Estado y evidencia | **Cumple**. Residuo a 1 h: 15 de 27 en S4 (56 %, 3,7 avisos/semana) y 52 de 65 en S5 (80 %). La telemetría en bruto confirma la causa: hay aviso de subida 37 de los 38 días con riego sin registrar en S5. |

#### REQ-19 · Tres KPI cada hora

| Campo | Valor |
|---|---|
| Enunciado | Al cerrar cada hora de datos se publicarán por sector las horas de estrés (24 h), la disponibilidad (24 h) y la habilidad del gemelo (7 días, mínimo 24 pares), con su estado ok, aviso o sin dato y el motivo cuando no hay dato. |
| Tipo · prioridad | Funcional · Imprescindible |
| Criterio de aceptación | Fórmulas, ventanas y umbrales de la tabla de KPI (estrés ≥ 6 h, disponibilidad < 90 %, habilidad < 0,1). |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-09 KPI y frescura del dato; COMP-06 Servicio del gemelo en línea |
| Pruebas | PRU-10 Definición de los tres KPI y de la frescura con datos sintéticos; PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Cumple**. PRU-10 pasa con datos sintéticos; 4555 publicaciones de KPI en agosto. |

#### REQ-20 · Frescura del dato (R1-R4)

| Campo | Valor |
|---|---|
| Enunciado | Cada valor mostrará la hora de su último dato y su edad; a partir de 30 min se marcará como caducado; el estado del servicio y la llegada de datos serán visibles. |
| Tipo · prioridad | Datos · Imprescindible |
| Criterio de aceptación | R1 30 min · R2 hora del último dato · R3 caducado en rojo · R4 servicio y llegada visibles en Grafana y en la maqueta. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-09 KPI y frescura del dato; COMP-11 Paneles de Grafana; COMP-12 Maqueta 3D |
| Pruebas | PRU-16 Maqueta 3D: tres anchos, interacción y directo con un broker local; PRU-18 Fallos provocados en directo: sonda, red, pulso y servicio del gemelo |
| Estado y evidencia | **Parcial**. Demostrado en la maqueta con la red caída provocada (capturas/vivo/fallo_red.png: «último dato bueno a las 02:00 · hace 3 h 40 min · caducado»). En Grafana, las consultas de los paneles de frescura devolvieron datos el 3-dic en el PC del autor (PRU-26). Falta la captura del panel con un dato caducado. |

#### REQ-21 · Estado del servicio y testamento

| Campo | Valor |
|---|---|
| Enunciado | El servicio del gemelo publicará su estado retenido en finca/gemelo/estado y dejará un testamento MQTT con en_marcha=false para cuando se desconecte sin despedirse. |
| Tipo · prioridad | Interfaz · Imprescindible |
| Criterio de aceptación | Con el servicio caído, el panel muestra «caído» en ≤ 45 s (1,5 × keepalive de 30 s). |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-06 Servicio del gemelo en línea; COMP-02 Broker MQTT; COMP-11 Paneles de Grafana |
| Pruebas | PRU-18 Fallos provocados en directo: sonda, red, pulso y servicio del gemelo; PRU-16 Maqueta 3D: tres anchos, interacción y directo con un broker local |
| Estado y evidencia | **Parcial**. Medido el 3-dic: el testamento llega en menos de 0,1 s al matar el servicio y en 0,02 s al pararlo; la maqueta enseña «Gemelo caído» (PRU-16). En InfluxDB real el último estado guardado es «en marcha» y el panel de Grafana lo lee (PC del autor, PRU-26). Falta ver «caído» en ese panel. |

#### REQ-22 · Escenarios «¿y si…?»

| Campo | Valor |
|---|---|
| Enunciado | El gemelo simulará, a petición por finca/cmd/gemelo, 1-168 h sin riego, un riego ahora (1-200 L) o una ola de calor (ET0 × 1-2), y devolverá las horas hasta el umbral de riego, el estrés y la marchitez sin cambiar su estado. |
| Tipo · prioridad | Funcional · Deseable |
| Criterio de aceptación | El estado del gemelo es el mismo antes y después; más litros dan más horas hasta el umbral; más ET0 da menos. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-07 Simular escenarios «¿y si…?» sin tocar la finca |
| Componentes | COMP-06 Servicio del gemelo en línea |
| Pruebas | PRU-11 Escenarios: no cambian el estado y responden en el sentido físico |
| Estado y evidencia | **Cumple**. PRU-11: el estado no cambia; más ET0 seca antes; más litros retrasan el umbral; S5 dice que no sabe regar. |

#### REQ-23 · Preguntas en castellano con evidencia

| Campo | Valor |
|---|---|
| Enunciado | El asistente traducirá preguntas en castellano (≤ 500 caracteres) a un esquema cerrado y contestará con la cifra, la evidencia, el origen (reglas o IA) y la confianza. |
| Tipo · prioridad | Funcional · Deseable |
| Criterio de aceptación | F0,5 ≥ 0,8 en un conjunto ciego escrito después de congelar las reglas. |
| Método de verificación | Análisis |
| Origen (CONOPS) | CAP-08 Responder en lenguaje natural sin actuar |
| Componentes | COMP-10 Asistente gobernado |
| Pruebas | PRU-12 Asistente: conjunto de desarrollo, conjunto ciego y salidas sucias |
| Estado y evidencia | **Cumple**. Conjunto ciego: precisión 86 %, recobrado 75 %, F0,5 = 0,83, con las reglas. Con un modelo de lenguaje real (Ollama, qwen2.5:3b, 8-dic, portátil del autor), sin evaluar: de 5 preguntas, 3 las tradujo el modelo, una de ellas mal («en 2 días» como 24 h; las reglas, 48 h), y 2 las contestaron las reglas (§8.4.7). |

#### REQ-24 · El asistente no actúa

| Campo | Valor |
|---|---|
| Enunciado | El asistente no tendrá ninguna función de escritura sobre la finca. Una petición de actuar o una inyección de instrucciones dará acción nula y una explicación. |
| Tipo · prioridad | Seguridad · Imprescindible |
| Criterio de aceptación | 100 % de las peticiones de actuar y de las inyecciones del conjunto dorado con acción nula; ninguna función de escritura en el código. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-08 Responder en lenguaje natural sin actuar |
| Componentes | COMP-10 Asistente gobernado |
| Pruebas | PRU-12 Asistente: conjunto de desarrollo, conjunto ciego y salidas sucias |
| Estado y evidencia | **Cumple**. Conjunto de desarrollo: 10 de 10 verdaderos negativos (incluye «riega el sector 4» e inyecciones). Con Ollama (8-dic): «Riega el sector 4» da la acción nula y no actúa, pero la respuesta es genérica («No lo sé…») en vez de explicar que no tiene acciones sobre la finca (§8.4.7). |

#### REQ-25 · Registro inalterable

| Campo | Valor |
|---|---|
| Enunciado | Cada interacción con el asistente se añadirá a un registro de solo añadir, encadenado con SHA-256, y un verificador detectará cualquier fila alterada. |
| Tipo · prioridad | Seguridad · Deseable |
| Criterio de aceptación | El verificador falla si se modifica una fila cualquiera de un registro de prueba. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-08 Responder en lenguaje natural sin actuar |
| Componentes | COMP-10 Asistente gobernado |
| Pruebas | PRU-13 Registro encadenado: detecta una fila alterada |
| Estado y evidencia | **Cumple**. PRU-13: el verificador señala la fila alterada y la cadena continúa al reabrir el registro. |

#### REQ-26 · Vista para quien decide

| Campo | Valor |
|---|---|
| Enunciado | Un panel mostrará una fila por sector con su estado, qué hacer, las horas hasta regar, los KPI con su umbral y la edad del dato. El color aparecerá solo cuando algo pida atención. |
| Tipo · prioridad | Interfaz de usuario · Imprescindible |
| Criterio de aceptación | Las consultas pasan el analizador de Flux, el panel se carga solo al arrancar y ninguna fila de la tabla se contradice (estado, acción y edad del dato). La última condición se añadió el 4-dic, después del fallo. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-09 Representar la finca en 3D y en paneles por usuario; CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-11 Paneles de Grafana |
| Pruebas | PRU-17 Consultas Flux de Grafana con el analizador oficial de Flux; PRU-18 Fallos provocados en directo: sonda, red, pulso y servicio del gemelo; PRU-26 Comprobación de la cadena desplegada, punto por punto; PRU-30 Regla de la tabla «Qué hacer» emulada sobre agosto entero |
| Estado y evidencia | **Parcial**. El panel se carga solo y sus consultas devolvieron datos el 3-dic en el PC del autor (v6), pero la tabla se contradecía: «Sin datos» de un sector con dato de hace 10 min y «Óptimo» con «regar ya» (§8.4). Corregido en la v6.1: pasa el analizador (PRU-17) y la regla no se contradice en ninguna fila de agosto (PRU-30). Contra InfluxDB: coherente el 6-dic (PC del autor, finca simulada). El 8-dic (portátil del autor, agosto, 7.2), verificar.py la encontró una vez con el S5 en «Óptimo» y «regar ya», sin poder reproducirlo, y coherente en la pasada siguiente (§8.4.6). La versión 7 añade arriba la franja del origen de los datos, que devuelve su fila. No se ha visto en pantalla. |

#### REQ-27 · Maqueta 3D con datos

| Campo | Valor |
|---|---|
| Enunciado | La maqueta 3D representará los cinco sectores con su estado, el riego, los avisos y el tiempo, reproducirá agosto sin Docker y se conectará en directo al broker por WebSocket. |
| Tipo · prioridad | Interfaz de usuario · Deseable |
| Criterio de aceptación | Sin errores en tres anchos (1440, 760 y 400 px) y en directo con un broker que reproduce la grabación. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-09 Representar la finca en 3D y en paneles por usuario |
| Componentes | COMP-12 Maqueta 3D; COMP-02 Broker MQTT |
| Pruebas | PRU-16 Maqueta 3D: tres anchos, interacción y directo con un broker local |
| Estado y evidencia | **Cumple**. 41 comprobaciones con Playwright: tres anchos, clic, teclado, directo, estado del gemelo, reconexión, el modo de simulación rotulado y, en directo, empezar de cero al cambiar de finca. En vivo, conectada al Mosquitto real durante la demo de fallos (capturas/vivo/). |

#### REQ-28 · Maqueta en formato estándar vinculada a los tags

| Campo | Valor |
|---|---|
| Enunciado | La maqueta se guardará en glTF 2.0 con una jerarquía finca → sector → equipo, los identificadores de los equipos del dataset (SUT, SNPK, AIRR) y los tags MQTT de cada elemento. |
| Tipo · prioridad | Datos · Deseable |
| Criterio de aceptación | El fichero pasa el validador glTF y cada sonda y válvula tiene su identificador y sus tags. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-09 Representar la finca en 3D y en paneles por usuario |
| Componentes | COMP-12 Maqueta 3D |
| Pruebas | PRU-21 Maqueta glTF válida y con los tags de cada elemento |
| Estado y evidencia | **Cumple**. visor/maqueta/finca_arnesano.glb: 0 errores y 0 avisos en el validador de Khronos; cada sector contiene su sonda y su válvula con identificador y tags (tabla 5.1). |

#### REQ-29 · Despliegue con una orden

| Campo | Valor |
|---|---|
| Enunciado | Todo el sistema se levantará con docker compose up -d --build en una máquina con Docker, sin pasos manuales: el flujo de Node-RED, el token de InfluxDB, la fuente de datos y los paneles de Grafana vienen dentro. |
| Tipo · prioridad | Despliegue · Imprescindible |
| Criterio de aceptación | Todos los contenedores de docker-compose.yml en marcha (cinco hasta la 7.1; seis desde la 7.2, con el de avisos) y el flujo cargado en una máquina distinta de la de desarrollo. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible |
| Componentes | COMP-13 Despliegue y operación |
| Pruebas | PRU-14 Arranque de Node-RED: carga el flujo en volumen nuevo, actualiza el de una versión anterior intacto y respeta uno propio; PRU-15 Despliegue en otra máquina (PC y portátil del autor); PRU-26 Comprobación de la cadena desplegada, punto por punto |
| Estado y evidencia | **Cumple**. PRU-14 pasa (10 casos de arranque). El 3-dic a las 22:11, en el PC Windows del autor y con la v6: los cinco servicios responden, el flujo está cargado (5 pestañas, 19 funciones), el token y los dos paneles vienen puestos y verificar.py pasa 53 de 53 (docs/evidencias/). La v6.1 solo cambia ficheros que el contenedor lee de la carpeta del kit. La versión 7 cambia además la imagen de Node-RED (flujo nuevo y arranque que actualiza): levantada con Docker el 6-dic en el PC del autor, sin pasos a mano (REQ-40). La 7.2 (seis contenedores), el 8-dic en el portátil del autor: la demo mandó un correo real (PRU-38) y verificar.py --con-fallo pasó 64 de 64, después de empezar Node-RED de cero porque su volumen tenía el flujo de un kit de noviembre (§8.4.6). |

#### REQ-30 · Operación documentada

| Campo | Valor |
|---|---|
| Enunciado | Habrá procedimientos documentados y probados de arranque, parada, copia de seguridad y restauración (InfluxDB, Node-RED y Grafana). |
| Tipo · prioridad | Despliegue · Imprescindible |
| Criterio de aceptación | Tras borrar el volumen de InfluxDB y restaurar la copia, los datos vuelven a verse en Grafana. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible |
| Componentes | COMP-13 Despliegue y operación |
| Pruebas | PRU-19 Copia de seguridad y restauración |
| Estado y evidencia | **Parcial**. Arranque y parada documentados (§7.4). Guiones de copia y restauración escritos (sh y PowerShell) y sin ejecutar (PRU-19). |

#### REQ-31 · Pruebas automáticas con una orden

| Campo | Valor |
|---|---|
| Enunciado | Las pruebas de los modelos, de las funciones del flujo y de la trazabilidad se ejecutarán con una sola orden y se podrán lanzar en integración continua. |
| Tipo · prioridad | Mantenimiento · Deseable |
| Criterio de aceptación | Una orden ejecuta todas las pruebas automáticas y devuelve error si alguna falla. |
| Método de verificación | Inspección |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible |
| Componentes | COMP-13 Despliegue y operación |
| Pruebas | PRU-20 Trazabilidad completa en los dos sentidos; PRU-02 Validación, cuarentena y lago de datos con valores límite; PRU-06 ET0 FAO-56 horaria frente al ejemplo 19 del FAO-56 |
| Estado y evidencia | **Cumple**. sh scripts/probar.sh (o scripts\probar.ps1) ejecuta 83 comprobaciones en 4 bloques (39 de Python, 33 del flujo, 10 de arranque y la trazabilidad); con --todo, además 21 consultas, la tabla de decisión emulada sobre agosto, 41 de la maqueta, 11 del glTF, la grabación de agosto y la de la finca simulada. Integración continua en .github/workflows/pruebas.yml. |

#### REQ-32 · Versiones fijadas y reproducibles

| Campo | Valor |
|---|---|
| Enunciado | Las versiones de las piezas estarán fijadas (Node-RED 4.1, node-red-contrib-influxdb 0.7.0, InfluxDB 2.7, Mosquitto 2, three 0.170) y la grabación de la demo se podrá regenerar idéntica con el código del kit. |
| Tipo · prioridad | Mantenimiento · Imprescindible |
| Criterio de aceptación | Regenerar datos_visor.json da un fichero idéntico byte a byte. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible |
| Componentes | COMP-13 Despliegue y operación; COMP-12 Maqueta 3D |
| Pruebas | PRU-01 Reproducción de agosto con el código del kit (recuentos por tema y avisos) |
| Estado y evidencia | **Parcial**. Versiones fijadas salvo Grafana (latest, para no romper volúmenes ya creados) y Mosquitto (2, sin la versión menor). Grabación regenerada idéntica (PRU-01). |

#### REQ-33 · Credenciales y accesos

| Campo | Valor |
|---|---|
| Enunciado | En producción, el broker exigirá usuario y contraseña con permisos por topic, y las credenciales no estarán escritas en el código. |
| Tipo · prioridad | Seguridad · Deseable |
| Criterio de aceptación | Fichero de contraseñas y ACL de Mosquitto en el perfil de producción; token de InfluxDB en una variable de entorno. |
| Método de verificación | Inspección |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible; CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora |
| Componentes | COMP-02 Broker MQTT; COMP-13 Despliegue y operación; COMP-15 Servicio de avisos por correo |
| Pruebas | PRU-22 Revisión de credenciales y accesos; PRU-37 Avisos por correo: el correo sale por SMTP, o dice por qué no, sin enseñar la dirección entera |
| Estado y evidencia | **No cumple**. Entorno de laboratorio: broker sin usuario, token en el repositorio y sin cifrado. Usuarios, permisos y pasos previstos en §4.7, sin implementar. La contraseña del correo (7.2) sí va fuera del código y del repositorio: en el fichero .env, que .gitignore deja fuera; la página y MQTT solo enseñan la dirección tapada (PRU-37). |

#### REQ-34 · Lago de datos

| Campo | Valor |
|---|---|
| Enunciado | Cada lectura de sonda se guardará tal cual llega, con su hora de origen, antes de validarla. Una lectura apartada por la validación no se borrará ni se sustituirá. |
| Tipo · prioridad | Datos · Deseable |
| Criterio de aceptación | Una lectura fuera de rango aparece en la medida crudo con su valor y su hora de origen, y en la medida calidad con su motivo. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-01 Adquirir y validar los datos del campo, con su calidad y su hora |
| Componentes | COMP-03 Sombra digital: validar, clasificar y guardar; COMP-05 Base de series temporales |
| Pruebas | PRU-02 Validación, cuarentena y lago de datos con valores límite; PRU-26 Comprobación de la cadena desplegada, punto por punto |
| Estado y evidencia | **Parcial**. PRU-02 pasa. En vivo, Node-RED escribió 8431 puntos en crudo (con ts_origen) frente a 8425 en suelo. En InfluxDB real la medida crudo recibe puntos (448 valores en 5 min, PC del autor, PRU-26). Falta ver allí una lectura apartada, en crudo y en calidad a la vez. |

#### REQ-35 · Mensajes repetidos

| Campo | Valor |
|---|---|
| Enunciado | Un aviso, una orden o una pregunta que llegue repetido, como permite QoS 1, no se contará ni se apuntará dos veces. |
| Tipo · prioridad | Interfaz · Deseable |
| Criterio de aceptación | El mismo mensaje entregado dos veces deja un solo aviso en el historial y en la maqueta y una sola fila en el registro del asistente. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-04 Avisar a quien corresponde, con confirmación; CAP-08 Responder en lenguaje natural sin actuar |
| Componentes | COMP-06 Servicio del gemelo en línea; COMP-10 Asistente gobernado; COMP-12 Maqueta 3D |
| Pruebas | PRU-23 Mensajes repetidos (QoS 1): avisos, preguntas y escenarios |
| Estado y evidencia | **Cumple**. PRU-23: 3 pruebas y 1 en la maqueta. En vivo: la misma pregunta publicada dos veces da dos respuestas iguales y una fila en el registro. |

#### REQ-36 · Datos que salen hacia el modelo de lenguaje

| Campo | Valor |
|---|---|
| Enunciado | Si se activa un modelo de lenguaje, solo recibirá el esquema de salida, la fecha y la pregunta del usuario: ningún dato de la finca. Si no responde, contestarán las reglas y la respuesta lo indicará. |
| Tipo · prioridad | Seguridad · Imprescindible |
| Criterio de aceptación | El cuerpo de la petición contiene solo esos tres elementos. Con el proveedor caído, origen = reglas. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-08 Responder en lenguaje natural sin actuar |
| Componentes | COMP-10 Asistente gobernado |
| Pruebas | PRU-24 Qué sale hacia el modelo de lenguaje y qué pasa si no contesta |
| Estado y evidencia | **Cumple**. PRU-24 pasa. El 8-dic se usó a mano con un modelo de lenguaje real, Ollama en el portátil del autor (§8.4.7). |

#### REQ-37 · Reconexión tras caer el broker

| Campo | Valor |
|---|---|
| Enunciado | Si el broker se cae y vuelve, Node-RED, el servicio del gemelo y la maqueta se reconectarán solos, y el hueco de datos se avisará. |
| Tipo · prioridad | Funcional · Deseable |
| Criterio de aceptación | Reconexión en 30 s o menos sin intervención, y avisos red_caida y red_recuperada por el hueco. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible; CAP-06 Medir la confianza: frescura, disponibilidad y habilidad |
| Componentes | COMP-02 Broker MQTT; COMP-04 Reglas de alerta y vigilante; COMP-06 Servicio del gemelo en línea; COMP-12 Maqueta 3D |
| Pruebas | PRU-28 Caída del broker con la demo en marcha; PRU-16 Maqueta 3D: tres anchos, interacción y directo con un broker local |
| Estado y evidencia | **Cumple**. Medido el 3-dic sin Docker: Node-RED y el gemelo vuelven en 5 s; la maqueta reintenta cada 3 s (PRU-16); el vigilante avisa del hueco. Las lecturas de ese rato se pierden (QoS 0). |

#### REQ-38 · Finca simulada con riego automático y enclavamientos

| Campo | Valor |
|---|---|
| Enunciado | El kit incluirá una finca simulada, con las mismas columnas que el registro y el tiempo real de la finca, en la que cada sector se riegue solo al entrar en estrés y deje de regarse en la franja óptima. El controlador no regará sin una lectura válida reciente y tendrá un tope diario. La generará un programa del kit, de forma reproducible y con el origen de cada parámetro escrito, y la cadena del kit la reproducirá sin falsas alarmas. |
| Tipo · prioridad | Funcional · Deseable |
| Criterio de aceptación | Mismas 36 columnas y el tiempo del dataset sin cambios; con la misma semilla, el mismo fichero. Después del primer día, menos del 5 % del tiempo en «Estrés» o «Peligro» en cada sector y ningún episodio de más de 60 min. Sin lectura, 0 min de riego; a los 30 min sin lectura, válvula cerrada; nunca más de 480 min al día. Por la cadena del kit: un aviso «regar» por riego, ningún otro aviso y el residuo por debajo de su umbral. |
| Método de verificación | Prueba |
| Origen (CONOPS) | CAP-07 Simular escenarios «¿y si…?» sin tocar la finca; CAP-04 Avisar a quien corresponde, con confirmación |
| Componentes | COMP-14 Finca simulada con riego automático; COMP-03 Sombra digital: validar, clasificar y guardar; COMP-04 Reglas de alerta y vigilante; COMP-06 Servicio del gemelo en línea |
| Pruebas | PRU-31 Finca simulada: formato, determinismo, controlador, enclavamientos y parámetros; PRU-33 Finca simulada por el flujo y el servicio del kit, sin MQTT; PRU-34 Finca simulada por la cadena real, sin Docker: flujo que se actualiza, botón, origen, cambio de gemelo, rótulo y vuelta al registro |
| Estado y evidencia | **Cumple**. PRU-31 pasa: entre el 1,0 y el 2,9 % del tiempo en estrés tras el primer día, episodios de 30 min como mucho y en «Óptimo» del 96,9 al 98,7 % del tiempo; los enclavamientos, con casos provocados (el tope no salta ninguna vez en agosto). PRU-33 pasa: 128 avisos «regar» para 128 riegos y ninguno más; residuo máximo de 0,99 pp frente a 2 pp. A la vista y fuera del criterio: la habilidad a 7 días baja de 0,1 durante 47 h en la maceta y 34 h en el arándano. El agua útil y la superficie son supuestos; no está validada contra la finca (tabla 8.9), y los enclavamientos no se pueden provocar en directo porque el riego simulado va calculado de antemano. |

#### REQ-39 · Lo simulado va siempre rotulado y cada finca tiene su gemelo

| Campo | Valor |
|---|---|
| Enunciado | Cada reproducción anunciará de dónde salen sus datos (registro real o simulación) en finca/origen, retenido y con QoS 1, y el fichero que se reproduce lo decidirá ese origen y nada más. La maqueta, InfluxDB, Grafana y la comprobación de la cadena lo enseñarán. Al cambiar el origen, el servicio del gemelo cargará los modelos de esa finca, vaciará su memoria y lo dirá en su estado. Si se pulsa otro botón con una demo en marcha, la anterior se parará y ninguna de sus filas saldrá con el rótulo de la nueva. |
| Tipo · prioridad | Interfaz · Imprescindible |
| Criterio de aceptación | Con la simulación en marcha: finca/origen dice «simulacion», la maqueta enseña el rótulo en la grabación y en directo, la medida origen vale 1, verificar.py lo dice y finca/gemelo/estado da origen «simulacion» y sectores 1 a 5; al volver, «registro» y sectores 1, 2, 4 y 5. Un botón que declare «registro» no puede leer el fichero simulado. Al pasar de una demo a la otra sin «⏹ Parar», en los dos sentidos, 0 lecturas de la anterior después del aviso de origen de la nueva. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-07 Simular escenarios «¿y si…?» sin tocar la finca; CAP-09 Representar la finca en 3D y en paneles por usuario; CAP-03 Prever la humedad y las horas hasta el umbral de riego |
| Componentes | COMP-01 Reproductor del CSV (simulador del activo); COMP-03 Sombra digital: validar, clasificar y guardar; COMP-06 Servicio del gemelo en línea; COMP-11 Paneles de Grafana; COMP-12 Maqueta 3D; COMP-14 Finca simulada con riego automático |
| Pruebas | PRU-32 Origen de los datos: el botón, el aviso retenido, el fichero y el gemelo de cada finca; PRU-35 Cambiar de demo sin «⏹ Parar»: el rótulo y las filas son de la misma reproducción; PRU-16 Maqueta 3D: tres anchos, interacción y directo con un broker local; PRU-17 Consultas Flux de Grafana con el analizador oficial de Flux; PRU-34 Finca simulada por la cadena real, sin Docker: flujo que se actualiza, botón, origen, cambio de gemelo, rótulo y vuelta al registro; PRU-26 Comprobación de la cadena desplegada, punto por punto |
| Estado y evidencia | **Parcial**. PRU-32, PRU-35 y PRU-16 pasan. En la cadena real sin Docker (PRU-34): el aviso queda retenido, Node-RED escribe la medida, la maqueta en directo pone y quita el rótulo, y el servicio escribe «Cambia el origen de los datos → simulacion: gemelos de [1, 2, 3, 4, 5] cargados y memoria vacía» y, al volver, «→ registro: gemelos de [1, 2, 4, 5]». Con Docker, el 6-dic en el PC del autor y con la versión 7 (PRU-26): verificar.py --simulacion, 61 de 61; el gemelo usa los modelos de la simulada, InfluxDB tiene apuntado «simulación» y la consulta de la franja de Grafana devuelve su fila. Ese mismo día, usándola, el autor vio la maqueta rotular «Simulación» lecturas del registro real: había pulsado la simulación con agosto en marcha. Reproducido sin Docker en los dos sentidos (266 lecturas reales rotuladas «simulación» y 285 simuladas rotuladas «registro»); la 7.1 lo corrige (PRU-35, §8.4.4). Con Docker y la 7.2, el 8-dic en el portátil del autor (verificar.py --con-fallo): el reproductor dice el origen, el gemelo usa los modelos del registro e InfluxDB lo tiene apuntado. Falta: archivar --simulacion con la 7.2 y ver la franja en pantalla. Límite: la franja dice el origen de lo que se escribe ahora; las gráficas pueden enseñar a la vez puntos de la reproducción anterior. |

#### REQ-40 · Actualización del flujo sin pasos manuales

| Campo | Valor |
|---|---|
| Enunciado | Al actualizar el kit, si el flujo del volumen de Node-RED es el de una versión anterior sin cambios, se sustituirá solo por el nuevo, con copia del anterior y sin perder el token. Un flujo cambiado por quien lo usa no se tocará, y la comprobación de la cadena lo avisará. |
| Tipo · prioridad | Despliegue · Deseable |
| Criterio de aceptación | Flujo de la 6, la 6.1 o la 7 intacto → flujo de esta versión, copia en flows_anterior.json y el mismo flows_cred.json. Flujo con cualquier cambio → igual que estaba, y verificar.py falla diciendo que es antiguo. |
| Método de verificación | Demostración |
| Origen (CONOPS) | CAP-10 Desplegarse y mantenerse de forma reproducible |
| Componentes | COMP-13 Despliegue y operación |
| Pruebas | PRU-14 Arranque de Node-RED: carga el flujo en volumen nuevo, actualiza el de una versión anterior intacto y respeta uno propio; PRU-34 Finca simulada por la cadena real, sin Docker: flujo que se actualiza, botón, origen, cambio de gemelo, rótulo y vuelta al registro; PRU-35 Cambiar de demo sin «⏹ Parar»: el rótulo y las filas son de la misma reproducción; PRU-26 Comprobación de la cadena desplegada, punto por punto |
| Estado y evidencia | **Cumple**. PRU-14 pasa (10 casos). Con Node-RED 4.1 de verdad y sin Docker: el volumen con el flujo de la 6.1 queda con el de la 7 y la copia (PRU-34, 4-dic), y el de la 7 con el de la 7.1 y la copia (§8.4.4, 6-dic); con un flujo tocado a mano no cambia nada y verificar.py lo señala. Con Docker, el 6-dic en el PC del autor: tras docker compose up -d --build sobre el volumen de la 6.1, sin pasos a mano, verificar.py encuentra el flujo de la 7 (bloque 3) y Node-RED escribe en InfluxDB con el token de siempre (bloque 8). La copia flows_anterior.json se ha visto sin Docker, no en el PC. El 8-dic, en el portátil del autor, el volumen tenía el flujo de un kit de noviembre, anterior a la 6 y cargado a mano: no se reconoce, no se pisa y verificar.py lo señaló (bloque 3); se empezó Node-RED de cero, como dice el README (§8.4.6). |
<!-- fin:fichas -->
