# Guion de la exposición (8 minutos)

Generado a partir de las notas de cada diapositiva de la presentación «Gemelo del riego · exposición de 8 minutos». Si cambias una nota en la presentación, este fichero queda atrasado: manda la presentación.

El hilo: el problema real de agosto de 2025, lo que he construido, el modelo, la demo (la finca real y después la finca simulada que se riega sola), el hallazgo con datos reales, los límites y el nivel de madurez. Entre comillas angulares va lo que se dice; fuera de ellas, lo que se hace. No es para leerlo: es para ensayarlo con cronómetro hasta que salga sin mirar. Al final está la chuleta con los conceptos y las preguntas probables.

*Tabla G.1. Reparto del tiempo: 7:25, con 35 s de margen. Con 7 minutos, la demo se queda en los pasos 1 y 2.*

| N.º | Diapositiva | Duración | Acumulado |
|---|---|---|---|
| 1 | Cuándo regar, y cuándo no fiarse del dato | 15 s | 0:15 |
| 2 | El problema: así fue agosto de 2025 en la finca | 50 s | 1:05 |
| 3 | Lo que he construido: una sombra digital | 45 s | 1:50 |
| 4 | El modelo: sabe qué humedad debería haber | 45 s | 2:35 |
| 5 | Demostración: de la finca real a una que se riega sola | 150 s | 5:05 |
| 6 | El gemelo encontró un fallo del dato | 60 s | 6:05 |
| 7 | Lo que no funciona, y lo que aprendí | 50 s | 6:55 |
| 8 | Informa en cuatro sectores. Predice en uno, y solo cuando no se riega. | 30 s | 7:25 |

## Las ocho diapositivas

### 1. Cuándo regar, y cuándo no fiarse del dato

15 segundos. Dilo con tus palabras, sin leer el título. «Mi proyecto es un gemelo digital del riego de una finca real, en Arnesano, en el sur de Italia. Tiene cinco sectores, cada uno con su sonda de humedad y su válvula, y llega una lectura cada diez minutos. El gemelo ayuda a quien programa el riego a responder dos preguntas: cuándo regar cada sector, y cuándo no fiarse del dato.» Pasa enseguida a la siguiente.

### 2. El problema: así fue agosto de 2025 en la finca

50 segundos. «Así se ve agosto de 2025 en el registro real, en mi maqueta. Tres datos. Uno: el tomate en suelo no está nunca en “Óptimo”: el registro no tiene ni un riego desde el 15 de julio. Puede que el cultivo hubiera terminado; el dato no lo dice, y eso lo tiene que comprobar una persona. Dos: el arándano pasa casi dos tercios del tiempo por debajo de su umbral de estrés. Tres: la sonda del sector 3 está rota y marca cero desde julio. Una regla que solo mira el umbral diría “regar” todo el día por culpa de esa sonda.» Remata con la decisión: «Por eso mi gemelo quiere mejorar una decisión: cuándo regar cada sector, y cuándo no fiarse del dato. Es para quien programa el riego, y sabría que ha mejorado si hay menos horas de estrés gastando la misma agua.» Señala en la imagen: las plantas amarillas son estrés; el S2 en «Peligro»; el S3, «Sonda caída». Si preguntan cómo mides la mejora: con un registro de 2025 no puedo regar el pasado, así que no puedo medir la mejora real; mido lo que la hace posible (que avise bien, que no se fíe de un dato malo y que su previsión acierte). Si preguntan si el tomate ya estaba cosechado: no lo sé. Se regó de abril a junio y la última apertura de su válvula es del 15 de julio; mi hipótesis es que el ciclo terminó, y por eso ahí la decisión es preguntar si sigue habiendo cultivo, no regar. Qué queda fuera: cuánto regar (los litros) y regar solo. Las cifras son de python/resultados/simulacion_riego.md, del 25 de julio al 1 de septiembre, solo con lecturas válidas.

### 3. Lo que he construido: una sombra digital

