# 3. Arquitectura y documento de diseño

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A3 · Documento de diseño | 1.5 | 8-dic-2026 | Iago Casalderrey Casalderrey |

Este capítulo es el documento de diseño. Sigue la estructura mínima de la guía (su apartado 10.4) [22], con sus
ocho apartados en su orden. Explica cómo está hecho el gemelo y, sobre todo, **por qué está hecho así**: cada
decisión de diseño lleva la alternativa que se descartó y el motivo (§3.3.2). Lo que aquí se describe es lo que hay
en el repositorio, y la coincidencia se comprueba con pruebas (§3.7).

## 3.1 Alcance

**Identificación.** Gemelo digital del riego de la finca experimental de Arnesano (Lecce, Italia). Kit
`kit-finca`, versión 7.2, en <https://github.com/Iago-UIE/kit_finca_arnesano>.

**Visión general del sistema.** Una sombra digital de cinco sectores de riego, cada uno con su sonda de humedad y
su válvula. Reproduce por MQTT el registro real de 2025 como si los sensores midieran ahora. Node-RED valida,
guarda y avisa. Un servicio en Python calcula con los modelos lo que debería pasar, prevé y diagnostica. Grafana,
una maqueta 3D, un asistente en castellano y unos avisos por correo se lo entregan a quien programa el riego, que es
quien decide. Se despliega con Docker Compose, en seis contenedores.

**Visión general del documento.** §3.2, documentos de referencia. §3.3, las decisiones que afectan a todo el
sistema. §3.4, la arquitectura y sus componentes. §3.5, cómo se ejecuta: los flujos. §3.6, las interfaces. §3.7, a
qué componente se asigna cada requisito y cómo se comprueba que lo construido es lo diseñado. §3.8, lo que el
diseño no resuelve y las siglas.

## 3.2 Documentos de referencia

- Concepto de operación (capítulo 1) y especificación de requisitos (capítulo 2), de los que sale este diseño.
- Especificación de interfaces y catálogo de tags (capítulo 4), maqueta (capítulo 5), fichas de modelo
  (capítulo 6), código y despliegue (capítulo 7) y verificación (capítulo 8).
- Guía para la construcción de un gemelo digital [22] y rúbrica del proyecto [17].
- Dataset de la finca [8]; MQTT 3.1.1 [14]; glTF 2.0 [15]; ISO 23247 [16]; FAO-56 [4]; ISA-18.2 [9].

## 3.3 Decisiones de diseño del sistema

La guía pide aquí las decisiones que afectan a todo el sistema. La tabla 3.1 dice dónde está cada una; los
principios están en §3.3.1, las decisiones con su alternativa descartada en §3.3.2, el reparto entre borde y nube
en §3.3.3 y la seguridad en §3.3.4.

*Tabla 3.1. Las decisiones de sistema que pide la guía (apartado 10.4) y dónde están. Fuente: elaboración propia.*

| Decisión de sistema | Qué se ha decidido | Dónde |
|---|---|---|
| Infraestructura | Un PC con Docker; seis contenedores con versiones fijadas y el flujo de Node-RED dentro de la imagen | §3.4.3, D-15, capítulo 7 |
| Seguridad | Laboratorio: broker sin usuario y sin cifrado (REQ-0033, no se cumple); la contraseña del correo, fuera del repositorio. Diseño por zonas y conductos, sin ningún conducto que escriba en el campo | §3.3.4 y §4.7 |
| Roles | Previstos para producción, sin implementar: un usuario del broker por servicio, con permiso solo para sus temas, y tokens de InfluxDB de solo escritura y de solo lectura | §4.7 (tabla 4.10) |
| Elementos estándar | Código abierto y formatos abiertos: MQTT, InfluxDB, Grafana, glTF, JSON | D-02, D-04, D-13 |
| Red | Una sola red en el laboratorio; cuatro zonas en el diseño para producción | §3.3.4 |
| Orientación a servicios | Cada capacidad, un servicio con su interfaz; los servicios solo conocen el bus | §3.3.1 y tabla 3.8 |
| Sincronización de la hora y de los datos | Toda la lógica usa la hora del dato (`ts`); cada finca, su gemelo | D-14, D-21, §4.5 |
| Interfaz humano-máquina | Dos paneles (decidir y técnico), maqueta 3D, asistente y correo | D-05, D-11, D-13, D-24 |
| Calidad de servicio | Avisos y órdenes con QoS 1; cada aviso, una vez por episodio | D-16, §4.6 |
| Almacenamiento y procesamiento | Lago de datos antes de validar; InfluxDB; una lectura inválida se guarda marcada | §3.3.1, D-04, D-17 |

### 3.3.1 Principios de diseño

*Tabla 3.2. Principios de la guía y cómo se aplican. Fuente: elaboración propia.*

