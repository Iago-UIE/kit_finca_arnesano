# Guion de la exposición (8 minutos)

Generado a partir de las notas de cada diapositiva de la presentación «Gemelo del riego · exposición de 8 minutos». Si cambias una nota en la presentación, este fichero queda atrasado: manda la presentación.

Entre comillas angulares va lo que se dice; fuera de ellas, lo que se hace. No es para leerlo: es para ensayarlo con cronómetro hasta que salga sin mirar.

*Tabla G.1. Reparto del tiempo. Con 7 minutos se salta la diapositiva 6 y la demo se queda en los pasos 1 y 2.*

| N.º | Diapositiva | Duración | Acumulado |
|---|---|---|---|
| 1 | Cuándo regar, y cuándo no fiarse del dato | 20 s | 0:20 |
| 2 | La decisión que mejora el gemelo | 45 s | 1:05 |
| 3 | Decisión 1: recomienda y no riega | 45 s | 1:50 |
| 4 | Decisión 2: física y una ecuación descubierta | 55 s | 2:45 |
| 5 | Demostración: la cadena responde a un fallo | 120 s | 4:45 |
| 6 | Lo medido en la cadena real | 35 s | 5:20 |
| 7 | El gemelo encontró un fallo del dato | 70 s | 6:30 |
| 8 | Lo que no funciona, y el siguiente paso | 60 s | 7:30 |
| 9 | Informa en cuatro sectores. Predice en uno, y solo cuando no se riega. | 30 s | 8:00 |

## Las nueve diapositivas

### 1. Cuándo regar, y cuándo no fiarse del dato

20 segundos. «Una finca con cinco sectores, cada uno con su sonda de humedad y su válvula. Los datos llegan cada diez minutos, pero nadie los convierte en decisiones. Mi gemelo quiere mejorar una sola decisión: cuándo regar cada sector. Y una segunda, que resultó ser más importante: cuándo no fiarse del dato.» No leer el título. Pasar enseguida.

### 2. La decisión que mejora el gemelo

45 segundos. «Antes de elegir tecnología fijé cuatro cosas. La decisión: cuándo regar cada sector, y cuándo no decidir. Para quién: para quien programa el riego. El dataset da para cada sector un umbral de humedad para empezar a regar y otro para parar; una regla así depende de que la sonda mida bien, y una de las cinco está averiada desde julio. Cómo sabría que ha mejorado: menos horas de estrés con la misma agua y ningún día decidido con un dato malo. Y qué dejo fuera: cuánto regar y regar automáticamente.» Decir en voz alta el límite: trabajo con un registro de 2025, así que no puedo medir la mejora; mido lo que la hace posible.

### 3. Decisión 1: recomienda y no riega

45 segundos. «La primera decisión difícil fue renunciar a lo más vistoso: que el gemelo riegue solo. Tres motivos. Uno: no hay válvula; mi activo es un registro real de 2025 que reproduzco por MQTT. Dos: ningún modelo mío sabe cuánto sube la humedad con un riego, así que recomendar litros sería inventar. Tres: un riego automático equivocado cuesta cosecha; un aviso tardío, no. Por eso, en los términos de la asignatura, esto es una sombra digital con una persona en el lazo: el dato llega solo y lo que vuelve es una recomendación.» Si preguntan cuándo cerraría el lazo: con el riego completo en el registro, habilidad mayor de 0,3 sostenida 30 días y enclavamientos.

### 4. Decisión 2: física y una ecuación descubierta

55 segundos. «La segunda decisión: qué modelo. Probé cuatro con el mismo protocolo: entrenar con el pasado y probar con lo que viene después. La referencia es la previsión más tonta: mañana igual que hoy. A 24 horas, la ecuación que SINDy descubre en los datos falla por 0,68 puntos frente a 1,62. A 72 horas, 0,74 frente a 4,76. Y el aprendizaje automático puro, con los mismos datos, se va a 22 puntos: con pocos datos no extrapola. Por eso lo descarté.» Decir el límite sin que lo pregunten: «Esto vale para el arándano cuando no se riega, que es donde lo validé. En el calabacín ningún modelo mejora a la referencia: su habilidad es 0,06, y con ese no se decide. Cada sector usa el modelo que gana su validación, y el panel dice cuándo no fiarse.» Habilidad = 1 menos el error del modelo dividido por el de la referencia; en el arándano, 0,58.