45 segundos. Recorre el diagrama de izquierda a derecha, señalando cada caja. «Así funciona. La finca: reproduzco el registro real de 2025 como si los sensores midieran ahora; en la demo veréis también una finca simulada, que va rotulada. Los datos viajan por MQTT, que es como un tablón de mensajes por temas. Node-RED los valida, aplica las reglas, lanza los avisos y los guarda en InfluxDB. El gemelo, en Python, calcula qué humedad debería haber. Todo se ve en Grafana y en una maqueta 3D, y hay un asistente que solo puede leer. Al final, una persona: quien programa el riego.» Luego la decisión de diseño más importante: «Lo que vuelve es una recomendación a una persona, no una orden a la válvula. Por eso es una sombra digital y no un gemelo completo. Lo decidí así por tres motivos: no hay válvula a la que mandar, porque los datos son de 2025; ningún modelo mío sabe cuántos litros echar; y un riego automático equivocado cuesta cosecha, mientras que un aviso que llega tarde, no.» Si preguntan cuándo cerrarías el lazo: con el riego completo en el registro y un caudalímetro en el arándano, una habilidad mayor de 0,3 durante 30 días y enclavamientos (no regar con un dato caducado, un tope de litros al día y mando manual). Si preguntan por qué MQTT: es ligero, va por temas, asegura la entrega de los avisos (QoS 1) y avisa si un servicio se cae (testamento). Por qué Node-RED y Python separados: las reglas tienen que seguir avisando aunque se caiga el modelo. Más detalle: reservas «Arquitectura por capas» y «Por qué recomienda y no riega». CUANDO PASES la 7.1 con Docker en tu PC («verificar.py --simulacion» debe dar 62 de 62), cambia la cifra, la fecha y la versión de la línea de abajo.

### 4. El modelo: sabe qué humedad debería haber

45 segundos. «¿Qué aporta el modelo? Que sabe qué humedad debería haber. Probé cuatro formas de prever la humedad del arándano, siempre igual: entrenar con unos días y probar con días que el modelo no había visto. La referencia es la previsión más simple: suponer que mañana estará igual que hoy. A 24 horas, la ecuación que elegí falla por 0,68 puntos de humedad, y la referencia por 1,62. A 72 horas, 0,74 frente a 4,76. El aprendizaje automático, con tan pocos datos, se dispara a 22 puntos: por eso lo descarté.» Explica SINDy en una frase: «SINDy busca en los datos una ecuación sencilla: de una lista de términos posibles se queda con los pocos que explican cómo se seca el suelo.» Y el límite, sin que lo pregunten: «Esto vale para el arándano cuando no se riega, que es donde lo validé. En el calabacín no mejora a la referencia, así que ahí no se decide con él.» Si preguntan qué es FAO-56: el método de la FAO para calcular cuánta agua pierde un cultivo según el tiempo (temperatura, viento, sol, humedad del aire); es la física del modelo. Si preguntan por la habilidad: 1 menos el error del modelo dividido por el de la referencia; en el arándano, 0,58; en el calabacín, 0,06; positiva quiere decir mejor que la referencia. Si preguntan si la ecuación del servicio es la de la tabla: tiene la misma forma, pero la probada se entrenó del 1 al 4 de septiembre y se probó del 5 al 20; la que usa el servicio se reajustó después con más días (del 1 al 27). Más detalle: reserva «Cinco detectores, un protocolo».

### 5. Demostración: de la finca real a una que se riega sola

2 minutos y medio, en vivo. ANTES DE EMPEZAR: Docker en marcha; Node-RED en la pestaña 1; la maqueta (visor/gemelo_3d.html) en «En directo», conectada; una terminal en la carpeta del kit con «docker compose stop gemelo» escrito, sin pulsar Intro. Los segundos cuentan desde que pulsas ▶.

PASO 1, 30 s, datos reales. Pulsa «▶ Demo: agosto» y ve a la maqueta. «Esto es el registro real de 2025, como si los sensores midieran ahora: diez minutos de finca cada 0,2 segundos.» Señala el tomate en estrés con «Regar» y, hacia el segundo 8, «Sonda caída» en el S3: «no se fía de una sonda que marca cero». Justo después, en el arándano, «Subida brusca en 1 h»: «Esto lo añade el gemelo: esperaba que la humedad bajara y ha subido. ¿Un riego que no está en el registro? Al final os cuento qué era.» A los 18 s, sin tocar nada, se corta la red: «Este corte es real: el 25 de julio la finca se quedó horas sin datos. Sale un solo aviso, y cada valor dice que es viejo: caducado.» A los 25 s vuelve solo.

PASO 2, 70 s, lo más importante. Pulsa «▶ Demo: riego automático (simulación)» (con la 7.1 la de agosto se para sola; con la 7, pulsa antes «⏹ Parar») y mira la maqueta: todo pasa en 4 s. «Cambio de finca. Arriba lo pone: Simulación, no son datos de la finca. Es el mismo tiempo de agosto, pero aquí cada sector se riega solo cuando entra en estrés. Mirad: salta “Regar”, se abre la válvula (las líneas azules), la humedad sube y en cuatro segundos los cinco están en “Óptimo”. Es el lazo completo: dato, regla, riego y recuperación.» Hacia el segundo 30, el arándano toca su umbral y se riega solo: señálalo. Y lo que no puede faltar: «Ojo: esta válvula la abre el simulador, no mi sistema. Sobre la finca real, mi sistema solo recomienda. Y la simulación no está validada: usa la ecuación del gemelo y unos supuestos, así que enseña el lazo, pero no predice el agua.»

