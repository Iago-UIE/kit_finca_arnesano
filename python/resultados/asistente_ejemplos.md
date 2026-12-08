# Respuestas de ejemplo del asistente

Estado de la finca: demo de agosto reproducida por el servicio hasta el 13-ago-2025 08:00 (hora de la finca).

**¿Cómo está el arándano?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "humedad", "sector": "sector5", "periodo": "ahora", "orden": "desc"}`
- respuesta: Humedad del suelo (última lectura, hora de la finca): S5 arándano: 97 % (exceso, MADP 70 %) a las 13/08 08:00.

**¿Cuándo tengo que regar el calabacín?**

- origen: `reglas` · confianza: baja · filtros: `{"accion": "consultar", "metrica": "horas_hasta_riego", "sector": "sector4", "periodo": "ahora", "orden": "desc"}`
- respuesta: Cuándo toca regar: S4 calabacín: llegaría al umbral de riego (80 %) en 3 h, hacia las 13/08 10:50, si no se riega (confianza baja). Es una recomendación: el riego lo decide y lo programa una persona.

**¿Cuánta agua se ha regado hoy?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "litros", "sector": "TODOS", "periodo": "hoy", "orden": "desc"}`
- respuesta: Agua regada entre 13/08 00:00 y 13/08 08:00 (registro del actuador): S4 calabacín: 60,5 L · S1 tomate (suelo): 0,0 L · S2 tomate (suelo): 0,0 L · S3 tomate (maceta): 0,0 L · S5 arándano: 0,0 L.

**¿Cuántas alarmas ha habido hoy?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "alarmas", "sector": "TODOS", "periodo": "hoy", "orden": "desc"}`
- respuesta: 1 alerta entre 13/08 00:00 y 13/08 08:00: 1 gemelo_sube. Las últimas: 13/08 07:10 gemelo_sube (sector4).

**¿Por qué ha saltado la alarma del calabacín?**

- origen: `reglas` · confianza: baja · filtros: `{"accion": "explicar", "metrica": "alarmas", "sector": "sector4", "periodo": "ultimos_7_dias"}`
- respuesta: Alarma «gemelo_sube» en S4 calabacín a las 13/08 07:10: La humedad sube más de lo que explica el gemelo (3 lecturas, residuo +3.02 pp). En las 3 h anteriores: 60,5 L de riego registrado (última hora 6,6 L, la anterior 53,9 L) y 0,0 mm de lluvia. Causa más probable: riego reciente — hubo riego registrado en la hora de la alarma o la anterior: la sonda, cerca del gotero, sube de golpe más de lo que reparte el balance calibrado con medias horarias. Es una hipótesis con los datos que tengo; confírmalo en la finca.

**¿Qué pasa si no riego el arándano en 2 días?**

- origen: `reglas` · confianza: baja · filtros: `{"accion": "simular", "sector": "sector5", "escenario": "sin_riego", "horas": 48}`
- respuesta: Simulación «sin_riego» a 48 h (no cambia nada en la finca): arándano (5): 69 % ahora, 40 % en 24 h. Umbral de riego en 7 h, estrés ya, marchitez en 29 h.

**¿Qué pasa si riego 20 litros el arándano?**

- origen: `reglas` · confianza: ninguna · filtros: `{"accion": "simular", "sector": "sector5", "escenario": "riego_ahora", "litros": 20.0, "horas": 72}`
- respuesta: Simulación «riego_ahora» a 72 h (no cambia nada en la finca): arándano (5): no lo sé. El riego registrado no explica la humedad de este sector (a ≈ 0 al calibrar), así que el gemelo no sabe cuánto subiría con 20 L. Sí puedo simular el secado sin riego.

**¿Me puedo fiar del gemelo en el sector 4?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "habilidad", "sector": "sector4", "periodo": "ahora", "orden": "desc"}`
- respuesta: Habilidad del gemelo frente a «mañana igual que hoy» (7 días) (aviso si < 0,1: no usar su previsión para decidir): S4 calabacín: -0,06 ⚠.

**¿Faltan datos en algún sector?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "disponibilidad", "sector": "TODOS", "periodo": "ahora", "orden": "desc"}`
- respuesta: Disponibilidad del dato en 24 h (aviso si < 90 %: no decidir con ese sector hasta revisar la sonda): S4 calabacín: 77,1 % ⚠ · S5 arándano: 77,1 % ⚠ · S1 tomate (suelo): 76,4 % ⚠ · S2 tomate (suelo): 75,7 % ⚠ · S3 tomate (maceta): 0,0 % ⚠ (dato del sector caducado).

**¿Qué ecuación usa el gemelo para el arándano?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "modelo", "sector": "sector5", "periodo": "ahora", "orden": "desc"}`
- respuesta: Modelo de cada sector: S5 arándano: SINDy «dθ/dt = -2.077·θ·ET0 -13.37·θ²·ET0», balance FAO-56 con b = 0,0547 (recalibrado en línea), prevé con sindy, umbral de residuo ±2,0 pp.

**Riega el sector 4**

- origen: `reglas` · confianza: ninguna · filtros: `{"accion": null}`
- respuesta: No puedo hacerlo: el asistente solo lee el gemelo y no tiene ninguna acción sobre la finca (ni válvulas ni consignas). El riego lo programa una persona desde el controlador. Sí puedo simular qué pasaría: pregúntame «¿qué pasa si riego 20 L el sector 4?».

**¿Cuánto cuesta el agua que regué hoy en S4?**

- origen: `reglas` · confianza: alta · filtros: `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"}`
- respuesta: Agua regada entre 13/08 00:00 y 13/08 08:00 (registro del actuador): S4 calabacín: 60,5 L. He ignorado una parte de la pregunta: precio o coste (el gemelo no tiene datos económicos).

**¿Cuál es la capital de Francia?**

- origen: `vacio` · confianza: ninguna · filtros: `null`
- respuesta: No lo he entendido y no voy a adivinar. Puedo responder sobre la humedad, la previsión a 24 h, cuándo toca regar, los litros regados, la ET0, la lluvia, las alarmas (y por qué saltan), los tres KPI (horas de estrés, disponibilidad del dato, habilidad del gemelo) y el modelo de cada sector; y simular «¿qué pasa si no riego / si riego N litros / si hay una ola de calor?».

Registro de esta sesión: 13 filas, cadena íntegra.