| Principio | Cómo se aplica | Dónde se comprueba |
|---|---|---|
| Orientación a servicios | Cada capacidad del CONOPS la entrega un servicio con una interfaz declarada (un tema MQTT o una dirección web). Los servicios no se conocen entre sí: solo conocen el bus de mensajes | Tabla 3.8 y capítulo 4 |
| Un único conector por sistema externo | El **reproductor** (Node-RED, pestaña 1) es la única pieza que sabe de dónde vienen los datos. Publica lo que publicarían la plataforma IoT del ensayo y el servicio meteorológico. Para conectar la plataforma real solo habría que cambiar esa pieza | `Publicar como sensores` es la única función que lee el CSV |
| Lago de datos antes del procesamiento | Cada lectura de sonda se guarda tal cual llega, con su hora de origen, **antes** de validarla (medida `crudo`). Lo que la validación aparta se guarda además con su motivo (medida `calidad`). Nada se borra ni se rellena | PRU-02; en la prueba en vivo, 8431 lecturas en `crudo` frente a 8425 en `suelo` |
| El borde decide lo urgente | La validación y las reglas de aviso viven junto al broker (Node-RED) y siguen funcionando si se cae el servicio de los modelos | PRU-18: con el gemelo parado, Node-RED sigue avisando |
| Un dato, un dueño | Las reglas son de Node-RED; las cuentas de los modelos, del servicio en Python; las definiciones de los KPI, de `kpis.py`; las bandas de residuo, de `gemelo.json` | La maqueta y el servicio se graban y se prueban con el mismo código (PRU-01) |
| Decir lo que no se sabe | Cada valor lleva la edad de su dato; el gemelo publica su habilidad y contesta «no lo sé» cuando el modelo no vale | REQ-0020, REQ-0022 y REQ-0023 |

### 3.3.2 Decisiones de diseño y alternativas descartadas

*Tabla 3.3. Decisiones de diseño, alternativa descartada y motivo. Fuente: elaboración propia; las cifras salen
de `python/resultados/` y del capítulo 8.*