PASO 3, 25 s, fallo provocado. En la terminal, Intro. Abajo en la maqueta sale «Gemelo caído: sus previsiones no se actualizan» en menos de 1 s. «Paro el gemelo a propósito. La maqueta lo sabe al momento. Los datos y las reglas de Node-RED siguen funcionando; lo único que se para son las previsiones del gemelo. El sistema no depende de una sola pieza.» Luego «docker compose start gemelo» y vuelve «Gemelo en marcha».

Ensayado el 6 de diciembre con la 7.1 sin Docker: estos tiempos salen igual, el cambio de demo no cuela ninguna lectura de agosto y, al arrancarlo, el gemelo vuelve solo a los modelos de la simulación (docs/evidencias/ensayo_demo_exposicion_7_1_2026-12-06.txt). SI ALGO FALLA, no insistas: en la maqueta, «Simulación con riego» y ▶ (va grabada, sin Docker), o enseña la captura y di que es la simulación grabada. CON 7 MINUTOS: solo pasos 1 y 2. Si preguntan quién abre la válvula: el controlador del simulador (finca_simulada.py), con la misma condición que el aviso «Regar»; Node-RED reproduce el resultado y no manda ninguna orden (reserva «La finca simulada»).

### 6. El gemelo encontró un fallo del dato

60 segundos. Es el resultado principal: cuéntalo despacio. «¿Os acordáis del aviso del arándano en la demo? El gemelo calcula con cada lectura la humedad que esperaba. En el arándano, la humedad subía una y otra vez sin ningún riego apuntado: avisaba unas tres veces al día. Mi primera idea fue que faltaba un caudalímetro. El 3 de diciembre lo comprobé con una fuente que ningún modelo había visto: la telemetría en bruto de la válvula, que es la gráfica de abajo. La válvula se abre unas quince veces al día, cinco minutos cada vez. Y al procesar el dataset se tiraron como ruido los riegos de menos de quince minutos. Resultado: al registro le falta el 89 % del riego del arándano, y casi la mitad del del calabacín.» Remata: «El gemelo no encontró una avería: encontró que el dato estaba incompleto. Y eso explica por qué su previsión falla cuando se riega.» Si preguntan por la precisión de los avisos: con quince riegos al día casi cualquier hora tiene uno cerca, así que esto confirma la causa, pero no mide lo bien que acierta cada aviso; y un 19 % de los saltos no tiene apertura ni en bruto. Si preguntan por los dos primeros saltos de la gráfica (a las 6:00 y a las 6:40), que no tienen barra debajo: a esa hora la válvula abierta es la del calabacín, no la del arándano; pasa en 46 de los 656 saltos del arándano. No sé la causa (un ramal compartido o una válvula mal etiquetada son hipótesis, no hechos) y lo cuento como límite. Más detalle: reserva «Calidad del dato y mensajería».

### 7. Lo que no funciona, y lo que aprendí

50 segundos. Dilo sin que te lo pregunten: reconocer los límites suma. «Lo que no funciona. Uno: el gemelo no prevé el arándano cuando se riega; en agosto su habilidad es −6,4, peor que no prever, y el propio panel lo marca. La causa es la del hallazgo: el modelo no conoce el riego. Dos: la finca simulada no está validada. Usa la ecuación del gemelo y unos supuestos, así que enseña cómo se cerraría el lazo, pero no predice cuánta agua haría falta. Tres: en el calabacín la previsión no mejora a la referencia. Cuatro: la seguridad es de laboratorio.» Y lo que aprendiste: «Dos fallos no los cazaron las pruebas automáticas; salieron al usarlo. Con Docker, la comprobación pasó entera, pero al leer su salida la tabla para quien decide decía “sin datos” de sectores que tenían datos. Y el 6 de diciembre, al pasar de la demo real a la simulación sin pararla, noté que la simulación no parecía ir bien: el rótulo decía simulación y los datos eran los reales. Los dos están corregidos. La lección: probaba cada pieza por separado; ahora pruebo también secuencias de uso.» Si preguntan por los fallos de la tabla: eran tres; la tabla se fiaba del último aviso de cada sector y no quitaba el «sin datos» cuando la sonda volvía dentro de un aviso de red; el gemelo decía «regar ya» justo en el umbral, y la regla es por debajo; y tras un salto usaba una previsión de antes del salto (docs/08, tabla 8.7). Otros límites: el CONOPS no se ha contrastado con nadie ajeno al proyecto, y los umbrales son los del dataset, sin validar con quien cultiva. Si preguntan qué harías con el calabacín: un modelo de dos compartimentos (el bulbo que moja el gotero y el resto del suelo) y una segunda sonda.

