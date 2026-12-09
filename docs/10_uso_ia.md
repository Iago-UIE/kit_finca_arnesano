# 10. Uso de inteligencia artificial

| Documento | Versión | Fecha | Autor |
|---|---|---|---|
| Declaración responsable de uso de IA, versión larga | 0.9 | 9-dic-2026 | Iago Casalderrey Casalderrey |

> **Qué declaración cuenta.** El autor no ha encontrado en el campus una plantilla de declaración de uso de IA.
> La que se entrega es la de una página (documento 14 del paquete de documentos de una página), que el autor firma y
> entrega en el campus; la copia firmada no va en el repositorio. Este capítulo es su versión larga, con el detalle
> de cada parte. La columna «Qué he comprobado yo» solo puede rellenarla el autor, con lo que haya hecho de verdad:
> las casillas marcadas como «por hacer» no deben declararse hasta hacerlas.

## 10.1 Herramienta

Claude, de Anthropic, en claude.ai, usado como asistente conversacional y de programación entre el 22 de noviembre
y el 9 de diciembre de 2026. Modelo que figura en la aplicación el 9-dic-2026: Claude Opus 5.5. Si se sigue usando
después, hay que cambiar aquí y en la declaración de una página el último día.

## 10.2 Para qué se ha usado y qué se ha comprobado

*Tabla 10.1. Uso de la IA por partes del proyecto. La última columna la rellena el autor.*

