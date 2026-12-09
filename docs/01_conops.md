# 1. Propósito y concepto de operación (CONOPS)

| Entregable | Versión | Fecha | Autor | Estado |
|---|---|---|---|---|
| A1 · CONOPS, OV-1 y tabla de capacidades | 1.5 | 9-dic-2026 | Iago Casalderrey Casalderrey | Contrastado con una persona ajena al proyecto (§1.10) |

## 1.1 El problema

En Arnesano (Lecce, Apulia) hay una finca experimental de riego de precisión con cinco sectores: dos de
tomate al aire libre, uno de tomate en maceta, uno de calabacín y uno de arándano. Cada sector tiene una sonda
de humedad del suelo, conductividad y pH, y una válvula de riego que registra su telemetría. El tiempo se toma
de Open-Meteo (reanálisis ERA5) [8, 12]. Los datos existen y llegan cada pocos minutos, pero **no se convierten
en decisiones**. Al analizar la temporada de 2025 aparecen cinco hechos que nadie estaba viendo:

1. El calabacín (S4) pasa mucho tiempo por debajo de su umbral de riego. La regla de riego lo pide 41 veces
   en la demo de agosto.
2. El arándano (S5) se riega a pulsos de 5 minutos, unos 15 al día, y **el registro de riego no los trae**: le
   falta el 89 % de los minutos de riego de agosto. Lo delató el gemelo y lo confirmó la telemetría en bruto de
   la válvula (§6.8).
3. La sonda del tomate en maceta (S3) apenas da lecturas en primavera (≈ 7 % de las esperadas) y desde julio
   marca 0 %: está averiada.
4. Los cortes de datos llegan en varios sectores a la vez. Apuntan a la pasarela o al wifi, no a una sonda.
5. Los dos sectores de tomate al aire libre (S1 y S2) no reciben riego desde julio y llegan al punto de marchitez.

El problema, por tanto, no es solo «cuándo regar». Es **cuándo regar cada sector y cuánto fiarse del dato y del
modelo para decidirlo**.

## 1.2 Propósito

> **Ayudar al responsable de riego a decidir cuándo regar cada sector y a detectar a tiempo los fallos del
> riego y de las sondas, diciendo siempre cuánto puede fiarse del dato y del modelo.**

*Tabla 1.0. La decisión que el gemelo quiere mejorar. Fuente: elaboración propia.*

| Pregunta | Respuesta |
|---|---|
| ¿Qué decisión mejora? | **Cuándo regar cada sector**, y cuándo **no decidir** porque el dato o el modelo no son fiables |
| ¿Para quién? | Para el responsable de riego de la finca (U1). El dataset da para cada sector un umbral de humedad para empezar a regar y otro para parar [8]: una regla así depende de que la sonda mida bien, y la de S3 está averiada desde julio |
| ¿Cómo se sabría que ha mejorado? | En una finca en marcha: menos horas de estrés por sector (KPI 1) con la misma agua, y ningún día decidido con una sonda averiada o con datos caducados. Se compararía una campaña con gemelo con la anterior |
| ¿Qué se puede medir hoy, con un registro histórico? | No la mejora, porque no se puede regar el pasado. Sí lo que la hace posible: que el fallo se avisa a tiempo (tabla 1.4), que la previsión mejora a «mañana igual que hoy» donde se usa, y que cada valor lleva la edad de su dato |
| ¿Qué queda fuera? | Cuánto regar, regar automáticamente y la fertirrigación (§1.8) |

El gemelo **recomienda y avisa; no riega**. La persona sigue programando el riego (ver §1.7). **En la finca real, el
agua la abre siempre una persona; el riego automático solo existe en la finca simulada**, rotulada como tal, y allí
la válvula la abre el simulador, no el gemelo (frase añadida tras el contraste, §1.10). El activo es la
finca de Arnesano. Como no hay acceso a su plataforma IoT, se usa un simulador: el registro real de la
temporada (un CSV de 33 259 filas, una cada 10 min) se reproduce por MQTT como si los sensores estuvieran
midiendo en directo. La guía lo admite: «el activo (o su simulador)».

## 1.3 Usuarios y partes interesadas