### 8. Informa en cuatro sectores. Predice en uno, y solo cuando no se riega.

30 segundos. «Para cerrar: ¿en qué nivel queda? En la escala de la asignatura, informativo, nivel 2, en los cuatro sectores con sonda que funciona. Predictivo, nivel 3, solo en el arándano y solo cuando no se riega. El 4 no lo alcanza: los escenarios existen, pero no están validados. Y el 5, regar solo, lo descarté por diseño: solo existe en la simulación. Es una sombra digital que recomienda. Lo que más valor ha dado no es la previsión: es que dice cuándo no fiarse del dato, y que encontró que al registro le faltaba el riego. El siguiente paso es devolvérselo y recalibrar el modelo. Gracias.» Si preguntan por la IA: he usado Claude para generar código, análisis y redacción; está declarado en la plantilla, con lo que he ejecutado y comprobado yo. Di solo lo que sea verdad el día de la exposición (reserva «Uso de inteligencia artificial»). Si preguntan por qué el sector 3 está en el 0: su sonda marca 0 % desde julio; el sistema solo detecta el fallo y avisa.

## Diapositivas de reserva (turno de preguntas)

No se enseñan salvo que pregunten. Cubren la finca simulada, por qué no riega solo, el propósito y el CONOPS, la arquitectura, las cifras de la cadena, qué pasa cuando algo cae, la calidad del dato, los detectores, el asistente y el uso de IA.

### La finca simulada: qué es real y qué no

Reserva por si preguntan por la simulación con riego automático. Lo primero, siempre: no son datos de la finca, y por eso va rotulada en la maqueta, en MQTT (tema finca/origen, retenido), en InfluxDB, en Grafana y en verificar.py. Por qué existe: en agosto de 2025 el tomate no se regó ni una vez y el arándano pasó el 63 % del tiempo por debajo de su umbral de estrés; eso es el hallazgo, pero no deja ver el lazo completo. La simulación responde a «¿y si se hubiera regado al entrar en estrés?». Qué es real: el tiempo (temperatura, viento, radiación, lluvia), los umbrales de cada cultivo y el caudal de cada válvula, que son del dataset; y el coeficiente de cultivo, de FAO-56 (tomate 1,15; calabacín 0,95; bayas 1,05). Qué es supuesto: el agua útil de la zona de raíces (40 milímetros en suelo, 12 en la maceta, 20 en el arándano) y la superficie que riega cada válvula (de 6,5 a 12 metros cuadrados), elegida para que el calabacín y el arándano gasten un agua parecida a la real de agosto (61 frente a 63 litros al día, y 32 frente a 35). Eso es un ajuste, no una validación. Quién abre la válvula: el controlador del simulador (finca_simulada.py), con la misma condición que la alerta «regar» de Node-RED: tres lecturas seguidas, 30 minutos, por debajo del umbral. Cierra a tres cuartos de la franja óptima. Tiene enclavamientos: sin lectura válida no riega, a los 30 minutos sin lectura cierra y no pasa de 8 horas de válvula al día. Node-RED no manda ninguna orden: reproduce el fichero simulado igual que reproduce el registro real. Por eso los botones de fallo no cambian el riego simulado. Por qué no valida el gemelo: la planta simulada usa la misma ecuación que el gemelo, así que acierta por construcción (residuo de 0,22 puntos). Sirve para comprobar que la cadena hace lo que debe: 128 avisos «regar», uno por riego, y ninguna falsa alarma. Qué pasa con otros supuestos (tabla 6.16): con la mitad o el doble de agua útil y un 30 % más o menos de superficie, los cinco sectores siguen por encima del 94 % del tiempo en Óptimo; lo que cambia es el número de riegos (de 67 a 254) y el agua (de 161 a 357 litros al día). Por qué el arándano riega al 70 % y no al 50 % del dataset: porque 50 está por debajo de su umbral de estrés; con ese umbral pasaría el día en estrés sin que nadie regara, que es lo que pasa en los datos reales. Y lo que no cambia: el sistema real sigue siendo una sombra digital que recomienda; para cerrar el lazo de verdad haría falta el riego completo en el registro y un modelo que sepa dosificar.