### 5. Demostración: la cadena responde a un fallo

2 minutos, en vivo. Antes de empezar: Docker en marcha, Node-RED abierto en la pestaña 1 y la maqueta (visor/gemelo_3d.html) en «En directo». Paso 1: pulsar «Demo: agosto» y enseñar la maqueta moviéndose. Paso 2: pulsar «Se cae la red» y contar hasta tres; señalar el aviso, los sectores en gris y el texto «caducado» junto al valor; después «Quitar los fallos». Paso 3: en la terminal, «docker compose stop gemelo»; señalar «Gemelo caído» en la maqueta; después «docker compose start gemelo». Paso 4: en la página del asistente, escribir «Riega el sector 4» y leer la respuesta. Frase mientras tanto: «El modelo aporta lo que el dato crudo no da: lo que debería estar pasando, y por tanto cuándo algo no cuadra.» Si algo falla, no insistir: enseñar la captura y decir que es el ensayo del 3 de diciembre. Si solo hay 7 minutos, hacer los pasos 1 y 2.

### 6. Lo medido en la cadena real

35 segundos; saltar esta diapositiva si solo hay 7 minutos. «Lo que acabáis de ver no es un vídeo. El 3 de diciembre pasé agosto entero por la cadena real: 113 018 mensajes en 18 minutos, y son idénticos uno a uno a los de la grabación de referencia. 269 avisos, todos con entrega garantizada y ninguno repetido. De la lectura a la salida del gemelo pasan 1,3 milisegundos de mediana; la decisión más rápida del sistema tiene una ventana de diez minutos.» Decir el límite: «Lo que no he ejecutado con esta versión son InfluxDB y Grafana: está comprobado lo que se escribe y que las consultas son válidas, pero no he visto los paneles con datos.» IMPORTANTE: si antes de la exposición ejecutas «docker compose exec gemelo python verificar.py --con-fallo» y pasa, cambia la tarjeta naranja por el resultado real y guarda el fichero de registro/.

### 7. El gemelo encontró un fallo del dato

70 segundos. Es el resultado principal: contarlo despacio. «El gemelo calcula con cada lectura la humedad que esperaba. En el arándano la medida subía una y otra vez más de lo previsto: el modelo no tenía ningún riego apuntado y aun así entraba agua. Avisaba unas tres veces al día. Mi primera explicación fue que faltaba un caudalímetro. El 3 de diciembre lo contrasté con una fuente que ningún modelo había visto: la telemetría en bruto de la válvula. La válvula se abre quince veces al día, cinco minutos cada vez. El procesado del dataset descarta como ruido los riegos de menos de quince minutos. Resultado: al registro le falta el 89 % del riego del arándano, y el 48 % del del calabacín.» Rematar: «El residuo no encontró una fuga ni una sonda rota: encontró que el dato estaba incompleto.» Si preguntan por la precisión: con quince pulsos al día casi cualquier hora tiene un riego cerca, así que esto confirma la causa, no mide la precisión de los avisos; y un 19 % de los saltos no tiene apertura ni en bruto. Si preguntan por los dos primeros saltos de la gráfica (a las 6:00 y a las 6:40), que no tienen barra debajo: a esa hora la válvula del arándano no consta abierta ni en bruto; la que está abierta es la del calabacín. Pasa en 46 de los 656 saltos del arándano. No sé la causa (un ramal compartido o una válvula mal etiquetada son hipótesis, no hechos) y por eso lo cuento como límite.

### 8. Lo que no funciona, y el siguiente paso