*Tabla 1.1. Usuarios del gemelo, qué deciden y qué reciben de él.*

| ID | Usuario | Qué necesita decidir | Qué le da el gemelo | Por dónde lo recibe |
|---|---|---|---|---|
| U1 | **Responsable de riego** (usuario principal) | Cuándo regar cada sector y si puede fiarse del dato | Estado de cada sector, horas hasta el umbral de riego, qué hacer, avisos de decisión y edad del dato | Vista para quien decide (Grafana), avisos MQTT, asistente, maqueta 3D |
| U2 | Técnico de instrumentación y riego | Qué sonda, gotero o pasarela reparar, y con qué urgencia | Avisos de sonda caída o congelada, sin datos, red caída y riego sin efecto, con su causa probable | Avisos MQTT, panel técnico y, desde la 7.2, un correo por avería |
| U3 | Responsable del gemelo (analista) | Si el modelo sigue valiendo y cuándo reentrenarlo | Habilidad y disponibilidad (KPI), residuos, registro del asistente, resultados de validación | Panel técnico, `python/resultados/` |
| U4 | Dirección de la finca | En qué invertir (segunda sonda, caudalímetro) y si el riego cumple | Indicadores, litros apuntados y evidencias de lo que falla | Vista para quien decide, informe |

Sistemas externos: la **plataforma IoT del ensayo** (sondas `SUT0000n` y `SNPK0000n`, válvulas `AIRR0000n`,
clima interior `STI`/`SUI`) y el **servicio meteorológico** (Open-Meteo, ERA5). Los dos están representados
por el reproductor del CSV (§1.9).

## 1.4 Escenarios de operación

*Tabla 1.2. Escenarios de operación: qué los dispara, qué hace el gemelo y quién actúa.*

| ID | Escenario | Disparador | Qué hace el gemelo | Quién actúa y cómo |
|---|---|---|---|---|
| E1 | Revisión de la mañana | El responsable abre la vista para quien decide | Muestra el estado de cada sector, las horas hasta el umbral de riego y «qué hacer» | U1 programa el riego del día |
| E2 | Decisión de riego | Humedad bajo el umbral de inicio 30 min con la válvula cerrada | Aviso `regar` (nivel decisión) con la humedad y el umbral | U1 decide si riega |
| E3 | Sonda averiada | La sonda marca 0 % durante 6 h (S3 desde julio) | Aviso `sonda_caida`; el sector pasa a «revisar la sonda: no decidir con este dato» | U2 revisa la sonda; U1 no decide con ese sector |
| E4 | Riego que no llega | 30 min de válvula abierta y la humedad no sube 2 puntos | Aviso `riego_sin_efecto` (¿gotero atascado?) | U2 revisa la línea |
| E5 | Agua que nadie ha puesto | La humedad sube más de lo que explica el gemelo durante 1 h (S5) | Aviso de residuo a 1 h con su causa probable | U3 lo contrasta con la telemetría en bruto de la válvula y corrige el registro |
| E6 | Corte de comunicación | Tres sectores o más sin datos a la vez, o el servicio del gemelo se cae | Aviso `red_caida`, datos marcados como caducados y el testamento MQTT (LWT) en el panel | U2 revisa la pasarela; U1 no decide hasta que vuelvan los datos |
| E7 | Pregunta en lenguaje natural | «¿Cuándo tengo que regar el arándano?» | Respuesta con evidencia, origen y confianza; nunca actúa | U1 o U4 |
| E8 | «¿Y si…?» | El responsable pide un escenario | Simula 72 h sin riego, un riego ahora o una ola de calor, y da las horas hasta el umbral, el estrés y la marchitez | U1 planifica |
| E9 | Ensayo del lazo completo, **solo en simulación** | Se pulsa «▶ Demo: riego automático (simulación)» | Reproduce una finca simulada en la que cada sector se riega al entrar en estrés y vuelve a la franja óptima. Todas las pantallas dicen que es una simulación (§6.11) | Nadie actúa sobre la finca. U1 y U4 ven qué cambiaría con un riego automático y qué haría falta para tenerlo (§1.7) |