### Por qué recomienda y no riega

Reserva por si preguntan por qué no riega solo. «La decisión más difícil fue renunciar a lo más vistoso: que el gemelo riegue solo. Tres motivos. Uno: no hay válvula; mi activo es un registro real de 2025 que reproduzco por MQTT. Dos: ningún modelo mío sabe cuánto sube la humedad con un riego, así que recomendar litros sería inventar. Tres: un riego automático equivocado cuesta cosecha; un aviso tardío, no. Por eso, en los términos de la asignatura, esto es una sombra digital con una persona en el lazo: el dato llega solo y lo que vuelve es una recomendación.» Si preguntan cuándo cerraría el lazo: con el riego completo en el registro, habilidad mayor de 0,3 sostenida 30 días y enclavamientos. Si preguntan cómo se vería: lo enseño en la demo, pero sobre una finca simulada, que no son datos de la finca; ahí el riego lo decide el simulador y mi sistema solo lo reproduce (reserva «La finca simulada»). El asistente tampoco puede actuar.

### La decisión que mejora el gemelo

Reserva por si preguntan por el propósito, los usuarios o el CONOPS. «Antes de elegir tecnología fijé cuatro cosas. La decisión: cuándo regar cada sector, y cuándo no decidir. Para quién: para quien programa el riego. El dataset da para cada sector un umbral de humedad para empezar a regar y otro para parar; una regla así depende de que la sonda mida bien, y una de las cinco está averiada desde julio. Cómo sabría que ha mejorado: menos horas de estrés con la misma agua y ningún día decidido con un dato malo. Y qué dejo fuera: cuánto regar y regar automáticamente.» Decir en voz alta el límite: trabajo con un registro de 2025, así que no puedo medir la mejora; mido lo que la hace posible.

### Arquitectura por capas

Reserva para preguntas de arquitectura. Ideas que defender: un único conector (para conectar la plataforma real solo cambia el reproductor); las reglas y la validación viven junto al broker y siguen avisando si se cae el servicio de los modelos (comprobado); todo se comunica por MQTT, así que la maqueta, el gemelo y Node-RED escuchan lo mismo sin conocerse. Por qué Node-RED y Python separados: las reglas tienen que sobrevivir al modelo, y los modelos necesitan NumPy. Por qué InfluxDB 2.7: series temporales con etiquetas y la misma pila que la práctica de Helsinki; riesgo: Flux está en mantenimiento y no existe en InfluxDB 3. Borde y nube: lo que avisa vive en el borde; histórico, paneles y entrenamiento podrían ir a la nube; si hubiera actuación, la decidiría el borde.

### Lo medido en la cadena real

Reserva por si preguntan si la demo es de verdad o por las cifras de la cadena. «Lo que habéis visto no es un vídeo. El 3 de diciembre pasé agosto entero por la cadena real: 113 018 mensajes en 18 minutos, y coinciden con los de la grabación de referencia. 269 avisos, todos con entrega garantizada y ninguno repetido. Y lo he levantado con Docker en mi PC: el 3 de diciembre la comprobación automática pasó 53 de 53, y el 6, con la versión 7, 61 de 61, con InfluxDB y las consultas de Grafana.» Si preguntan si son idénticos: el 3 de diciembre lo fueron, uno a uno. El 4, después de quitar una espera de TCP en el broker, diez avisos de vuelta del vigilante llevan la hora de la lectura anterior: llegan en otro orden dentro de la misma fila. Está contado en el apartado 8.4.2. Si preguntan por la latencia: 1,3 milisegundos de mediana de la lectura a la salida del gemelo, y la decisión más rápida del sistema tiene una ventana de diez minutos. CUANDO PASES la 7.1 en tu PC (62 con --simulacion; 61 con --con-fallo y agosto), cambia la cifra y la fecha de la tarjeta azul y guarda el fichero de registro/.

### Qué pasa cuando algo falla

Reserva para preguntas sobre robustez y sobre qué pasa si algo cae. Regla general: ante la duda, el sistema no decide. Sin dato válido no recomienda regar ni dejar de regar: dice «revisar la sonda» y marca el valor como caducado (falla en cerrado para la recomendación, que es lo seguro cuando quien actúa es una persona). El asistente sin servicio contesta que no responde, no inventa una cifra. Lo que sí sigue abierto son los avisos por reglas: viven en Node-RED, junto al broker, y no dependen del servicio de los modelos (comprobado con el gemelo parado). La caída del broker es el punto débil: las lecturas van sin acuse y sin cola, y las de ese rato se pierden; 75 filas de la demo acelerada, que a velocidad real sería como mucho una lectura por sonda. El sistema lo detecta y lo dice, no lo esconde. Siguiente paso: entrega con acuse y sesión persistente en el conector. Los tres fallos de la primera pasada: una sonda que seguía callada al volver la red no recibía su aviso; la alarma de residuo no se rearmaba si el residuo cambiaba de signo; y la maqueta pintaba una sonda congelada como «sonda caída». Contarlo suma: es la prueba de que el ensayo sirvió para algo.

