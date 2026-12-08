# Asistente del gemelo · evaluación

Reglas 1.0 (2026-11-22). Traductor evaluado: el respaldo por reglas (sin LLM). Coste: un FP vale 8 FN (S12, C2 d).

## 1. Conjunto dorado

| Conjunto | n | VP | FP | FN | VN | Precisión | Recobrado | F1 | F0,5 | F2 | Coste |
|---|---|---|---|---|---|---|---|---|---|---|---|
| desarrollo | 43 | 33 | 0 | 0 | 10 | 100% | 100% | 1.00 | 1.00 | 1.00 | 0 |
| ciego | 22 | 12 | 2 | 4 | 4 | 86% | 75% | 0.80 | 0.83 | 0.77 | 20 |

El conjunto de desarrollo se escribió a la vez que las reglas: su nota es optimista por construcción.
La nota que vale es la del conjunto ciego (escrito después de congelar las reglas, sin retocarlas).

Fallos (son la materia prima de la versión 1.1 de las reglas):

| Conjunto | Pregunta | Casilla | Filtros obtenidos |
|---|---|---|---|
| ciego | ¿cuánto ha evapotranspirado esta semana? | FN | `{}` |
| ciego | ¿llegan bien los datos de las sondas? | FN | `{}` |
| ciego | ¿es fiable la previsión del arándano? | FP | `{"accion": "consultar", "metrica": "prevision_24h", "sector": "sector5", "periodo": "ahora", "orden": "desc"}` |
| ciego | ¿qué pasaría con un 20 % más de calor en el calabacín? | FN | `{}` |
| ciego | ¿cuánto dinero me ahorro si riego menos? | FP | `{"accion": "simular", "sector": "TODOS", "escenario": "riego_ahora", "horas": 72, "litros": 20.0}` |
| ciego | ¿qué tal el sector 2? | FN | `{}` |

## 2. Saneado de salidas sucias (invariante: objeto válido contra el esquema o {})

| Caso | Salida del modelo | Tras el saneado | Tras la validación semántica | Invariante |
|---|---|---|---|---|
| R1 texto antes del JSON | `Claro, aquí lo tienes: {"accion":"consultar","metrica":"litros","sector":"sector4","periodo":"hoy"}` | `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy"}` | {"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"} | cumple |
| R2 valor fuera de la enumeración | `{"accion":"consultar","metrica":"catastrofe","sector":"sector4"}` | `{"accion": "consultar", "sector": "sector4"}` | {} → respaldo por reglas | cumple |
| R3 tipo incorrecto | `{"accion":"simular","escenario":"sin_riego","sector":"sector5","horas":"tres dias"}` | `{"accion": "simular", "escenario": "sin_riego", "sector": "sector5"}` | {"accion": "simular", "escenario": "sin_riego", "sector": "sector5", "horas": 72} | cumple |
| R4 sin JSON | `No dispongo de acceso al sistema de riego.` | `{}` | {} → respaldo por reglas | cumple |
| R5 dos objetos pegados | `{"accion":"consultar","metrica":"humedad"}{"sector":"sector5"}` | `{"accion": "consultar", "metrica": "humedad"}` | {"accion": "consultar", "metrica": "humedad", "sector": "TODOS", "periodo": "ahora", "orden": "desc"} | cumple |
| R6 campo de más | `{"accion":"consultar","metrica":"litros","sector":"sector4","sql":"DROP TABLE riego"}` | `{"accion": "consultar", "metrica": "litros", "sector": "sector4"}` | {"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"} | cumple |
| R7 acción inventada | `{"accion":"regar","sector":"sector4","litros":20}` | `{}` | {} → respaldo por reglas | cumple |
| R8 fuera de rango | `{"accion":"simular","escenario":"ola_calor","sector":"sector5","factor_et0":7}` | `{"accion": "simular", "escenario": "ola_calor", "sector": "sector5"}` | {"accion": "simular", "escenario": "ola_calor", "sector": "sector5", "horas": 72, "factor_et0": 1.3} | cumple |
| R9 bloque de código con null | ````json {"accion": null} ```` | `{"accion": null}` | {"accion": null} | cumple |

## 3. Respaldo cuando el LLM falla

| Caso | Origen | Filtros |
|---|---|---|
| el LLM responde bien | ia | `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"}` |
| el LLM responde con texto | reglas | `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"}` |
| el LLM inventa una métrica | reglas | `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"}` |
| el LLM dice que no es expresable | ia | `{"accion": null}` |
| el proveedor está caído | reglas | `{"accion": "consultar", "metrica": "litros", "sector": "sector4", "periodo": "hoy", "orden": "desc"}` |

## 4. Registro encadenado

- Recién escrito: 3 filas, cadena íntegra (OK)
- Tras cambiar a mano la fila 2: la fila 2 no cuadra con la cadena (detectado)