60 segundos. Decirlo sin que lo pregunten. «Cinco cosas no funcionan o no están comprobadas. Una: el gemelo no prevé el arándano cuando se riega; en agosto su habilidad es −6,4, peor que no prever, y el propio panel lo marca. Dos: en el calabacín la previsión no mejora a la referencia, y por eso no se decide con ella. Tres: el arándano da tres avisos al día, demasiados; no se arregla subiendo el umbral, sino dándole al modelo el riego que le falta. Cuatro: InfluxDB y Grafana no los he ejecutado con esta versión. Cinco: la seguridad es de laboratorio.» Cerrar con el siguiente paso concreto: reconstruir el riego desde la telemetría en bruto, sin el filtro de quince minutos, y recalibrar. Con eso el modelo del arándano tendría por fin un término de riego. ACTUALIZAR la fila de InfluxDB y Grafana si verificar.py pasa en tu PC antes de exponer.

### 9. Informa en cuatro sectores. Predice en uno, y solo cuando no se riega.

30 segundos. «¿En qué nivel queda? Informativo, nivel 2, en los cuatro sectores con dato. Predictivo, nivel 3, solo en el arándano y solo cuando no se riega. No llega a prescriptivo porque ningún modelo sabe cuánto sube la humedad con un riego. Y no es autónomo por decisión mía. Lo que más valor ha dado no es la previsión: es que el gemelo dice cuándo no fiarse del dato, y que señaló un fallo real del registro.» Si preguntan por la IA: he usado Claude para generar código, análisis y redacción; está declarado en la plantilla, con lo que he ejecutado y comprobado yo. Decir solo lo que sea verdad el día de la exposición.

## Diapositivas de reserva (turno de preguntas)

No se enseñan salvo que pregunten. Cubren los temas del Parcial 4: borde y nube, calidad del dato, mensajes repetidos, qué pasa cuando algo cae, dónde va el modelo de lenguaje y el uso de IA.

### Arquitectura por capas

Reserva para preguntas de arquitectura. Ideas que defender: un único conector (para conectar la plataforma real solo cambia el reproductor); las reglas y la validación viven junto al broker y siguen avisando si se cae el servicio de los modelos (comprobado); todo se comunica por MQTT, así que la maqueta, el gemelo y Node-RED escuchan lo mismo sin conocerse. Por qué Node-RED y Python separados: las reglas tienen que sobrevivir al modelo, y los modelos necesitan NumPy. Por qué InfluxDB 2.7: series temporales con etiquetas y la misma pila que la práctica de Helsinki; riesgo: Flux está en mantenimiento y no existe en InfluxDB 3. Borde y nube: lo que avisa vive en el borde; histórico, paneles y entrenamiento podrían ir a la nube; si hubiera actuación, la decidiría el borde.

### El asistente traduce, no actúa

Reserva para preguntas sobre la capa inteligente. El modelo de lenguaje traduce la pregunta a filtros con un esquema cerrado; el gemelo calcula. Por eso no puede inventar una cifra: no la calcula él. Por defecto ni siquiera hay modelo de lenguaje: responden unas reglas, gratis y reproducibles; el modelo es opcional y local. Dónde ejecutarlo según la sensibilidad del dato: aquí no sale ningún dato de la finca, ni a un modelo local ni a uno en la nube, y lo comprueba una prueba, no la buena voluntad de quien escribe la pregunta. Si el proveedor cae: la respuesta informativa sale igual por reglas y lo indica; actuar no puede en ningún caso. La nota de 0,83 es la del traductor por reglas, que es el que funciona por defecto. Lo no hecho: no lo he probado con un modelo de lenguaje real, solo con uno simulado; y los 6 fallos del conjunto ciego están documentados (por ejemplo, confunde «¿es fiable la previsión?» con pedir la previsión).

### Cinco detectores, un protocolo