**Lo que ve el responsable de riego** (ejemplo añadido tras el contraste, §1.10). En la vista para quien decide hay
una fila por sector. Con números de ejemplo: «S5 · Arándano · Óptimo · **Regar en las próximas 6 h** · regar en 4 h ·
edad del dato 10 min». Quiere decir: ahora el arándano está bien, pero si no se riega bajará del umbral de riego
en unas 4 horas, y el dato es reciente, así que se puede decidir con él. Al lado, la habilidad del gemelo en ese
sector dice cuánto fiarse de la previsión. Si la sonda falla, la misma fila dice «Revisar la sonda: no decidir con
este dato».

## 1.5 Capacidades y servicios

Cada capacidad se justifica por el valor que da a un usuario concreto. Los requisitos del capítulo 2 se
derivan de esta tabla.

*Tabla 1.3. Capacidades del gemelo, servicio que las entrega, usuario, valor y prioridad. Nivel según la
escalera de madurez de la S01 [1].*

| ID | Capacidad | Servicio | Usuario | Valor para ese usuario | Prioridad | Nivel |
|---|---|---|---|---|---|---|
| CAP-01 | Adquirir y validar los datos del campo, con su calidad y su hora | Sombra digital (Node-RED) | U1-U3 | Sin dato fiable no hay decisión. En agosto aparta 15 lecturas imposibles a cuarentena | Imprescindible | 2 |
| CAP-02 | Clasificar el estado agronómico de cada sector y guardar el histórico | Sombra digital + InfluxDB | U1 | Ver de un vistazo qué sector está en estrés o en peligro | Imprescindible | 2 |
| CAP-03 | Prever la humedad y las horas hasta el umbral de riego | Servicio del gemelo (balance FAO-56, SINDy) | U1 | Anticipar el riego. En el arándano mejora a «mañana igual que hoy» (habilidad 0,58) | Imprescindible | 3 |
| CAP-04 | Avisar a quien corresponde, con confirmación | Reglas y vigilante (Node-RED); averías por correo (7.2) | U1, U2 | Que actúe la persona correcta sin inundarla de avisos (3 lecturas e histéresis) | Imprescindible | 2 |
| CAP-05 | Detectar lo que el modelo no explica y dar su causa probable | Detectores de residuo | U2-U4 | Descubrió que al registro de riego le falta el 89 % del agua del arándano y el 48 % de la del calabacín | Deseable | 3 |
| CAP-06 | Medir la confianza: frescura del dato, disponibilidad y habilidad del gemelo | KPI y reglas R1-R4 | U1, U3 | Saber cuándo **no** decidir con el gemelo | Imprescindible | 2-3 |
| CAP-07 | Simular escenarios «¿y si…?» sin tocar la finca | Escenarios del gemelo y finca simulada con riego automático (§6.11) | U1, U4 | ¿Cuántas horas aguanta un sector sin regar en una ola de calor? ¿Qué se vería si el riego se pusiera en marcha solo al entrar en estrés? | Deseable | 4 (parcial) |
| CAP-08 | Responder en lenguaje natural sin actuar | Asistente gobernado | U1, U4 | Consultar sin saber Grafana, con evidencia y sin inventar cifras | Deseable | 2-3 |
| CAP-09 | Representar la finca en 3D y en paneles por usuario | Maqueta 3D, Grafana | U1-U4 | Comunicar el estado y localizar cada aviso en su sector | Deseable | 1-2 |
| CAP-10 | Desplegarse y mantenerse de forma reproducible | Docker Compose, pruebas, copias | U3 | Cualquiera lo levanta en otra máquina y lo recupera tras un fallo | Imprescindible | — |

## 1.6 Objetivos priorizados y criterios de éxito

*Tabla 1.4. Objetivos con su criterio de éxito medible.*