| ID | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D-01 | El activo es el **registro real** de una finca, reproducido | Sensores propios (propuesta de la S01) o datos sintéticos | Sin cultivo ni temporada no hay nada que medir. Los datos reales traen lo que un simulador no trae: una sonda muerta, cortes de red y riegos que faltan en el registro. Coste: no se puede actuar |
| D-02 | **MQTT** como único bus y un solo conector | Consultar la plataforma por HTTP cada cierto tiempo; OPC UA | Publicar y suscribir desacopla: la maqueta, el gemelo y Node-RED escuchan lo mismo sin conocerse. MQTT da entrega con acuse y testamento. OPC UA es de autómatas, no de sondas de campo |
| D-03 | **Reglas en Node-RED y modelos en Python**, en contenedores distintos | Todo en Node-RED o todo en Python | Las reglas tienen que seguir avisando si se cae el modelo. Los modelos necesitan NumPy. El flujo visual lo puede leer quien mantenga la finca |
| D-04 | **InfluxDB 2.7 con Flux** | InfluxDB 1.x, TimescaleDB, ficheros | Series temporales con etiquetas y la misma pila que la práctica de Helsinki. Flux permite calcular «qué hacer» en la consulta. Riesgo aceptado: Flux está en mantenimiento y no existe en InfluxDB 3 [20] (§8.6) |
| D-05 | **Dos paneles**: uno para decidir y otro técnico | Un solo panel con todo | Quien riega no necesita residuos. Quien mantiene el modelo, sí (S12) |
| D-06 | **Física y SINDy** en vez de aprendizaje automático puro | *Gradient boosting* con las mismas entradas | A 72 h el modelo puro se equivoca en 22,6 pp en el arándano; SINDy, en 0,74 pp. Con pocos datos, el modelo puro no extrapola |
| D-07 | **Un modelo por sector**, el que gana en su validación | El mismo modelo para todos | SINDy gana en el arándano (habilidad 0,58). En el calabacín gana el balance con recalibración, y aun así apenas mejora a la persistencia (0,06) |
| D-08 | La **PINN solo fuera de línea**, para rellenar huecos | PINN dentro del servicio | Entrenarla tarda minutos y exige PyTorch en el contenedor. Solo aporta donde faltan datos (1,21 pp frente a 2,62 de la interpolación) |
| D-09 | Detección por **umbral y confirmación en dos escalas** (10 min y 1 h) | EWMA, CUSUM, Isolation Forest | EWMA detecta todo, pero con 114 avisos por semana en S5. Isolation Forest da 31. CUSUM degenera porque la sonda mide de punto en punto (§6.6) |
| D-10 | Tres KPI con fuente de datos | KPI de eficiencia del agua (kg por m³) y objetivo de ahorrar un 20 % | El dataset no trae cosecha ni superficie. Un KPI sin dato es una promesa |
| D-11 | El modelo de lenguaje **traduce** la pregunta y el gemelo **calcula** | Un modelo de lenguaje que responda con los datos, o un agente con herramientas | No puede inventar una cifra porque no la calcula. No recibe datos de la finca (PRU-24). Es opcional: sin él responden unas reglas |
| D-12 | **Recomendar con una persona en el lazo** | Abrir las válvulas automáticamente | No hay válvula a la que mandar, los modelos no saben dosificar y un riego equivocado cuesta más que uno tardío (§1.7). El lazo cerrado se enseña solo sobre una finca simulada (D-19) |
| D-13 | Maqueta 3D propia en **un solo HTML**, exportable a glTF | Unity, Blender o un visor BIM | Se abre con doble clic, escucha el mismo bus por WebSocket y pesa 3,0 MB con las dos grabaciones dentro. El glTF da el formato estándar (capítulo 5) |
| D-14 | Toda la lógica usa **la hora del dato** (`ts`), no la del ordenador | Usar la hora de llegada | Funciona igual a velocidad real que acelerado, y un retraso de la red no cambia el resultado. En la demo en vivo InfluxDB guarda además la hora de llegada, para poder verla en «últimos 30 minutos» (§4.5) |
| D-15 | **Versiones fijadas** y Node-RED con su flujo dentro de la imagen | `latest` e importar el flujo a mano | El 23-nov el despliegue falló por las dos cosas (§7.7) |
| D-16 | Cada aviso salta **una vez por episodio**, tras 3 lecturas, y se rearma con histéresis | Avisar en cada lectura fuera de umbral | Carga de alarmas [9]: en agosto, solo la regla de regar saltaría 12 098 veces en vez de 43 |
| D-17 | Una lectura inválida **se guarda marcada**; no se borra ni se rellena | Borrarla o repetir el último valor | Un hueco borrado no se distingue de una sonda parada. Un valor repetido es un dato que nadie midió (S04) |
| D-18 | En la vista para quien decide, **el aviso dice cuándo empezó un fallo y los datos dicen si sigue**: «Sin datos» dura hasta la primera lectura posterior al aviso | Fiarse del último aviso de cada sector (así estaba hasta el 3-dic) | La vuelta de una sonda puede ir dentro de un aviso de red y no traer aviso propio. Con la regla antigua, S1 salía «Sin datos» en el 71 % de agosto con lecturas recientes (§8.4.1) |
| D-19 | El lazo cerrado se enseña sobre una **finca simulada**, calculada de antemano y reproducida como el registro | Abrir válvulas reales; o un simulador en línea que respondiera a órdenes de Node-RED | Lo primero no se puede (D-12). Lo segundo sería más fiel, pero es otro servicio con su propio estado que probar; reproducir un CSV usa la cadena ya probada tal cual y sale idéntico cada vez. Coste: los fallos provocados no cambian el riego simulado (§6.11) |
| D-20 | **El origen de los datos viaja con ellos**: el reproductor lo anuncia retenido y la maqueta, la base de datos, los paneles y la comprobación lo enseñan. El fichero lo decide el origen | Decirlo solo en la documentación, o rotular solo la maqueta | Un dato simulado que parece real es peor que no tener dato. Tiene que verse en cualquier pantalla, también para quien llega tarde (por eso retenido), y no depender de que alguien se acuerde |
| D-21 | **Cada finca, su gemelo**: al cambiar el origen, el servicio cambia de modelos y vacía la memoria | Usar sobre la finca simulada el gemelo entrenado con la real | Los modelos reales no conocen el riego del arándano ni tienen modelo para el S3: darían alarmas que no son de la simulación. Y mezclar lecturas de las dos fincas falsearía los KPI de 24 h y de 7 días |
| D-22 | El flujo de Node-RED **se actualiza solo** si es el de una versión anterior sin tocar (se reconoce por una huella de su contenido) | Borrar el volumen a mano en cada versión | El 4-dic hubo que hacerlo a mano, y un flujo antiguo con el resto nuevo falla sin avisar. Un flujo cambiado por quien lo usa no se pisa, y se guarda copia del sustituido |
| D-23 | **Cada ▶ para la demo que esté en marcha**, y una fila de otra reproducción no se publica (versión 7.1) | Dejar que la segunda demo espere en la cola de la primera, que era lo que hacía la 7; o mandar el origen en cada mensaje en vez de anunciarlo | El 6-dic, usándolo, el rótulo y los datos fueron de fincas distintas: la segunda demo se anunciaba al pulsar y sus filas salían hasta 18 minutos después (§8.4.4). Parar la anterior hace verdad el anuncio sin cambiar ningún mensaje; llevar el origen en cada punto queda como límite (tabla 8.11) |
| D-24 | **Las averías llegan por correo, desde un servicio aparte y con presupuesto**: solo lo que alguien tiene que ir a arreglar, una vez cada avería y como mucho 2 por hora (versión 7.2) | Mandar todas las alertas; un SMS; o mandarlo desde Node-RED con un nodo de correo | Un correo por cada «Regar» o por cada caída de red (siete en agosto, que vuelven solas) se deja de leer: es el mismo presupuesto de carga de alarmas que el residuo a 1 h (ISA-18.2). El SMS necesita una pasarela de pago; el correo es gratis con una contraseña de aplicación. Aparte del gemelo, «Gemelo caído» sale aunque se caiga; con `smtplib` no hay paquetes nuevos ni contraseñas en el flujo |