### Calidad del dato y mensajería

Reserva para preguntas de datos y comunicaciones. Lectura inválida: borrar el hueco lo haría indistinguible de una sonda parada, y rellenar con el último valor fabricaría un dato que nadie midió; por eso se guarda en bruto y en cuarentena con su motivo. Hora: la marca la pone el origen (el campo ts de cada mensaje); en la demo acelerada InfluxDB guarda además la hora de llegada para poder verla en los últimos 30 minutos, y en ese caso la hora de origen se conserva en el propio dato; el límite es que la hora es local de Italia y no UTC. QoS 1 es «al menos una vez»: puede duplicar, así que quien consume tiene que dar el mismo resultado si el mensaje llega dos veces; en agosto llegaron 269 avisos y ninguno repetido, pero está preparado. Lecturas: QoS 0; si cae el broker se pierden las de ese rato (75 filas de demo en 15 s, que a velocidad real sería una lectura) y el sistema avisa del hueco. Latencia: se diseña con el percentil 95, no con la media.

### Cinco detectores, un protocolo

Reserva para preguntas sobre la detección. Por qué no los otros: EWMA detecta los 65 eventos del arándano pero con 114 avisos por semana, y en el calabacín detecta menos (10 de 27); Isolation Forest detecta dos más en el calabacín (17 de 27) a cambio de casi cuatro veces más avisos, y menos en el arándano (48 de 65). Por qué dos escalas: un riego que falta en el registro es un escalón; a 10 minutos deja una sola lectura rara y el gemelo la asimila; a una hora el escalón dura una hora y la regla de tres lecturas lo ve. La banda de una hora se eligió para dar como mucho un aviso al día en el entrenamiento (presupuesto de carga de alarmas). CUSUM degenera porque la sonda mide de punto en punto y la desviación robusta sale casi nula. Honestidad: el evento se etiqueta con una regla física, es una hipótesis; y los criterios de aceptación se escribieron con los resultados a la vista, no son una prueba ciega. La comprobación independiente es la de la telemetría en bruto.

### El asistente traduce, no actúa

Reserva para preguntas sobre la capa inteligente. El modelo de lenguaje traduce la pregunta a filtros con un esquema cerrado; el gemelo calcula. Por eso no puede inventar una cifra: no la calcula él. Por defecto ni siquiera hay modelo de lenguaje: responden unas reglas, gratis y reproducibles; el modelo es opcional y local. Dónde ejecutarlo según la sensibilidad del dato: aquí no sale ningún dato de la finca, ni a un modelo local ni a uno en la nube, y lo comprueba una prueba, no la buena voluntad de quien escribe la pregunta. Si el proveedor cae: la respuesta informativa sale igual por reglas y lo indica; actuar no puede en ningún caso. La nota de 0,83 es la del traductor por reglas, que es el que funciona por defecto. Lo no hecho: no lo he probado con un modelo de lenguaje real, solo con uno simulado; y los 6 fallos del conjunto ciego están documentados (por ejemplo, confunde «¿es fiable la previsión?» con pedir la previsión).

### Uso de inteligencia artificial

