# Contraste del CONOPS, 9-dic-2026 (§1.10)

Persona: Pol Crespo Castilla, que estudió Ciencia y Tecnología de los Alimentos y no ha participado en el proyecto.
Leyó el CONOPS y vio también la presentación: en la respuesta 4 cita la diapositiva 21 (la de reserva «Qué pasa
cuando algo falla»). Contestó por escrito. Abajo, sus respuestas tal como las pasó el autor, sin corregir nada.
Los enunciados son los que pasó el autor y difieren en alguna palabra de los del documento 02 (por ejemplo,
«sección» por «sector» y «sensor» por «sonda»).

---

### 1. En una frase ¿qué hace este sistema?

Este sistema aconseja el momento de riego de cada sección de una finca y encuentra problemas en los sensores o en los datos para disminuir el estrés de los cultivos sin utilizar agua extra.

### 2. ¿Quién lo usaría y para qué?

Este sistema será utilizado por los agricultores o la persona responsable del programa de riego.

Esto les permitirá:

- Determinar el nivel de humedad de cada sección.
- Saber qué secciones necesitan riego y cuáles no.
- Recibir alertas sobre el sensor fallido o los datos.
- Predecir niveles de humedad para poder predecir posibles problemas.

Este sistema da información para tomar las mejores decisiones pero no reemplaza al gerente de riego.

### 3. Si el sistema indica que una sección necesita ser regada ¿quién abre el agua?

En condiciones reales el agricultor o el gerente de riego abrirían el agua.

El sistema solo aconseja el momento de riego pero no controla las válvulas porque utiliza los datos históricos del 2025 y no tiene una conexión de control con las válvulas reales.

En una simulación se abrirían automáticamente pero en realidad es el simulador el que realiza esta acción.

### 4. ¿Qué hace el sistema cuando un sensor se rompe o se corta la conexión?

El sistema detecta que un sensor específico dejó de enviar los datos y crea una alerta.

- **Sensor desconectado:** Envía la alarma y marca los datos como obsoletos.
- **Varias secciones desconectadas:** Envía la alarma y marca los datos como obsoletos.
- **El sensor sigue repitiendo el mismo valor:** Detecta que el sensor puede estar congelado y envía la alarma.
- **Fallo del sensor:** El sistema también puede enviar la notificación por correo electrónico.

El punto es que no utiliza ningún dato que sepa que están incorrectos para dar la recomendación sobre el riego. Prefiere advertir sobre posibles problemas en vez de cometer un error.

Durante las pruebas la detección del sensor desconectado tomó 2.6 segundos de la demostración.(Diapositiva en la página 21).

### 5. ¿Cuál es la parte menos entendida o qué cambiarías?

Cambiaría tres puntos:

1. **Para distinguir mejor la granja real de la simulación.** Es crucial mostrar la diferencia de que en la granja real el sistema da el consejo y en la simulación el riego ocurre automáticamente.

2. **Para explicar mejor lo que obtiene el agricultor.** Yo daría un ejemplo del mensaje al agricultor: "La sección 5 necesita riego porque el nivel de humedad previsto va a bajar al 30% dentro de 4 horas". Esto haría la utilidad del sistema obvia.

3. **Para simplificar la explicación de los modelos matemáticos.** Los modelos FAO-56, SINDy y PINN podrían ser difíciles de entender para los no expertos en el campo. Yo primero explicaría el problema que cada uno de ellos resuelve y pondría las fórmulas en las diapositivas de reserva.