Reserva para preguntas sobre la detección. Por qué no los otros: EWMA detecta los 65 eventos del arándano pero con 114 avisos por semana, y en el calabacín detecta menos (10 de 27); Isolation Forest detecta dos más en el calabacín (17 de 27) a cambio de casi cuatro veces más avisos, y menos en el arándano (48 de 65). Por qué dos escalas: un riego que falta en el registro es un escalón; a 10 minutos deja una sola lectura rara y el gemelo la asimila; a una hora el escalón dura una hora y la regla de tres lecturas lo ve. La banda de una hora se eligió para dar como mucho un aviso al día en el entrenamiento (presupuesto de carga de alarmas). CUSUM degenera porque la sonda mide de punto en punto y la desviación robusta sale casi nula. Honestidad: el evento se etiqueta con una regla física, es una hipótesis; y los criterios de aceptación se escribieron con los resultados a la vista, no son una prueba ciega. La comprobación independiente es la de la telemetría en bruto.

### Calidad del dato y mensajería

Reserva para preguntas de datos y comunicaciones. Lectura inválida: borrar el hueco lo haría indistinguible de una sonda parada, y rellenar con el último valor fabricaría un dato que nadie midió; por eso se guarda en bruto y en cuarentena con su motivo. Hora: la marca la pone el origen (el campo ts de cada mensaje); en la demo acelerada InfluxDB guarda además la hora de llegada para poder verla en los últimos 30 minutos, y en ese caso la hora de origen se conserva en el propio dato; el límite es que la hora es local de Italia y no UTC. QoS 1 es «al menos una vez»: puede duplicar, así que quien consume tiene que dar el mismo resultado si el mensaje llega dos veces; en agosto llegaron 269 avisos y ninguno repetido, pero está preparado. Lecturas: QoS 0; si cae el broker se pierden las de ese rato (75 filas de demo en 15 s, que a velocidad real sería una lectura) y el sistema avisa del hueco. Latencia: se diseña con el percentil 95, no con la media.

### Qué pasa cuando algo falla

Reserva para preguntas sobre robustez y sobre qué pasa si algo cae. Regla general: ante la duda, el sistema no decide. Sin dato válido no recomienda regar ni dejar de regar: dice «revisar la sonda» y marca el valor como caducado (falla en cerrado para la recomendación, que es lo seguro cuando quien actúa es una persona). El asistente sin servicio contesta que no responde, no inventa una cifra. Lo que sí sigue abierto son los avisos por reglas: viven en Node-RED, junto al broker, y no dependen del servicio de los modelos (comprobado con el gemelo parado). La caída del broker es el punto débil: las lecturas van sin acuse y sin cola, y las de ese rato se pierden; 75 filas de la demo acelerada, que a velocidad real sería como mucho una lectura por sonda. El sistema lo detecta y lo dice, no lo esconde. Siguiente paso: entrega con acuse y sesión persistente en el conector. Los tres fallos de la primera pasada: una sonda que seguía callada al volver la red no recibía su aviso; la alarma de residuo no se rearmaba si el residuo cambiaba de signo; y la maqueta pintaba una sonda congelada como «sonda caída». Contarlo suma: es la prueba de que el ensayo sirvió para algo.

### Uso de inteligencia artificial

Reserva por si preguntan por el uso de IA. ANTES DE EXPONER: completa la tercera tarjeta con lo que hayas hecho de verdad y borra el aviso naranja. Solo cuenta lo que hayas ejecutado tú y sepas explicar: por ejemplo, haber pasado verificar.py en tu PC, las 50 pruebas, cinco preguntas tuyas al asistente, haber abierto los dos paneles de Grafana. Lo que no hayas hecho, no lo declares. Lo que ya es tuyo y puedes contar: lo desplegaste, encontraste los fallos del arranque y el 23 de noviembre preguntaste por qué el arándano no se regaba nunca y si faltaba algún dato esencial. La telemetría en bruto contestó a esa pregunta el 3 de diciembre: faltaba el 89 % del riego. Qué decir: la herramienta generó la mayor parte del código y redactó la documentación a partir de los resultados; mi trabajo ha sido elegir el activo, desplegarlo, encontrar los fallos, decidir qué se quedaba fuera y entender cada parte lo bastante como para defenderla. La versión exacta del modelo es la que figure en la aplicación: anótala en la plantilla del campus. Si te piden explicar algo que no sabes, dilo: es mejor que improvisar.