Reserva por si preguntan por el uso de IA. ANTES DE EXPONER: completa la tercera tarjeta con lo que hayas hecho de verdad y borra el aviso naranja. Solo cuenta lo que hayas ejecutado tú y sepas explicar: por ejemplo, las 83 pruebas automáticas, cinco preguntas tuyas al asistente, haber abierto los dos paneles de Grafana con la demo en marcha. Lo que no hayas hecho, no lo declares. Lo que ya es tuyo y puedes contar: lo desplegaste, encontraste los fallos del arranque y el 23 de noviembre preguntaste por qué el arándano no se regaba nunca y si faltaba algún dato esencial. La telemetría en bruto contestó a esa pregunta el 3 de diciembre: faltaba el 89 % del riego. Y el 3 de diciembre por la noche pasaste verificar.py con Docker en tu PC (53 de 53) y avisaste de que no veías la simulación: al leer tu salida aparecieron los tres fallos de la vista de decisión. Eso es comprobación tuya, con fecha y con fichero. La finca simulada: el 4 de diciembre viste en la maqueta que el tomate y el arándano pasaban casi toda la demo en estrés y pediste un riego automático simulado a partir de lo que se sabe de esos cultivos; el diseño (una finca aparte, siempre rotulada) y todos sus números son de la herramienta. No la declares como comprobada hasta haberla visto en tu PC y poder explicar de dónde sale cada parámetro. El 6 de diciembre la levantaste con Docker (61 de 61) y, usándola, viste que la simulación no se comportaba como esperabas: eran datos reales con el rótulo de simulación. Lo encontraste tú; el diagnóstico y la corrección (7.1) son de la herramienta. Qué decir: la herramienta generó la mayor parte del código y redactó la documentación a partir de los resultados; mi trabajo ha sido elegir el activo, desplegarlo, encontrar los fallos, decidir qué se quedaba fuera y entender cada parte lo bastante como para defenderla. La versión exacta del modelo es la que figure en la aplicación: anótala en la plantilla del campus. Si te piden explicar algo que no sabes, dilo: es mejor que improvisar.

## Chuleta: los conceptos en palabras sencillas

Para estudiarla antes de ensayar. Si te preguntan algo y no lo sabes, dilo: «eso no lo he comprobado» suma más
que inventar.

- **Modelo, sombra y gemelo.** Un *modelo digital* no recibe datos solo. Una *sombra digital* recibe los datos
  del activo solos, pero lo que vuelve no es automático. Un *gemelo digital* recibe y actúa solo, en los dos
  sentidos. El mío es una sombra digital con una persona en el lazo: el dato llega solo y vuelve una
  recomendación.
- **MQTT.** Un tablón de mensajes por temas: cada sensor publica en su tema (por ejemplo, `finca/sector5/suelo`)
  y quien quiera se suscribe. El broker (Mosquitto) reparte. *QoS 1*: el mensaje llega al menos una vez (lo usan
  los avisos). *Retenido*: el broker guarda el último mensaje del tema para quien se conecte después (así sabe la
  maqueta si los datos son de la finca o de la simulación). *Testamento*: mensaje que el broker publica si un
  servicio se cae sin despedirse; por eso sale «Gemelo caído» al momento.
- **Node-RED.** Programación con cajas y flechas. Aquí reproduce el registro como si fueran sensores, valida cada
  lectura, calcula el estado de cada sector, lanza los avisos (regar, sonda caída, red caída…), guarda en
  InfluxDB y tiene los botones de la demo.
- **InfluxDB y Grafana.** InfluxDB guarda series temporales: cada dato con su hora. Grafana dibuja paneles
  encima; la vista para quien decide tiene la tabla «Qué hacer en cada sector».
- **ET0 y FAO-56.** La ET0 es el agua que pierde un cultivo de referencia por evaporación y transpiración, según
  el tiempo que hace (temperatura, viento, sol, humedad del aire). FAO-56 es el manual de la FAO que da cómo
  calcularla. El balance hídrico: la humedad del suelo baja con la ET0 y sube con el riego y la lluvia.
- **SINDy.** Busca en los datos una ecuación sencilla: prueba muchos términos posibles y se queda con los pocos
  que hacen falta. En el arándano dice que el suelo se seca en proporción a la ET0, y más deprisa cuanto más
  húmedo está. La que usa el servicio: `dθ/dt = −2,08·θ·ET0 − 13,4·θ²·ET0` (θ, la humedad de 0 a 1).
- **Residuo.** Lo medido menos lo que esperaba el gemelo. Si se sale de su banda (±2 puntos en el arándano),
  avisa: «Sube más de lo esperado» o «Subida brusca en 1 h». Así encontró el riego que faltaba en el registro.
- **Habilidad.** 1 menos el error del modelo dividido por el de «mañana igual que hoy». Cero: igual que la
  referencia; positiva: mejor; negativa: peor. Arándano sin riego, 0,58. Calabacín, 0,06. Arándano en agosto,
  con riego, −6,4.
- **RLS (recalibración en línea).** Con cada hora limpia corrige un parámetro del balance (cuánto seca la ET0),
  sin salirse de la mitad ni del doble del valor calibrado. Si el error de esa hora pasa de 1 punto, no aprende.
- **Dato caducado.** Más de 30 minutos sin lectura: el valor se sigue enseñando, pero marcado, y no se decide con
  él.
- **Umbrales.** Por debajo del umbral de estrés hay que regar: 40 % en el tomate en suelo, 60 % en la maceta,
  80 % en el calabacín y 70 % en el arándano. Más abajo está el punto de marchitez: «Peligro».