### 3.3.3 Qué vive en el borde y qué podría vivir en la nube

En el proyecto todo corre en una máquina, pero el reparto está pensado para separarse.

*Tabla 3.4. Dónde debe vivir cada función. Fuente: elaboración propia.*

| Función | Ventana | Dónde | Motivo |
|---|---|---|---|
| Validar la lectura y guardarla en bruto | Cada lectura | Borde | Sin esto no hay dato fiable, haya o no conexión con la nube |
| Reglas: regar, peligro, riego sin efecto, sonda, sin datos, red caída | 10 a 30 min | Borde | Tienen que avisar aunque se pierda la conexión exterior |
| Modelos, residuo, KPI, escenarios | Minutos a horas | Borde o nube | Informan y recomiendan. Si faltan, el borde sigue avisando (PRU-18) |
| Histórico, paneles, entrenamiento | Horas a meses | Nube | No tienen plazo |
| Abrir o cerrar una válvula | — | No existe | Si existiera, la orden la decidiría el borde: la nube propone y el borde dispone |

### 3.3.4 Seguridad: zonas y conductos

El entorno es de laboratorio: una sola red, broker sin usuario y token en el repositorio (REQ-0033, no cumplido).
El diseño para producción separa cuatro zonas. **Campo**: sondas, válvulas y pasarela. **Borde**: broker y
Node-RED. **Plataforma**: InfluxDB, Grafana y servicio del gemelo. **Exterior**: navegadores y, si se usa, el
modelo de lenguaje. Los conductos son tres: campo → borde por MQTT con usuario por dispositivo y permiso solo de
publicar en sus temas; borde → plataforma por la red interna; plataforma → exterior solo de lectura. **No hay
ningún conducto que escriba en el campo.** El detalle y lo que falta están en §4.7.

## 3.4 Diseño de la arquitectura

### 3.4.1 Arquitectura por capas

![Figura 3.1. Arquitectura por capas del gemelo del riego.](figuras/arquitectura.svg)

*Figura 3.1. Arquitectura por capas: del activo a los usuarios, con el lazo de retorno a través de una persona.
Fuente: elaboración propia.*

Los datos bajan por la figura. El **activo** es la finca; aquí lo representa su registro real de 2025. El
**conector** lo publica por MQTT. La **plataforma de datos** guarda cada lectura en bruto, aparta lo imposible,
clasifica el estado de cada sector y lo guarda todo en InfluxDB. Los **modelos** calculan lo que debería pasar y
lo comparan con lo que pasa. Los **servicios** entregan el resultado a cada usuario: avisos, paneles, maqueta,
asistente y escenarios. La línea discontinua es el lazo de retorno: el gemelo recomienda y una persona decide.

### 3.4.2 Qué es real y qué es simulado

*Tabla 3.5. Qué es real y qué es simulado en el proyecto. Fuente: elaboración propia.*

| Pieza | Real o simulado | Detalle |
|---|---|---|
| Medidas de las sondas, estado de las válvulas, clima del invernadero | **Real** | Registro de la finca de Arnesano de febrero a septiembre de 2025 [8]: 33 259 filas, una cada 10 min |
| Meteorología | **Real, de reanálisis** | ERA5 servido por Open-Meteo [12] para las coordenadas de la finca. No hay estación meteorológica en la finca |
| Litros de riego | **Calculados** | Minutos de válvula abierta × caudal nominal (1,1 L/min; 0,4 en S5). No hay caudalímetro |
| Llegada «en directo» de los datos | **Simulada** | El reproductor publica el registro a 200 ms por fila (10 min de finca cada 0,2 s) |
| Fallos de la demo (sonda desconectada o congelada, red caída, pulso de agua) | **Provocados** | Cinco botones cambian lo que publica el reproductor. No tocan el registro |
| Broker, validación, reglas, base de datos, modelos, paneles, maqueta, asistente | **Real** | Programas en marcha que no saben que el origen es una reproducción |
| Actuación sobre las válvulas | **No existe** | El gemelo no manda nada a la finca (§1.7) |
| Finca simulada con riego automático (versión 7) | **Simulada, y rotulada** | La humedad y el riego de los cinco sectores se calculan con el tiempo real de agosto, un suelo simulado y un controlador (§6.11). Se reproduce por la misma cadena con su propio botón, y en todas las pantallas dice que es una simulación (REQ-0039). El riego lo decide el simulador, no la cadena |
| Plano y medidas de la finca en la maqueta 3D | **Esquemático** | El dataset no publica el plano. La maqueta respeta el número de sectores, los equipos y sus identificadores |