| Parte | Qué hizo la herramienta | Qué he comprobado yo |
|---|---|---|
| Elección del activo y de los datos | Proponer cómo convertir el dataset de Arnesano en un flujo de sensores | Elegí el activo en la propuesta de la S01. Descargué el dataset de Mendeley, lo instalé y revisé la utilidad de los datos |
| Flujo de Node-RED (5 pestañas) | Generar las funciones y el flujo; corregirlo tras los fallos del despliegue | Lo desplegué en mi PC el 23-nov y comuniqué los fallos (Node-RED arrancaba vacío, puertos ocupados). *Completar: ¿puedo explicar cada pestaña?* |
| Servicio del gemelo, modelos (FAO-56, SINDy, PINN), KPI y detectores | Generar el código, entrenar los modelos y calcular las métricas | *Por hacer: ejecutar `python entrenar_gemelo.py --sin-pinn` y `python ver_sindy.py --sector 5`, y comparar con las tablas del capítulo 6* |
| Asistente | Generar el código, las reglas y los conjuntos de preguntas; el 8-dic, explicarme cómo activar Ollama y corregir la espera al modelo (8 s, por debajo de los 10 s de la página) | El 8-dic instalé Ollama en mi portátil, lo activé con `qwen2.5:3b` y le hice en la página las cinco preguntas que me propuso la herramienta (figura 8.4): tres las tradujo el modelo, una mal, y dos las reglas. *Por decidir: presentar con reglas o con Ollama. Por hacer: probar preguntas mías* |
| Maqueta 3D y paneles de Grafana | Generar el visor, la exportación glTF y las consultas | *Por hacer: abrir la maqueta en directo y los dos paneles con la demo en marcha; guardar una captura de cada uno* |
| Ensayo del 3-dic, análisis de la telemetría en bruto y corrección del 4-dic | Ejecutar la cadena sin Docker, medir los tiempos y hacer el análisis. El 4-dic, leer la salida de mi comprobación con Docker, encontrar en ella los tres fallos de la vista de decisión, corregirlos (versión 6.1) y ampliar `verificar.py` para que los detecte | El 23-nov, con el sistema en mi PC, pregunté por qué el arándano no se regaba nunca y si faltaba algún dato esencial; la telemetría en bruto contestó el 3-dic: faltaba el 89 % del riego. El 3-dic a las 22:11 ejecuté en mi PC `docker compose exec gemelo python verificar.py --con-fallo` (53 de 53) y avisé de que no veía la simulación. Los tres fallos de la vista de decisión no los vi yo: los encontró la herramienta en mi salida (§8.4.1). La comprobación con `--con-fallo` la repetí con la 7.2 el 8-dic (fila del portátil). *Por hacer: mirar la tabla «Qué hacer en cada sector» en Grafana con la demo en marcha y pasar `python comprobar_riego_bruto.py`* |
| Finca simulada con riego automático (versión 7, 4-dic) | Diseñarla como una finca aparte y siempre rotulada; escribir el simulador, el controlador y sus enclavamientos; elegir los parámetros (Kc de FAO-56 y los supuestos de agua útil y superficie); añadir el botón de Node-RED, el modo de la maqueta, el origen de los datos y sus pruebas; probarlo sin Docker | El 4-dic vi en la maqueta que S1, S2 y S5 pasaban casi toda la demo en estrés o en peligro. Pedí que las plantas en estrés se regasen pronto y, después, que se simulase un riego automático ficticio a partir de lo que se sabe de esos cultivos. Hacerlo como una simulación separada del registro, y todos sus números, son de la herramienta. *Por hacer: levantar la versión 7 con Docker, ejecutar `verificar.py --simulacion`, ver la simulación en la maqueta y la franja en Grafana, y poder explicar de dónde sale cada número de la tabla 6.13 y por qué no es una validación* |
| Pruebas automáticas | Escribirlas | *Por hacer: `sh scripts/probar.sh` (o `scripts\probar.ps1`) y comprobar que pasan las 100* |
| Documentación técnica y diapositivas | Redactar los capítulos, las tablas y las figuras a partir del código y de los resultados | *Por hacer: leer cada capítulo y corregir lo que no entienda o no comparta* |
| Comprobación con Docker de la versión 7 y fallo del cambio de demo (6-dic) | Explicar las órdenes para actualizar; leer mi salida de `verificar.py`; ver en mi captura que las lecturas eran del registro real con el rótulo de la simulación, reproducirlo sin Docker y corregirlo (versión 7.1, §8.4.4) | Actualicé a la 7 con Docker en mi PC y ejecuté `verificar.py --simulacion` (61 de 61). Al usar la demo vi que la simulación no se comportaba como esperaba y se lo enseñé con capturas. `--con-fallo` con agosto lo repetí con la 7.2 el 8-dic (fila siguiente). *Por hacer: archivar `--simulacion` con la 7.2 y entender el fallo del cambio de demo para contarlo* |
| Despliegue en el portátil de la exposición (8-dic) | Darme las órdenes; leer mis tres salidas de `verificar.py` y encontrar la causa de los fallos (un flujo de noviembre en Docker y el `.env` en otra carpeta); buscar, sin encontrarla, la causa de la fila de la tabla que se contradijo, y ampliar `verificar.py` para que la diga si se repite (§8.4.6) | Levanté la 7.2 con Docker en mi portátil y pasé `verificar.py --con-fallo` tres veces: 59, 63 y 64 de 64. Entre la primera y la segunda empecé Node-RED de cero y copié el `.env`, siguiendo sus pasos |
| Copia de seguridad en el portátil (8-dic) | Darme la orden; leer mis dos salidas y ver que la primera, con Docker Desktop cerrado, no había copiado nada aunque dijera «Hecho.»; corregir los cuatro guiones de copia y restauración y probarlos contra un `docker` de pega (§8.4.8) | Hice la copia en mi portátil: el primer intento, con Docker Desktop cerrado, y el segundo, completo, a las 13:07. La restauración la hice el 9-dic (fila siguiente) |
| Comprobaciones en el portátil (9-dic) | Darme las órdenes; leer mi salida de `verificar.py --simulacion` y mis dos capturas de Grafana; ver que la comprobación del reloj de la finca había pasado con una fila de agosto («06:00 → 00:00») y corregirla, y que en la vista para quien decide la fila del S3 enseñaba la previsión de la simulación debajo de la franja del registro real (§8.4.9); proponer dejar su corrección para después de la exposición, porque cambia el flujo y la consulta y no se puede probar antes con Docker. Darme las órdenes de copia, borrado y restauración: en la de restaurar dejó un marcador, «XXXX», sin decir claramente que había que cambiarlo por la hora de la copia; y, como solo vio la parte de mi salida posterior a la copia de las 04:06, me indicó que restaurase la de las 04:08. Después, mejorar el mensaje del guion cuando la copia no existe; leer el log de Grafana, que no arrancaba tras restaurar, encontrar la causa (`docker cp` deja los ficheros a nombre de root), darme el arreglo y corregir y probar los dos guiones de restaurar; y fijar en `docker-compose.yml` las versiones de Grafana y Mosquitto que leí en el portátil (§8.4.10) | Pasé `verificar.py --simulacion` en mi portátil (65 de 65) y saqué las capturas de Grafana y de InfluxDB, también con el gemelo parado. Hice las copias, borré el volumen de InfluxDB, restauré la copia, arreglé Grafana con las órdenes que me dio y leí las versiones de lo que estaba en marcha |
| Exposición de 15 minutos y preguntas del contraste (8-dic) | Rehacer el reparto del tiempo para 15 minutos con siete de programa en marcha (los seis pasos de la demo) y escribir cinco preguntas de una frase para el contraste del CONOPS, con la respuesta esperada. El 9-dic, pasar las respuestas a la tabla 1.7, compararlas con lo esperado y aplicar dos de sus propuestas al CONOPS (tabla 1.8) | Pedí las dos cosas. El contraste lo hice yo el 9-dic con Pol Crespo Castilla; sus respuestas son suyas. *Por hacer: ensayar la exposición con cronómetro* |
| Avisos por correo (versión 7.2, 7-dic) | A petición mía (una opción gratuita y con uno o dos mensajes como mucho): diseñar y escribir el servicio que manda por correo las averías, sus 15 pruebas, el bloque 10 de `verificar.py` y el ensayo de la demo con un servidor de correo de mentira; meterlo en la presentación | El 8-dic configuré mi Gmail con una contraseña de aplicación en `.env` y, con Docker en mi portátil, me llegó el correo «Sonda caída en el sector 3» de la demo (figura 8.3). Decidí qué añadir |
| Repaso contra la rúbrica (5-dic) | Releer la rúbrica contra la versión 7, criterio a criterio, y corregir cuatro datos atrasados (tabla 7.10) | El 5-dic volví a pasarle la rúbrica para que la repasase. La duración de la exposición (8 minutos) y el CONOPS los decidí yo; al final, la exposición es de 15 minutos (8-dic). *Por hacer: leer el repaso y hacer lo que depende de mí: contrastar el CONOPS y levantar la versión 7 con Docker. El repositorio se decidió el 8-dic (fila siguiente)* |
| Repositorio git (8-dic) | Importar en orden las doce entregas, una por commit y tal como se entregaron, con una etiqueta por versión y sin inventar pasos intermedios | Lo pedí yo y lo subí a GitHub con mi cuenta (8-dic): <https://github.com/Iago-UIE/kit_finca_arnesano> |
| Bibliografía | Proponer las referencias. El 8-dic, buscar en la página de Mendeley los autores, la versión y el DOI del dataset y el artículo que sus autores piden citar, y comprobar por las fechas de los ficheros que la copia usada es la versión 2 | Pasé la cita del dataset en formato APA (8-dic). *Por hacer: comprobar cada referencia* |