| ID | Objetivo | Prioridad | Criterio de éxito | Capacidades |
|---|---|---|---|---|
| OBJ-1 | Anticipar cuándo hay que regar cada sector con dato válido | Imprescindible | Horas hasta el umbral publicadas con cada lectura válida de S1, S2, S4 y S5. Habilidad a 24 h ≥ 0,1 frente a la persistencia en al menos un sector | CAP-02, CAP-03 |
| OBJ-2 | Detectar a tiempo los fallos que invalidan la decisión | Imprescindible | Sin datos o red caída en ≤ 130 min, sonda caída en ≤ 6 h, riego sin efecto en ≤ 30 min de riego | CAP-01, CAP-04 |
| OBJ-3 | Que cada valor diga cuánto fiarse de él | Imprescindible | Edad del dato junto a cada valor; «caducado» a partir de 30 min; KPI publicados cada hora de datos | CAP-06 |
| OBJ-4 | Explicar la causa probable de lo que el modelo no explica | Deseable | Como mucho 1 aviso de residuo al día por sector con los datos de entrenamiento | CAP-05 |
| OBJ-5 | Responder preguntas sin inventar cifras | Deseable | F0,5 ≥ 0,8 en un conjunto de preguntas escrito después de congelar las reglas | CAP-08 |
| ~~OBJ-6~~ | ~~Reducir el consumo de agua un 20 % frente al riego por horario~~ (propuesta de la S01) | Descartado | Requiere actuar sobre el riego real y medir el agua aplicada en S5. Con un registro histórico no se puede hacer ni comprobar (§1.11) | — |

## 1.7 Nivel de madurez objetivo y lazo de retorno

La S01 clasifica los gemelos en cinco niveles, del descriptivo al autónomo (adaptado de Verdantix, 2019,
y normalizado en ISO/IEC 30186:2025) [1, 2, 3]. Se añade el 0 para lo que «no es un gemelo». La pregunta
correcta no es «¿en qué nivel estoy?», sino «¿qué nivel necesita mi objetivo?» [1].

*Tabla 1.5. Nivel de madurez objetivo y alcanzado por sector.*

| Sector | Nivel objetivo | Nivel alcanzado | Por qué |
|---|---|---|---|
| S5 arándano | 3 · predictivo | **3, solo cuando no se riega** | Prevé el secado a 24-72 h con habilidad 0,58 en datos no vistos (septiembre). En agosto, con riego, la habilidad es −6,4: el modelo no conoce el riego |
| S4 calabacín | 3 · predictivo | 2 · informativo | Prevé, pero apenas mejora a la persistencia (habilidad 0,06). Su previsión no se usa para decidir. Se calibró con un registro al que le falta la mitad del riego |
| S1, S2 tomate al aire libre | 2 · informativo | 2 | Sin riego desde julio: no hay dinámica que prever. Estado, avisos y KPI en casi tiempo real |
| S3 tomate en maceta | 2 · informativo | 0 · no es un gemelo | La sonda apenas mide en primavera y marca 0 % desde julio. Solo se detecta y se avisa del fallo |
| Escenarios y recalibración en línea | 4 · integral (parcial) | Demostrado, sin validar | Simula «¿y si…?» y recalibra un parámetro en línea (RLS), pero no hay datos para validar los escenarios |
| Actuación automática | 5 · autónomo | **Descartado por diseño** | Ver la decisión de abajo. Se ensaya solo sobre una finca simulada (§6.11), que no cuenta como nivel alcanzado |

**Decisión sobre el lazo de retorno.** El flujo automático de datos va de la finca al gemelo. Lo que vuelve es
una **recomendación a una persona**: qué sector regar y cuándo, y qué sectores no usar para decidir. El
responsable cierra el lazo programando el riego. En la terminología de la S01 [1], el flujo automático es solo
de ida, que es lo propio de una **sombra digital**. La vuelta existe, pero con una persona en el lazo. Esta es
una decisión de diseño, no una carencia. Tiene cuatro motivos:

1. **No hay válvula a la que mandar.** El activo se reproduce desde un registro histórico, y una orden no
   cambiaría el pasado.
2. **Los modelos no permiten dosificar.** En S5 el gemelo no sabe cuánta agua entra (sus pulsos no están en
   el registro) y en S4 su previsión apenas mejora a la persistencia. Recomendar una dosis sería inventar.
3. **Un riego automático equivocado cuesta más que uno manual tardío.** Encharcar el arándano o secar el
   calabacín pierde cosecha. Avisar una hora tarde, no.
4. **Gobernanza (S12).** Nada del nivel 4 escribe en el actuador. El asistente y el gemelo solo leen.