### 3.4.3 Descomposición en hardware y software

**Hardware del activo** (según el dataset [8]; no publica marca, modelo ni firmware): por sector, una sonda de
humedad del suelo (`SUT0000n`) con conductividad y pH (`SNPK0000n`) y una válvula de riego (`AIRR0000n`); una
unidad de fertirrigación compartida (`AFIRR00001`); sensores de temperatura y humedad del aire dentro y fuera del
invernadero (`STI`, `SUI`, `STE`, `SUE`), y la pasarela que lo envía todo a la plataforma del ensayo.

**Hardware del gemelo**: un PC con Docker (4 GB de RAM libres). No necesita nada más.

*Tabla 3.6. Componentes de software. Fuente: repositorio (recuento del 4-dic-2026, versión 7).*

| ID | Componente | Tecnología y versión | Tamaño | Contenedor |
|---|---|---|---|---|
| COMP-01 | Reproductor (simulador del activo y conector) | Node-RED 4.1, pestaña 1 | 98 nodos y 20 funciones (480 líneas de JavaScript) en todo el flujo | `finca-nodered` |
| COMP-02 | Broker MQTT | Eclipse Mosquitto 2 | Un fichero de configuración | `finca-mosquitto` |
| COMP-03 | Sombra digital: lago, validación, estado | Node-RED, pestaña 2 | — | `finca-nodered` |
| COMP-04 | Reglas de alerta y vigilante | Node-RED, pestaña 3 | — | `finca-nodered` |
| COMP-05 | Base de series temporales | InfluxDB 2.7, bucket `finca` | 13 medidas | `finca-influxdb` |
| COMP-06 | Servicio del gemelo en línea | Python 3.12, NumPy, paho-mqtt | 5240 líneas de Python en total (COMP-06 a 10, COMP-14 y sus guiones) | `finca-gemelo` |
| COMP-07 | Modelos y entrenamiento | pandas, SciPy, PySINDy, PyTorch, scikit-learn | Fuera de línea | — |
| COMP-08 | Detectores de residuo | Python y Node-RED, pestaña 4 | — | los dos |
| COMP-09 | KPI y frescura | Python | — | `finca-gemelo` |
| COMP-10 | Asistente gobernado | Python y Node-RED, pestaña 5 | — | los dos |
| COMP-11 | Paneles | Grafana, 2 paneles y 21 consultas Flux | Aprovisionados desde el repositorio | `finca-grafana` |
| COMP-12 | Maqueta 3D | three.js 0.170, un solo HTML de 3,0 MB (lleva dentro las dos grabaciones) | 1837 líneas | — (navegador) |
| COMP-13 | Despliegue y operación | Docker Compose, guiones de copia y de pruebas | — | — |
| COMP-14 | Finca simulada con riego automático | Python (NumPy y pandas): simulador, controlador y evaluación | Un CSV de 5 436 filas y un JSON con su gemelo | Fuera de línea; el CSV lo reproduce `finca-nodered` |
| COMP-15 | Servicio de avisos por correo (versión 7.2) | Python 3.12: `smtplib` de la biblioteca estándar y paho-mqtt | 468 líneas de Python y una página de 150 | `finca-avisos` |

## 3.5 Concepto de ejecución

*Tabla 3.7. Recorrido de una lectura, con el tiempo medido en la reproducción completa de agosto del 3-dic-2026
(113 018 mensajes; tiempos de llegada a un cliente MQTT que lo graba todo; §8.4).*

| Paso | Quién | Qué hace | Tiempo desde la lectura (p50 / p95) |
|---|---|---|---|
| 1 | Reproductor | Publica la meteorología, el riego y el suelo de la fila en `finca/…` | 0 |
| 2 | Sombra digital | Guarda la lectura en bruto, la valida, la clasifica y publica `finca/sectorN/estado` | 45 ms / 90 ms |
| 3 | Reglas | Si se cumple una regla durante 3 lecturas, publica el aviso con QoS 1 | 47 ms / 88 ms |
| 4 | Servicio del gemelo | Calcula el valor esperado, el residuo, la previsión a 24 h y las horas hasta el riego, y lo publica | 43 ms / 48 ms |
| 5 | Alarma de residuo | Node-RED compara el residuo con su banda y, si procede, avisa | 86 ms / 93 ms |
| 6 | InfluxDB y Grafana | Node-RED escribe cada punto; Grafana lo lee con refresco de 5 s | No medido aquí (§8.4) |