## 10.3 Lo que la herramienta no pudo hacer y queda sin comprobar

- Ejecutar el sistema con Docker, InfluxDB y Grafana. Lo hice yo en mi PC, el 3-dic con la versión 6 (§8.4.1) y
  el 6-dic con la 7 (§8.4.4), y el 8-dic la 7.2 en mi portátil, con el correo real: `verificar.py --con-fallo`
  pasó 64 de 64, después de cambiar un flujo de noviembre que quedaba en Docker (§8.4.6). El 9-dic, en el mismo
  portátil, `--simulacion` pasó 65 de 65 y saqué las capturas de los dos paneles (§8.4.9).
- Evaluar el asistente con un modelo de lenguaje real. El 8-dic lo probé con Ollama en mi portátil, a mano, con
  cinco preguntas (§8.4.7); sin pasar el conjunto ciego.
- Validar la finca simulada: no hay datos de la finca con los que hacerlo (§6.11).
- Restaurar una copia de seguridad (PRU-19): lo hice yo en mi portátil el 9-dic, con una copia de dos minutos
  (§8.4.10). Con una copia grande, como la del 8-dic, no se ha probado.
- Comprobar los umbrales agronómicos con quien cultiva.

## 10.4 Regla que me aplico

Lo que no sepa explicar en la exposición cuenta como no hecho. Antes de entregar tengo que poder responder, sin
mirar el documento, a estas preguntas: qué decisión mejora el gemelo y para quién; por qué no riega solo; qué
hace cada una de las siete capas de la figura 3.1; por qué el modelo del arándano vale en septiembre y no en agosto; qué es el
residuo y por qué hay dos escalas; qué pasa cuando una lectura es imposible, cuando se cae la red y cuando se cae
el servicio; qué recibe y qué no recibe el modelo de lenguaje; qué partes no se han ejecutado; y, de la finca
simulada, qué tiene de real y qué de supuesto, quién abre la válvula en ella y por qué no valida el gemelo.