Condiciones para cerrar el lazo automáticamente en el futuro: el riego reconstruido desde la telemetría en
bruto y un caudalímetro en S5, habilidad ≥ 0,3 sostenida
30 días en el sector y enclavamientos (no actuar con dato caducado, tope de litros al día, mando manual
prioritario y válvula cerrada si se pierde el gemelo).

La versión 7 ensaya ese lazo **solo en simulación** (§6.11): una finca simulada, con el tiempo real de agosto, en
la que un controlador riega cada sector al entrar en estrés, con dos de esos enclavamientos (no regar con el dato
caducado y un tope diario). Enseña qué se vería y prueba la cadena con un riego que funciona. No acerca la finca
real al nivel 5: las condiciones de arriba siguen sin cumplirse, y por eso va siempre rotulada como simulación.

## 1.8 Alcance

*Tabla 1.6. Qué entra y qué queda fuera, con el motivo.*

| Dentro | Fuera (y por qué) |
|---|---|
| Los 5 sectores del ensayo, temporada del 9-feb al 27-sep-2025 (reproducción del registro real) | Conexión en directo con la plataforma IoT real: no hay acceso. Se sustituye por el reproductor, con la misma interfaz MQTT |
| Humedad, CE y pH del suelo, telemetría de válvulas (minutos y litros) y tiempo (ERA5) | Fertirrigación: los canales N, P, K y pH de la unidad compartida no tienen calidad suficiente para modelarlos |
| Modelos por sector con dato válido (S1, S2, S4 y S5) | S3: sonda averiada; solo se detecta el fallo |
| Recomendar **cuándo** regar (horas hasta el umbral) | Recomendar **cuánto** regar: con el registro de riego incompleto en S4 y S5, ningún modelo sabe cuánto sube la humedad con un riego |
| Avisos, KPI, escenarios, asistente, maqueta 3D y paneles. Una finca simulada con riego automático, rotulada como tal | Actuación automática sobre las válvulas (§1.7): solo se ensaya en la finca simulada |
| Una sonda por sector, supuesta representativa | Heterogeneidad dentro del bancal: haría falta más de una sonda por sector |

## 1.9 Vista operacional (OV-1)

![Figura 1.1. Vista operacional OV-1 del gemelo del riego.](figuras/ov1.svg)

*Figura 1.1. Vista operacional (OV-1): la finca y su plataforma IoT (simulada por el reproductor), el gemelo y
sus servicios, los cuatro usuarios y el lazo de retorno con una persona en medio. Fuente: elaboración propia.*

## 1.10 Contraste del CONOPS con alguien ajeno al proyecto

> **Hecho el 9-dic-2026** con Pol Crespo Castilla, que estudió Ciencia y Tecnología de los Alimentos y no ha
> participado en el proyecto. Leyó el CONOPS y vio también la presentación (cita la diapositiva 21), y contestó por
> escrito. Sus respuestas completas, tal cual, están en `docs/evidencias/contraste_conops_2026-12-09.md`. No cultiva:
> falta contrastarlo con quien programe riegos (tabla 8.12).

Preguntas para el contraste (8-dic). Cada una se contesta con una frase y sin saber nada del proyecto; sustituyen
a las cinco primeras, que pedían respuestas largas. La persona lee primero el CONOPS resumido en una página
(documento 01), sin más explicación, y contesta en la hoja de las preguntas (documento 02). La columna «Lo esperado»
se escribió antes de preguntar, para poder comparar sin arreglar la respuesta a posteriori.

*Tabla 1.7. Resultado del contraste. La respuesta es un extracto literal; la completa está en la evidencia.*