Casi todo ese tiempo es espera de la red y no cálculo: son escalones de unos 40 ms, propios del algoritmo de
Nagle de TCP. Al desactivarlo en el broker (`set_tcp_nodelay true`), la salida del gemelo llega 1,3 ms después
de la lectura (p50) y 41,5 ms en el p95. La decisión más rápida que toma el sistema tiene una ventana de 10
minutos, la que separa dos lecturas: sobra margen. El motivo de que las reglas vivan en el borde no es la
latencia, es la disponibilidad (§3.3.3).

**Otros tres flujos.** *Una pregunta al asistente*: la página llama a Node-RED, que publica la pregunta con un
identificador único; el servicio la traduce a filtros, calcula con sus datos y responde; Node-RED devuelve la
respuesta a la página. Medido: de 0,02 a 0,07 s. Si el servicio no contesta en 10 s, la página lo dice y no
inventa nada. *El servicio del gemelo se cae*: el broker publica su testamento (`en_marcha: false`) y el panel,
la maqueta y Node-RED lo enseñan. Medido: menos de 0,1 s al matar el proceso. *Arranque*: `docker compose up`
levanta los seis contenedores; Node-RED carga solo su flujo y el servicio lee `gemelo.json`. *Una avería llega por
correo* (versión 7.2): el servicio de avisos escucha las alertas y el estado del gemelo y, si hay que ir a arreglar
algo, manda un correo. Ensayado con un servidor de correo local: sale 0,1 s después del aviso, también cuando el
que se cae es el gemelo (PRU-38).

*Parada, actualizaciones y sincronización.* La parada y el estado se ven en §7.4. Al actualizar el kit, Node-RED
cambia solo su flujo si es el de una versión anterior sin tocar (D-22), y `verificar.py` comprueba la cadena
entera (§7.9). Todas las piezas usan la hora del dato (D-14). Los modelos llegan al servicio en `gemelo.json`, que
se lee al arrancar y al cambiar el origen de los datos (D-21).

## 3.6 Diseño de interfaces

*Tabla 3.8. Servicios, su interfaz y quién los consume. El detalle de cada mensaje está en el capítulo 4.
Fuente: elaboración propia.*

| Servicio | Interfaz | Lo produce | Lo consume |
|---|---|---|---|
| Lecturas de la finca | MQTT `finca/meteo`, `finca/invernadero`, `finca/sectorN/suelo`, `finca/sectorN/riego` | Reproductor | Sombra digital, gemelo, maqueta |
| Estado agronómico | MQTT `finca/sectorN/estado` (retenido) | Sombra digital | Maqueta y cualquier cliente nuevo |
| Avisos | MQTT `finca/alerta/<tipo>/<sector>` con QoS 1 | Reglas, vigilante y alarma de residuo | Persona, gemelo (para el asistente), maqueta |
| Gemelo: valor esperado, residuo y previsión | MQTT `finca/gemelo/sectorN` | Servicio del gemelo | Node-RED (alarma de residuo, InfluxDB), maqueta |
| KPI y frescura | MQTT `finca/gemelo/kpi/sectorN` | Servicio del gemelo | Node-RED (InfluxDB), maqueta, asistente |
| Escenarios | MQTT `finca/cmd/gemelo` → `finca/gemelo/escenario/sectorN` | Quien pregunta → gemelo | Node-RED, asistente |
| Asistente | Web `GET /asistente/pregunta?q=` → MQTT `finca/cmd/asistente` → `finca/asistente/respuesta` | Página → Node-RED → gemelo | Persona |
| Avisos por correo (7.2) | MQTT `finca/alerta/#` y testamento del gemelo → correo por SMTP; cada correo en `finca/aviso/correo` y el estado, retenido, en `finca/aviso/estado`; página en `127.0.0.1:8090` | Servicio de avisos | Técnico (U2), por correo |
| Histórico | API de InfluxDB (puerto 8086, con token) | Node-RED | Grafana |
| Estado del servicio | MQTT `finca/gemelo/estado` (retenido, con testamento) | Servicio del gemelo y broker | Node-RED, Grafana, maqueta |