- **Telemetría en bruto y registro procesado.** El dataset trae dos capas: lo que sale de los aparatos y un
  registro limpio cada 10 minutos. Al limpiarlo se tiraron los riegos de menos de 15 minutos; por eso al registro
  le falta el 89 % del riego del arándano.
- **Nivel de madurez (escala de la sesión 01).** 1 descriptivo, 2 informativo, 3 predictivo, 4 integral,
  5 autónomo, y 0 si no es un gemelo. El mío: 2 en cuatro sectores; 3 solo en el arándano y sin riego; el
  sector 3, 0; el 4, hecho pero sin validar; el 5, descartado (solo en la simulación).
- **CONOPS.** El concepto de operaciones: para quién es, qué decisión mejora, cómo se usa y qué queda fuera.
  Contrastarlo es enseñárselo a alguien ajeno al proyecto (por ejemplo, alguien que programe riegos) y apuntar
  qué cambiaría. No está hecho.
- **Simulación no es validación.** La finca simulada usa la misma ecuación que el gemelo, así que el gemelo
  acierta por construcción (su residuo es de 0,22 puntos). Sirve para enseñar el lazo y probar la cadena con un
  riego que funciona; lo validado es el arándano real de septiembre.

## Preguntas probables, con una respuesta corta

1. **¿Por qué no riega solo?** No hay válvula a la que mandar (los datos son de 2025), ningún modelo sabe cuántos
   litros echar, y un riego equivocado cuesta cosecha; un aviso tardío, no.
2. **¿Es un gemelo o una sombra?** Una sombra digital: el dato llega solo y vuelve una recomendación a una
   persona. El lazo automático solo existe en la simulación, y no cuenta como nivel alcanzado.
3. **¿Quién abre la válvula en la simulación?** El controlador del simulador (`finca_simulada.py`), con la misma
   condición que el aviso «Regar»: tres lecturas seguidas (30 minutos) por debajo del umbral. Cierra a tres
   cuartos de la franja óptima. Node-RED reproduce el resultado y no manda ninguna orden.
4. **Entonces, ¿qué demuestra la simulación?** Que la cadena hace lo que debe con un riego que funciona: 128
   avisos «Regar», uno por riego, y ninguna falsa alarma. No demuestra que el modelo acierte en la finca.
5. **¿Por qué SINDy y no una red neuronal?** Hay pocos datos: el aprendizaje automático falla por 22,6 puntos a
   72 horas. SINDy da una ecuación corta que se puede leer y contrastar con la física.
6. **¿Cómo lo validaste?** Entrené con el pasado (del 1 al 4 de septiembre) y probé con lo que vino después (del
   5 al 20), contra la previsión «mañana igual que hoy».
7. **¿Qué pasa si se cae la red, una sonda o el gemelo?** Red: si tres sectores o más dejan de llegar a la vez, no
   es una sonda sino la red, y sale un único aviso; cada valor sale «caducado». Sonda: «Sonda caída» si marca cero, o «sin datos» de ese
   sector. Gemelo: su testamento pone «Gemelo caído» y Node-RED sigue validando y avisando.
8. **¿Por qué Node-RED y Python separados?** Las reglas tienen que seguir avisando aunque se caiga el modelo, y
   los modelos necesitan las librerías de Python.
9. **¿Borde o nube?** Lo que avisa, en el borde, junto al broker. El histórico, los paneles y el entrenamiento
   podrían ir a la nube.
10. **¿Qué hace el asistente?** Traduce una pregunta («¿cuándo riego el calabacín?») a lo que el sistema ya sabe.
    Solo lee; si le pides que riegue, se niega, y si no lo sabe, lo dice.
11. **¿Por qué la demo va tan rápida?** Son 10 minutos de finca cada 0,2 segundos: un día en unos 29 segundos.
    La cadena es la misma que a tiempo real.
12. **¿El tomate no se regaba porque el sistema fallaba?** No lo sé: se regó de abril a junio y la última
    apertura es del 15 de julio. Mi hipótesis es que el ciclo terminó; ahí la decisión es preguntar si sigue el
    cultivo, no regar.
13. **¿Qué harías con más tiempo?** Reconstruir el riego desde la telemetría en bruto y recalibrar; un
    caudalímetro en el arándano; contrastar el CONOPS con quien cultiva; usuarios y cifrado en el broker.
14. **¿Cómo has usado la IA?** Claude para generar código, análisis y redacción. Está declarado en la plantilla
    del campus. Di qué has ejecutado y comprobado tú, y solo lo que sea verdad ese día.