| Pregunta | Lo esperado | Lo que respondió | ¿Coincide? |
|---|---|---|---|
| 1. En una frase, ¿para qué sirve este sistema? | Ayuda a decidir cuándo regar cada sector y avisa a tiempo de los fallos | «Este sistema aconseja el momento de riego de cada sección de una finca y encuentra problemas en los sensores o en los datos para disminuir el estrés de los cultivos sin utilizar agua extra.» | Sí |
| 2. ¿Quién lo usaría, y para qué? | Quien lleva el riego, para decidir cuándo regar; el técnico, para las averías de las sondas | «Este sistema será utilizado por los agricultores o la persona responsable del programa de riego. […] da información para tomar las mejores decisiones pero no reemplaza al gerente de riego.» | En parte: no nombra al técnico de las sondas ni a los otros dos usuarios (tabla 1.1) |
| 3. Si el sistema dice que hay que regar un sector, ¿quién abre el agua? | Una persona: el sistema solo recomienda | «En condiciones reales el agricultor o el gerente de riego abrirían el agua. El sistema solo aconseja el momento de riego […]. En una simulación se abrirían automáticamente pero en realidad es el simulador el que realiza esta acción.» | Sí, y separa la finca simulada |
| 4. ¿Qué hace el sistema cuando una sonda se estropea o se corta la conexión? | Lo detecta, avisa a quien corresponde y no da por bueno ese dato | «El sistema detecta que un sensor específico dejó de enviar los datos y crea una alerta. […] no utiliza ningún dato que sepa que están incorrectos para dar la recomendación sobre el riego.» | Sí |
| 5. ¿Qué es lo que menos se entiende, o qué cambiarías? | Abierta | Tres cambios: «distinguir mejor la granja real de la simulación», «explicar mejor lo que obtiene el agricultor» con un ejemplo del mensaje, y «simplificar la explicación de los modelos matemáticos» | — |

*Tabla 1.8. Qué ha cambiado en el CONOPS por las respuestas del contraste.*

| Propuesta | Qué se ha hecho |
|---|---|
| Distinguir mejor la finca real de la simulada | Frase nueva en el propósito (§1.2): en la finca real el agua la abre siempre una persona; el riego automático solo existe en la finca simulada, y allí lo hace el simulador |
| Explicar mejor lo que recibe quien riega, con un ejemplo de mensaje | Ejemplo nuevo de una fila de la vista para quien decide, con lo que quiere decir (al final de §1.4). Es lo que proponía: «regar en 4 h» porque la humedad prevista baja del umbral |
| Explicar los modelos por el problema que resuelve cada uno y dejar las fórmulas para la reserva | No cambia el CONOPS, que no tiene fórmulas. La diapositiva del modelo ya empieza por lo que calcula y para qué sirve, y las ecuaciones solo están en las de reserva, que también vio |
| (Respuesta 2) No ve al técnico de las sondas | Nada: la tabla 1.1 ya lo tiene como U2 y los avisos de avería van a él. Puede que el CONOPS resumido en una página no lo destaque bastante |

## 1.11 Evolución desde la propuesta de la S01

La propuesta de la S01 [21] planteaba un gemelo del sistema de riego de un invernadero que decidía
cada 6 h si regar y cuánto, con actuación automática dentro de un rango de seguridad. El objetivo era reducir
el consumo un 20 % frente al riego por horario.

*Tabla 1.9. Qué ha cambiado desde la S01 y por qué.*

| En la S01 | Ahora | Motivo |
|---|---|---|
| Decidir si regar y **con qué volumen**, cada 6 h | Recomendar **cuándo** regar (horas hasta el umbral), con cada lectura | Los datos no explican la dosis: al registro le faltan los pulsos de S5 y S4 tiene poca habilidad |
| Actuación automática sobre la electroválvula | Recomendación con una persona en el lazo | §1.7: no hay válvula real y el error automático es caro |
| Éxito: −20 % de agua | Éxito: anticipación, detección de fallos y confianza medida (tabla 1.4) | El ahorro no se puede medir sobre un registro histórico |
| Nodos ESP32 por wifi, propios | Plataforma IoT del ensayo, simulada por el reproductor | Se usan los datos reales del ensayo de Arnesano (CC BY 4.0) |
| Modelo híbrido: balance + regresión | ET0 FAO-56, balance hídrico, SINDy, PINN y detectores de residuo | SINDy encuentra la forma del secado del arándano; la PINN rellena huecos con esa física |
| Punto más frágil previsto: la cobertura wifi | **Confirmado por los datos**: los cortes afectan a varios sectores a la vez | Por eso existen `red_caida` y la frescura del dato |