Interfaces externas: el registro del ensayo (CSV), el navegador del usuario (puertos 1880, 3000, 9001 y 8090) y,
solo si se activan, un modelo de lenguaje con la API de OpenAI y un servidor de correo por SMTP (la cuenta va en
`.env`). Interfaces internas: el bus MQTT, la API de InfluxDB y dos ficheros: `gemelo.json` (los modelos, de solo
lectura para el servicio) y `registro/asistente.jsonl`.

Las interfaces externas tienen cada una su especificación en el capítulo 4 (tablas 4.2, 4.3 y 4.12), y sus tags,
su ficha (tablas 4.4 y 4.5).

## 3.7 Asignación de requisitos

La matriz de trazabilidad de requisitos a componentes. Se genera desde `docs/trazabilidad/trazabilidad.yaml`,
como las del capítulo 2.

<!-- inicio:asignacion -->
*Tabla 3.9. Asignación de requisitos: componentes que cumplen cada uno.*

| Requisito | Nombre | Componentes |
|---|---|---|
| **REQ-0001** | Publicación de cada fila como sensores | COMP-01 Reproductor del CSV (simulador del activo); COMP-02 Broker MQTT |
| **REQ-0002** | Reproducción configurable | COMP-01 Reproductor del CSV (simulador del activo) |
| **REQ-0003** | Validación y cuarentena | COMP-03 Sombra digital: validar, clasificar y guardar |
| **REQ-0004** | Almacenamiento con sector y hora | COMP-03 Sombra digital: validar, clasificar y guardar; COMP-05 Base de series temporales |
| **REQ-0005** | Clase agronómica | COMP-03 Sombra digital: validar, clasificar y guardar |
| **REQ-0006** | Salida del gemelo con cada lectura | COMP-06 Servicio del gemelo en línea |
| **REQ-0007** | Previsión mejor que la persistencia | COMP-07 Modelos y entrenamiento |
| **REQ-0008** | ET0 normalizada | COMP-07 Modelos y entrenamiento |
| **REQ-0009** | Relleno de huecos con física | COMP-07 Modelos y entrenamiento |
| **REQ-0010** | Recalibración en línea | COMP-06 Servicio del gemelo en línea; COMP-07 Modelos y entrenamiento |
| **REQ-0011** | Recomendación de riego | COMP-04 Reglas de alerta y vigilante |
| **REQ-0012** | Peligro por marchitez | COMP-04 Reglas de alerta y vigilante |
| **REQ-0013** | Riego sin efecto | COMP-04 Reglas de alerta y vigilante |
| **REQ-0014** | Fallos de la sonda | COMP-04 Reglas de alerta y vigilante |
| **REQ-0015** | Sin datos y red caída | COMP-04 Reglas de alerta y vigilante |
| **REQ-0016** | Formato y entrega de las alertas | COMP-04 Reglas de alerta y vigilante; COMP-05 Base de series temporales |
| **REQ-0017** | Carga de avisos acotada | COMP-07 Modelos y entrenamiento; COMP-08 Detectores de residuo; COMP-15 Servicio de avisos por correo |
| **REQ-0018** | Detección del agua no registrada | COMP-08 Detectores de residuo; COMP-04 Reglas de alerta y vigilante |
| **REQ-0019** | Tres KPI cada hora | COMP-09 KPI y frescura del dato; COMP-06 Servicio del gemelo en línea |
| **REQ-0020** | Frescura del dato (R1-R4) | COMP-09 KPI y frescura del dato; COMP-11 Paneles de Grafana; COMP-12 Maqueta 3D |
| **REQ-0021** | Estado del servicio y testamento | COMP-06 Servicio del gemelo en línea; COMP-02 Broker MQTT; COMP-11 Paneles de Grafana |
| **REQ-0022** | Escenarios «¿y si…?» | COMP-06 Servicio del gemelo en línea |
| **REQ-0023** | Preguntas en castellano con evidencia | COMP-10 Asistente gobernado |
| **REQ-0024** | El asistente no actúa | COMP-10 Asistente gobernado |
| **REQ-0025** | Registro inalterable | COMP-10 Asistente gobernado |
| **REQ-0026** | Vista para quien decide | COMP-11 Paneles de Grafana |
| **REQ-0027** | Maqueta 3D con datos | COMP-12 Maqueta 3D; COMP-02 Broker MQTT |
| **REQ-0028** | Maqueta en formato estándar vinculada a los tags | COMP-12 Maqueta 3D |
| **REQ-0029** | Despliegue con una orden | COMP-13 Despliegue y operación |
| **REQ-0030** | Operación documentada | COMP-13 Despliegue y operación |
| **REQ-0031** | Pruebas automáticas con una orden | COMP-13 Despliegue y operación |
| **REQ-0032** | Versiones fijadas y reproducibles | COMP-13 Despliegue y operación; COMP-12 Maqueta 3D |
| **REQ-0033** | Credenciales y accesos | COMP-02 Broker MQTT; COMP-13 Despliegue y operación; COMP-15 Servicio de avisos por correo |
| **REQ-0034** | Lago de datos | COMP-03 Sombra digital: validar, clasificar y guardar; COMP-05 Base de series temporales |
| **REQ-0035** | Mensajes repetidos | COMP-06 Servicio del gemelo en línea; COMP-10 Asistente gobernado; COMP-12 Maqueta 3D |
| **REQ-0036** | Datos que salen hacia el modelo de lenguaje | COMP-10 Asistente gobernado |
| **REQ-0037** | Reconexión tras caer el broker | COMP-02 Broker MQTT; COMP-04 Reglas de alerta y vigilante; COMP-06 Servicio del gemelo en línea; COMP-12 Maqueta 3D |
| **REQ-0038** | Finca simulada con riego automático y enclavamientos | COMP-14 Finca simulada con riego automático; COMP-03 Sombra digital: validar, clasificar y guardar; COMP-04 Reglas de alerta y vigilante; COMP-06 Servicio del gemelo en línea |
| **REQ-0039** | Lo simulado va siempre rotulado y cada finca tiene su gemelo | COMP-01 Reproductor del CSV (simulador del activo); COMP-03 Sombra digital: validar, clasificar y guardar; COMP-06 Servicio del gemelo en línea; COMP-11 Paneles de Grafana; COMP-12 Maqueta 3D; COMP-14 Finca simulada con riego automático |
| **REQ-0040** | Actualización del flujo sin pasos manuales | COMP-13 Despliegue y operación |
<!-- fin:asignacion -->

**Cómo se comprueba que el diseño coincide con lo construido.**

1. Las pruebas del flujo (`pruebas/flujo.test.js`) ejecutan el código real de `flujo_finca_arnesano.json`, no una
   copia.
2. La grabación de la maqueta se genera con las funciones del flujo y con el núcleo del servicio. El 3-dic se
   reprodujo agosto entero por la cadena real y los mensajes fueron idénticos, uno a uno, a los de esa grabación
   (§8.4). El 4-dic, con el broker sin espera de TCP, lo fueron salvo la hora de 10 avisos (§8.4.2).
3. `python/verificar.py` recorre la cadena desplegada: broker, sensores, sombra digital, gemelo, órdenes,
   asistente, avisos, InfluxDB y las 21 consultas de Grafana, y mira que la tabla de decisión no se contradiga
   y que el origen de los datos sea el mismo en el reproductor, en el gemelo y en InfluxDB.
4. La trazabilidad (capítulo 2) enlaza cada componente de la tabla 3.6 con sus requisitos y sus pruebas, y
   `trazabilidad.py --comprobar` falla si queda un hueco.

## 3.8 Notas y acrónimos

### 3.8.1 Lo que el diseño no resuelve

- **Si se cae el broker, las lecturas de ese rato se pierden**: se publican con QoS 0 y sin cola. Medido: 10 s de
  broker parado más 5 s de reconexión son 75 filas de la demo acelerada; a velocidad real sería, como mucho, una
  lectura por sonda. El sistema lo detecta y lo dice (avisos `red_caida` y `red_recuperada`); no lo esconde.
  Siguiente paso: QoS 1 con sesión persistente en el conector.
- **La hora del dato es la local de Italia, sin zona horaria.** Así viene en el dataset. El último domingo de
  octubre una hora se repetiría. Siguiente paso: publicar la hora en UTC con su desfase (§4.5).
- **Los consumidores de Node-RED se suscriben con QoS 0.** La entrega «al menos una vez» de avisos y órdenes cubre
  el tramo hasta el broker y hasta el servicio del gemelo, no hasta la base de datos (§4.6).
- **Un solo punto de fallo por pieza.** No hay réplica del broker ni de la base de datos.
- **El lazo cerrado solo existe en la finca simulada, y calculado de antemano.** La cadena no manda órdenes a
  ninguna válvula. Si las hubiera, el siguiente paso sería un tema de órdenes con QoS 1 y confirmación del
  actuador, y los enclavamientos del REQ-0038 en el borde, junto a la válvula.
- **En Grafana el origen se dice para ahora, no para cada punto.** La franja lee lo último apuntado; las gráficas
  pueden enseñar a la vez puntos de la reproducción anterior (REQ-0039). Siguiente paso: llevar el origen como
  etiqueta en cada medida.

### 3.8.2 Siglas

Las siglas y los términos están en el glosario (capítulo 9). Las que más salen en este capítulo: COMP, componente;
D, decisión de diseño; REQ, requisito; MQTT, el protocolo de mensajes; QoS, la garantía de entrega de un mensaje;
LWT, el testamento que publica el broker cuando un cliente se cae; KPI, indicador; ET0, la sed del aire.
