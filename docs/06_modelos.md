# 6. Modelos: fichas, calibración y validación

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A6 · Fichas de modelo y resultados de calibración y validación | 1.3 | 8-dic-2026 | Iago Casalderrey Casalderrey |

Código en `python/`. Resultados en `python/resultados/` (tablas, figuras y series). Modelos desplegados en
`python/modelos/gemelo.json`. La finca simulada (§6.11) tiene los suyos en `python/modelos/gemelo_simulada.json`.

## 6.1 Qué modelos hay y a qué servicio sirven

Los modelos forman una cadena: cada uno alimenta al siguiente.

*Tabla 6.1. Jerarquía de modelos y servicio del CONOPS al que sirve cada uno. Fuente: elaboración propia.*

| Eslabón | Modelo | Entra | Sale | Sirve a | Se ejecuta |
|---|---|---|---|---|---|
| 1 | **M1** · ET0 FAO-56 Penman-Monteith | Meteorología | ET0, mm/h | Todos los demás | En línea, con cada dato del tiempo |
| 2 | **M2** · Balance hídrico con recalibración (FAO-56 + RLS) | Humedad anterior, ET0, riego, lluvia | Humedad esperada, previsión a 24 y 72 h | CAP-03 prever; CAP-07 escenarios | En línea, con cada lectura |
| 2 | **M3** · Ecuación de secado descubierta con SINDy | Lo mismo | Lo mismo | CAP-03 (es el modelo que prevé en S5) | En línea |
| 3 | **M4** · Diagnóstico por residuo en dos escalas | Humedad medida menos esperada | Aviso con su causa probable | CAP-05 detectar lo que el modelo no explica | En línea |
| 4 | Indicadores de confianza (§6.7) | Histórico de una semana | Habilidad, disponibilidad, estrés | CAP-06 saber cuándo no decidir | En línea, cada hora |
| — | **M5** · PINN | Serie con huecos y ET0 | Humedad en los huecos | CAP-03, relleno de datos | Fuera de línea |
| — | Referencias: persistencia y *gradient boosting* | — | — | Contra qué se compara | Fuera de línea |
| — | **M6** · Finca simulada con riego automático (§6.11) | El tiempo real de agosto y parámetros de cultivo | Humedad y riego simulados de los cinco sectores | CAP-07: enseñar el lazo completo. **No son datos de la finca** | Fuera de línea; después se reproduce como el registro |
| 5 | **M7** · Asistente gobernado (§6.12) | Una pregunta en castellano y los datos del gemelo | Respuesta con evidencia, origen y confianza | CAP-08 responder sin actuar (U1, U4) | En línea, con cada pregunta |
| 5 | **M8** · Decisor de avisos por correo (§6.12) | Los avisos y el estado del gemelo | Un correo por avería, con tope | CAP-04 avisar a quien corresponde (U2) | En línea, en un servicio aparte |

Cada modelo tiene su ficha, con los campos de la plantilla de la guía (su tabla 10.3) [22], a veces con un nombre
más concreto: la lógica de operación es la ecuación o la regla, y los rangos van separados en validado y nominal.
En la notación de la guía, M1 a M8 son MOD-001 a MOD-008. El nivel de la guía (3, de equipo; 2, de sistema; 1, de
la finca entera) va en cada ficha; la primera columna de la tabla 6.1 es otra cosa: el orden en la cadena. La
ficha de M5 está en §6.13.

## 6.2 Datos, partición y protocolo de validación

- **Datos**: series horarias por sector, sacadas del CSV de 10 min con la regla de `datos.py` (una hora tiene dato
  si reúne 3 lecturas válidas o más). Solo son densos desde finales de julio: de febrero a junio llega entre el
  2 y el 25 % de las lecturas esperadas, según el sector y el mes.
- **Partición temporal**: se entrena con el pasado y se prueba con lo que viene después, nunca al revés.
- **Métrica**: RMSE de la previsión a 24 y a 72 h, en puntos de humedad, lanzando una previsión cada 6 h con las
  entradas que hubo. **Referencia**: la persistencia («igual que ahora»). **Habilidad** = 1 − RMSE del modelo /
  RMSE de la persistencia. Por debajo de 0,1, el modelo no aporta.
- **Qué se aparta**: las horas en las que la humedad sube más de 1,5 pp sin riego en el registro ni lluvia no
  entran ni en la calibración ni en la evaluación. La habilidad mide, por tanto, al modelo en el régimen que
  conoce. Lo que pasa fuera de ese régimen lo mide el KPI de habilidad en línea (§6.7).

*Tabla 6.2. Periodos de entrenamiento y de prueba, y condiciones de cada uno. Fuente: `entrenar_gemelo.py` y
`resultados/datos_horarios_s*.csv`.*

| Sector | Entrenamiento | Condiciones | Prueba | Condiciones | ¿Condiciones distintas? |
|---|---|---|---|---|---|
| S1 tomate | 1 a 25-ago (554 h) | Humedad 19-23 %, sin riego | 26-ago a 7-sep (266 h) | 19-20 %, sin riego | No: la humedad casi no cambia |
| S2 tomate | 1 a 31-ago (701 h) | 16-21 %, sin riego | 1 a 27-sep (563 h) | 14-17 %, sin riego | No |
| S4 calabacín | 20-jul a 31-ago (924 h) | 68-95 %, con riego (1489 L en el registro) | 1 a 27-sep (564 h) | 54-76 %, **sin riego** | **Sí**: más seco y sin riego |
| S5 arándano | 1 a 4-sep (95 h) | 53 → 19 %, sin riego | 5 a 20-sep (380 h) | 19 → 0 %, sin riego | En parte: la misma bajada, más abajo |

**Lo que este protocolo no es.** Las métricas y la referencia se fijaron en el guion de entrenamiento antes de
ejecutarlo. En cambio, la partición de S5 se eligió después de mirar los datos (agosto no servía), el umbral de
habilidad de 0,1 se fijó el mismo día en que salieron los resultados, y los criterios de aceptación de REQ-0017 y
REQ-0018 se escribieron el 27-nov con los resultados a la vista. No son pruebas ciegas. Sí lo son dos: el conjunto
de preguntas del asistente, escrito después de congelar sus reglas, y la comprobación con la telemetría en bruto
(§6.8), hecha el 3-dic con una fuente de datos que ningún modelo había visto.

## 6.3 Ficha M1 · ET0 FAO-56 Penman-Monteith

*Tabla 6.3. Ficha del modelo M1. Fuente: `python/fao56.py` y FAO-56 [4].*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-001 (M1) · v1: la ecuación de la norma, sin parámetros ajustados (`python/fao56.py`) |
| Nivel | 3, de equipo: la demanda de agua de la atmósfera, entrada común de los modelos de suelo. De comportamiento, físico |
| Propósito | Cuánta agua demanda la atmósfera cada hora. Es la entrada de todos los modelos de suelo |
| Tipo | Norma (caja blanca). No tiene parámetros ajustados |
| Entradas | Temperatura (°C), humedad relativa (%), viento a 10 m (km/h), radiación (W/m²), presión (hPa), fecha y hora; latitud 40,35° N |
| Salida | ET0 en mm/h, nunca negativa |
| Ecuación | Penman-Monteith horaria de FAO-56 (ecuación 53), con el viento pasado de 10 m a 2 m (ecuación 47) |
| Verificación | Reproduce el ejemplo 19 de FAO-56: 0,63 mm/h de día y ≈ 0 de noche, con error ≤ 0,02 mm/h (PRU-06, automática) |
| Rango nominal | El de la norma: cualquier clima con los cinco datos |
| Rango usado aquí | ET0 horaria de 0 a 0,80 mm/h; de 3,8 a 5,0 mm al día (julio a septiembre) |
| Límites | La meteorología es de reanálisis (celda de ERA5), no de una estación en la finca. Dentro del invernadero la ET0 real es otra: se usa la exterior para todos los sectores |
| Calibración | Ninguna: es la norma, sin parámetros que ajustar. Se verifica con el ejemplo 19 del FAO-56 (fila «Verificación») |
| Ejecución | En línea, en el servicio del gemelo, con cada dato del tiempo (cada 10 min de finca). Sin recursos especiales |
| Revalidación | Si cambia la fuente del tiempo (por ejemplo, una estación en la finca) o el lugar. PRU-06 la repite en cada `probar.sh` |

## 6.4 Ficha M2 · Balance hídrico con recalibración en línea

*Tabla 6.4. Ficha del modelo M2. Fuente: `python/modelos.py`, `gemelo.py` y `resultados/resumen.md`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-002 (M2) · v1: parámetros de `python/modelos/gemelo.json` del 22-nov-2026, los que usa el kit 7.2 |
| Nivel | 3, de equipo: el suelo de un sector. De comportamiento, caja gris |
| Propósito | Humedad esperada en la siguiente lectura y previsión a 24-72 h. Es el modelo que prevé en S4 |
| Tipo | Caja gris: la ecuación la pone la física y los datos ajustan cuatro parámetros |
| Ecuación | `dθ/dt = a·q·(1 − θ/100) − b·ET0·θ − k·max(θ − CC, 0) + c·P`, en pp/h |
| Entradas | θ anterior (%), ET0 (mm/h), riego q (L/h, del registro), lluvia P (mm/h) |
| Salidas | θ esperada, residuo, previsión a 24 h, horas hasta quedar por debajo del umbral de riego (hasta 72 h; comparación estricta, como la regla del dataset) |
| Parámetros | `a` respuesta al riego (pp/L), `b` respuesta a la ET0 (1/mm), `k` drenaje por encima de la capacidad de campo (1/h), `c` respuesta a la lluvia (pp/mm) |
| Calibración | Mínimos cuadrados sobre el error de **simulación a 24 h** (no el de un paso), con los parámetros acotados a valores positivos |
| Valores desplegados | S4: a = 0,489; b = 0,0066; k = 0,381; c ≈ 0. S5: a ≈ 0; b = 0,0708; c = 3,98. S1 y S2: todo ≈ 0 (no hay dinámica) |
| Recalibración | `b` se corrige con mínimos cuadrados recursivos (olvido 0,98) en las horas limpias y lejos de un riego, entre la mitad y el doble del valor calibrado. Si el error de la hora pasa de 1 pp, no aprende: eso no es evapotranspiración |
| Validación (S4) | RMSE a 24 h: **1,21 pp** con recalibración, 2,20 sin ella, 1,28 la persistencia. Habilidad **0,06**. A 72 h: 3,52 frente a 2,88 de la persistencia: **no la mejora** |
| Rango validado | S4: humedad de 54 a 95 %, ET0 hasta 0,8 mm/h |
| Límites | (1) Calibrado con riego y probado sin él: su habilidad es casi nula. (2) Al registro de riego con el que se calibró le falta la mitad del agua (§6.8), así que `a` está mal estimado. (3) De noche S4 pierde 0,4-0,6 pp/h con ET0 casi nula: es redistribución del agua del gotero, que este balance no tiene |
| Decisión que se toma con él | En S4 **no se decide el riego con su previsión**. El KPI de habilidad lo marca en aviso y el asistente contesta con confianza baja |
| Ejecución | En línea, con cada lectura (cada 10 min de finca), en el servicio del gemelo; `b` se recalibra en las horas limpias |
| Revalidación | Si el KPI de habilidad a 7 días baja de 0,1 durante 14 días seguidos, reentrenar; y al cambiar de cultivo o de temporada (tabla 8.14) |

## 6.5 Ficha M3 · Ecuación de secado descubierta con SINDy

*Tabla 6.5. Ficha del modelo M3. Fuente: `python/modelos.py` (clase `SINDySuelo`), `ver_sindy.py` y
`resultados/secado_arandano.png`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-003 (M3) · v1: coeficientes de `gemelo.json` del 22-nov-2026 |
| Nivel | 3, de equipo: el suelo del arándano (S5), donde es el modelo que prevé. De comportamiento, basado en datos con una restricción física |
| Propósito | Que los datos digan qué forma tiene la ecuación. Es el modelo que prevé en S5 |
| Tipo | Descubrimiento de ecuaciones por regresión dispersa (SINDy [5], con PySINDy [7]) |
| Entradas | La humedad anterior y la ET0 (mm/h). La biblioteca admite además el riego (q) y la lluvia (P) |
| Salidas | La humedad esperada en la siguiente lectura (campo `sindy` de `finca/gemelo/sectorN`) y, en S5, la previsión a 24 y 72 h (%) |
| Biblioteca de términos | θ; θ·ET0; θ²·ET0; q; θ·q; P. Sin término constante: la humedad no cambia «porque sí» |
| Restricción física | Se descarta toda ecuación en la que la evapotranspiración moje el suelo o el riego lo seque |
| Ecuación desplegada (S5) | `dθ/dt = −2,08·θ·ET0 − 13,4·θ²·ET0` (θ de 0 a 1): la pérdida es proporcional a la ET0 y crece con la humedad |
| Otros sectores | S4: solo sobrevive el término de riego (`0,065·q`), así que sin riego equivale a la persistencia. S1 y S2: `dθ/dt = 0` |
| Calibración (S5) | 95 horas (1 a 4-sep), sin riego ni lluvia. Umbral de dispersión τ = 0,2 |
| Validación (S5) | RMSE a 24 h: **0,68 pp** frente a 1,62 de la persistencia y 1,13 del balance. A 72 h: **0,74** frente a 4,76. Habilidad **0,58** (53 previsiones a 24 h y 29 a 72 h) |
| Rango validado | Humedad de 0 a 53 %, **sin riego**, ET0 hasta 0,6 mm/h, septiembre |
| Rango en el que se usa en la demo | Agosto: humedad de 53 a 87 %, con unos 15 pulsos de riego al día. **Fuera del rango validado** |
| Qué pasa fuera de rango | Habilidad en línea de **−6,4** en agosto: peor que no prever. El KPI lo marca el 90 % de las horas y el asistente lo dice |
| Límites | (1) No tiene término de riego: no sabe qué pasa al regar, y lo declara (un escenario de «riego ahora» responde «no lo sé»). (2) En septiembre la sonda baja hasta 0 %: o el sustrato se seca del todo o se retiró el cultivo o la sonda. La ecuación describe esa curva, sea cual sea su causa. (3) Cuatro días de entrenamiento |
| Ejecución | En línea, con cada lectura, en el servicio del gemelo |
| Revalidación | La de M2: KPI de habilidad por debajo de 0,1 durante 14 días seguidos, o cambio de cultivo o de temporada (tabla 8.14) |

## 6.6 Ficha M4 · Diagnóstico por residuo en dos escalas

*Tabla 6.6. Ficha del modelo M4. Fuente: `python/detectores.py`, función «Alarma de residuo» del flujo y
`resultados/detectores.csv`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-004 (M4) · v2: bandas recalculadas el 3-dic-2026 (`umbrales_recalculados` de `gemelo.json`), con la regla que se rearma cuando el residuo cambia de signo |
| Nivel | 3, de equipo: la sonda y el suelo de un sector. De diagnóstico: reglas sobre el residuo |
| Propósito | Avisar cuando la finca hace algo que el modelo no explica, y decir la causa probable |
| Tipo | Diagnóstico por reglas: umbral con confirmación en dos escalas (10 min y 1 h), elegido frente a EWMA, CUSUM e Isolation Forest (D-09, tabla 6.7) |
| Entrada | Residuo = humedad medida − esperada. A 10 min (un paso) y a 1 h (seis pasos sin corregir entre medias) |
| Regla | El residuo sale de su banda en 3 lecturas seguidas con el mismo signo. Un aviso por episodio; se rearma al volver a la banda o al cambiar de signo |
| Bandas | 10 min: ±4 desviaciones robustas, con un mínimo de 2 pp (2,0 en todos). 1 h: la menor banda que da como mucho 1 aviso al día con los datos con los que se ajusta el modelo desplegado (S4: 20-jul a 27-sep, ±4,5 pp; S5: 1 a 27-sep, ±2,0 pp) |
| Salidas | Un aviso por episodio cuando el residuo se sale de su banda, con su signo y su causa probable (tabla 6.8) |
| Calibración | Solo las bandas: a 10 min, ±4 desviaciones robustas del residuo, con un mínimo de 2 pp; a 1 h, la menor que da como mucho un aviso al día con los datos del modelo desplegado (fila «Bandas») |
| Por qué dos escalas | Un riego que falta en el registro es un escalón: a 10 min deja una sola lectura rara y el gemelo la asimila; a 1 h el escalón dura una hora y la regla lo ve |
| Validación | En datos que el modelo no vio. Evento = la humedad horaria sube más de 1,5 pp sin riego en el registro ni lluvia (tabla 6.7) |
| Límites | En S5 da 23,5 avisos por semana, muy por encima del presupuesto. La causa es real y diaria (§6.8): no se arregla subiendo el umbral, se arregla dándole al modelo el riego que le falta |
| Ejecución | En línea, con cada lectura: el residuo lo calcula el servicio del gemelo, y la alarma, Node-RED (pestaña 4) |
| Revalidación | Al reentrenar M2 o M3, porque las bandas salen de su residuo; y si los avisos por semana pasan de lo que alguien puede atender |

*Tabla 6.7. Detectores comparados con el mismo protocolo (S09). Fuente: `resultados/detectores.csv`, recalculado
el 3-dic-2026.*

| Detector | S4: eventos detectados | S4: avisos por semana | S5: eventos detectados | S5: avisos por semana |
|---|---|---|---|---|
| Umbral y confirmación, residuo de 10 min | 0 de 27 | 0,3 | 0 de 65 | 0,6 |
| **Umbral y confirmación, residuo de 1 h** | **15 de 27 (56 %)** | **3,7** | **52 de 65 (80 %)** | **23,5** |
| EWMA (λ = 0,2, umbral en el percentil 99) | 10 de 27 | 5,8 | 65 de 65 | 114 |
| CUSUM (umbral en el percentil 99) | 0 de 27 | 0 | 21 de 65 | 10,2 |
| Isolation Forest (umbral en el percentil 99) | 17 de 27 | 13,6 | 48 de 65 | 30,8 |

En esta comparación la banda de 1 h no es la desplegada: se recalcula solo con el tramo de entrenamiento de cada
sector (S4: 20-jul a 10-ago; S5: septiembre) y se prueba en el resto (S4: 11-ago a 27-sep; S5: 25-jul a 31-ago).
Sale ±5,0 pp en S4 (0,5 avisos al día en la prueba) y ±2,0 pp en S5 (3,4 al día), como se ve en
`resultados/curva_avisos_1h.png`.

Se eligió la segunda fila. EWMA detecta todos los eventos de S5, pero con 114 avisos por semana, y en S4 detecta
menos (10 de 27). Isolation Forest detecta dos eventos más en S4 a cambio de casi cuatro veces más avisos, y
menos en S5. Con esa carga nadie atendería los avisos [9]. CUSUM degenera porque la sonda mide de punto en punto y la desviación robusta sale casi nula.
**Cambio del 3-dic**: la prueba en vivo enseñó que la regla no se rearmaba cuando el residuo pasaba de un signo
al contrario sin pisar la banda. Se corrigió y se recalculó todo: en S5 los avisos de 1 h pasan de 104 a 124 y
los eventos detectados, de 49 a 52. Se publican las dos cifras porque el cambio se hizo después de ver un
resultado.

*Tabla 6.8. Modos de fallo, síntoma, detector y acción. Las veces son las de la demo de agosto. Fuente:
elaboración propia y grabación de la demo (tabla 8.5).*

| Modo de fallo | Síntoma en los datos | Lo detecta | Aviso | Quién actúa | Veces |
|---|---|---|---|---|---|
| Riego que falta en el registro | La humedad sube más de lo previsto durante 1 h | M4, residuo de 1 h | `gemelo_sube_1h` | U3: revisar el registro de riego | 131 |
| Riego concentrado junto a la sonda | Sube más de lo previsto en 30 min | M4, residuo de 10 min | `gemelo_sube` | U3 | 6 |
| Drenaje rápido, fuga o sonda | Baja más de lo previsto | M4 | `gemelo_baja_1h`, `gemelo_baja` | U2: revisar la línea | 51 y 2 |
| Gotero atascado o válvula que no abre | 30 min de válvula abierta y la humedad no sube 2 pp | Regla | `riego_sin_efecto` | U2 | 3 |
| Sonda averiada | Marca 0 % durante 6 h | Regla | `sonda_caida` | U2 | 1 (S3) |
| Sonda clavada | El mismo valor 48 h | Regla | `sonda_congelada` | U2 | 0 (provocada en la prueba) |
| Sonda o cable desconectado | Más de 120 min sin lectura | Vigilante | `sin_datos` | U2 | 9 |
| Pasarela o red | Callan 3 sectores o más | Vigilante | `red_caida` | U2 | 7 |
| Lectura imposible | Fuera de rango | Validación | Cuarentena | — | 15 |
| Cultivo con sed | Bajo el umbral de riego 30 min, válvula cerrada | Regla | `regar` | U1 | 43 |
| Cultivo en peligro | Bajo el punto de marchitez 30 min | Regla | `peligro` | U1 | 2 |
| El modelo deja de valer | Habilidad de 7 días por debajo de 0,1 | KPI | Estado «aviso» | U3: no usar la previsión | S4 y S5 casi todo agosto |

## 6.7 Indicadores de confianza y ficha M5 · PINN

*Tabla 6.9. Los tres KPI, con definición cerrada. Fuente: `python/kpis.py`.*

| KPI | Fórmula | Ventana | Umbral | Decisión que dispara |
|---|---|---|---|---|
| Horas en estrés hídrico | Horas con humedad media por debajo del MADP | 24 h móviles | ≥ 6 h | Revisar la programación del riego (o la sonda, si falta dato) |
| Disponibilidad del dato | Lecturas válidas / 144 × 100 | 24 h móviles | < 90 % | No decidir el riego de ese sector hasta revisar la sonda o la red |
| Habilidad del gemelo | 1 − RMSE del gemelo a 24 h / RMSE de la persistencia | 7 días, mínimo 24 pares | < 0,1 | No usar la previsión de ese sector; revisar y reentrenar |

Se descartó un cuarto, la eficiencia del agua (kg de fruto por m³), porque el dataset no trae cosecha ni
superficie. El KPI de estrés está en aviso casi siempre (del 86 al 99 % de las horas de agosto): con los umbrales
del dataset la finca vive por debajo de ellos. Un KPI siempre en rojo no decide nada: antes de usarlo hay que
contrastar los umbrales con quien cultiva.

**M5 · PINN (fuera de línea).** Una red neuronal θ(t) que pasa por las medidas y además cumple la ecuación de
secado de M3 donde no hay datos [6]. Arquitectura: 3 capas de 64 neuronas con rasgos de Fourier, 3000
iteraciones, peso de la física λ = 0,1. Prueba: se esconden 72 h del secado de S5 (1 a 12-sep) y cada método las
reconstruye. Error: **PINN 1,21 pp**, balance 2,00, SINDy 2,57 e interpolación lineal 2,62. Con λ = 1 el error
sube a 1,70: la ecuación no es perfecta y pegarse demasiado a ella empeora. Límites: una sola serie y un solo
hueco; entrenarla tarda minutos, y por eso no está en el servicio (decisión D-08). Su ficha está en §6.13 (tabla 6.19).

## 6.8 La comprobación independiente: el riego que el registro no trae

El residuo de M4 decía, desde noviembre, que en S5 entraba agua que el registro de riego no explicaba. La
hipótesis de entonces era que faltaba un caudalímetro. El 3-dic se contrastó con una fuente que ningún modelo
había usado: la **telemetría en bruto de las válvulas** del mismo dataset (`raw_actuators.csv`, un registro por
minuto), contando solo los registros observados físicamente.

![Figura 6.1. Arándano, 13 de agosto de 2025: humedad, riego en bruto y riego en el registro.](../python/resultados/riego_bruto_s5.png)

*Figura 6.1. Arándano (S5), 13-ago-2025. Arriba, la humedad de la sonda y el aviso del gemelo. Abajo, los
minutos de válvula abierta según la telemetría en bruto; el registro procesado no trae ninguno ese día. Fuente:
`python/comprobar_riego_bruto.py` con el dataset [8].*

*Tabla 6.10. Riego en bruto frente a riego en el registro, demo de agosto. Fuente:
`python/resultados/riego_bruto.md`.*

| | S4 calabacín | S5 arándano |
|---|---|---|
| Aperturas de la válvula en bruto | 284 (7,5 al día; 7 min de mediana) | 582 (15 al día; 5 min de mediana) |
| De menos de 15 minutos | 238 | 569 |
| Minutos de riego: bruto / registro | 2156 / 1112 | 3294 / 362 |
| **Riego que falta en el registro** | **48 %** | **89 %** |
| Saltos de humedad de 6 pp o más en 10 min | 171 | 656 |
| … con la válvula abierta en ese tramo o en el anterior, según el bruto | 114 (67 %); por azar, 23 % | 485 (74 %); por azar, 47 % |
| … explicados por el registro | 22 (13 %) | 20 (3 %) |
| … solo con la válvula del otro sector abierta | 25 (15 %) | 46 (7 %) |
| … sin ninguna apertura tampoco en bruto | 32 (19 %) | 125 (19 %) |
| Días con aviso de subida del gemelo / días con riego sin registrar | 33 / 35 | 37 / 38 |

**Qué significa.** El procesado del dataset descarta como ruido los riegos de menos de 15 minutos (README del
dataset, §5.1), y el arándano se riega justo así: a pulsos de 5 minutos. El agua «que nadie había apuntado» está
apuntada, pero en la capa en bruto. El residuo del gemelo señaló un fallo real del dato, no una fuga ni una sonda
rota. **Qué no demuestra**: con 15 pulsos al día, casi cualquier hora del día tiene un riego cerca (por azar, el
47 % de los tramos), así que esto confirma la causa de los avisos, pero no mide su precisión. Y un 19 % de los
saltos no tiene apertura ni en bruto: unos son el rebote de una lectura suelta baja y otros tienen la forma de un
pulso que no consta en ningún registro. Otro 7 % llega con la válvula del arándano cerrada y la del calabacín
abierta: en la figura 6.1 son los dos primeros saltos del día (a las 6:00 y a las 6:40). No se conoce la causa.

**Siguiente paso concreto.** Reconstruir el riego de S4 y S5 desde la telemetría en bruto, sin el filtro de 15
minutos, y volver a calibrar M2 y M3 con él. Entonces el modelo de S5 tendría un término de riego y se podría
validar en agosto, que es donde hace falta. No se ha hecho en esta entrega porque cambia los modelos, los
umbrales y todas las cifras a seis días de entregar.

## 6.9 Análisis de errores y límites de validez

*Tabla 6.11. Para qué vale cada modelo y para qué no. Fuente: elaboración propia a partir de las fichas.*

| Sector | Vale para | No vale para | Por qué |
|---|---|---|---|
| S5 arándano | Prever el secado de 1 a 3 días cuando no se riega | Prever en temporada de riego (agosto) ni decir cuánto regar | Validado solo sin riego y con humedad por debajo del 53 %; al registro le falta el 89 % del riego |
| S4 calabacín | Detectar subidas y bajadas que no cuadran; dar el estado | Decidir el riego con su previsión | Habilidad de 0,06 en prueba y de −0,17 en línea; al registro le falta el 48 % del riego |
| S1 y S2 tomate | Estado, avisos y KPI | Prever | La humedad no cambia: ningún modelo mejora a la persistencia |
| S3 tomate en maceta | Avisar de que la sonda está averiada | Todo lo demás | No hay dato |
| Finca simulada (M6), los cinco sectores | Enseñar el lazo completo y probar la cadena con un riego que funciona | Afirmar nada de la finca real: ni cuánta agua haría falta ni cuánto estrés se evitaría | El agua útil y la superficie son supuestos y no hay datos con los que validarla (§6.11) |

Tres errores propios encontrados y corregidos, con su fecha: el modelo lineal con suelo de humedad libre
inventaba un mínimo que no existía fuera del entrenamiento (noviembre; se fijó en 0); la regla de residuo no se
rearmaba al cambiar de signo (3-dic); y la interpretación del agua de S5 como «falta un caudalímetro» era
incompleta (3-dic, §6.8).

## 6.10 Encapsulación y reutilización

- **Los parámetros viajan en un JSON** (`gemelo.json`): ecuación, coeficientes, bandas, umbrales y modelo elegido
  por sector. Cualquier programa puede evaluarlos sin Python.
- **`GemeloSector`** (`gemelo.py`) encierra un sector: recibe meteorología, riego y lecturas y devuelve el valor
  esperado, el residuo y la previsión. No sabe nada de MQTT.
- **`Nucleo`** (`gemelo_servicio.py`) junta los sectores, el historial, los KPI y el asistente, también sin MQTT.
  Por eso el mismo código corre en el servicio, en las pruebas y en la grabación de la maqueta.
- **Servicio con interfaz**: por MQTT, `finca/cmd/gemelo` devuelve un escenario en `finca/gemelo/escenario/…`.
- **Servicios con API web**: el asistente (M7) contesta en `GET /asistente/pregunta?q=…` (Node-RED, puerto 1880)
  con la respuesta en JSON, y el decisor de correo (M8) ofrece `GET /correos`, `POST /prueba` y `POST /vaciar` en
  `127.0.0.1:8090`. Un programa puede usarlos sin saber nada de MQTT (§6.12).
- **No se ha exportado a FMU.** El modelo es una ecuación de un estado con cuatro parámetros: el JSON es más
  fácil de reutilizar que un FMU. Si hubiera que integrarlo en una herramienta de simulación, el paso sería
  envolver `GemeloSector` con PythonFMU.

## 6.11 Ficha M6 · Finca simulada con riego automático

**No son datos de la finca.** Es un escenario calculado que responde a una pregunta: ¿qué se vería si cada
sector se regara solo al entrar en estrés? En el registro real de agosto no se puede ver: el tomate en suelo no
se riega ni una vez, el arándano pasa el 63,5 % del tiempo por debajo de su umbral de estrés y la sonda del S3
está caída. La finca simulada se reproduce por la misma cadena que el registro, siempre rotulada (§4.5 y REQ-0039),
y no cambia ninguna cifra de las fichas anteriores.

*Tabla 6.12. Ficha del modelo M6. Fuente: `python/finca_simulada.py` y `python/resultados/simulacion_riego.md`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-006 (M6) · v1: `datos/finca_simulada_riego_auto.csv` y `gemelo_simulada.json` del 4-dic-2026 (kit 7) |
| Nivel | 2, de sistema: los cinco sectores con su riego automático. De comportamiento: un simulador |
| Propósito | Enseñar el lazo completo (estrés, decisión, riego y recuperación) y probar la cadena con un riego que funciona (CAP-07) |
| Tipo | Simulación de la planta y de un controlador. Caja blanca: la ecuación del balance M2 con coeficientes deducidos de parámetros de cultivo, no ajustados a datos |
| Ecuación de la planta | `dθ/dt = a·q·(1 − θ/100) − b·ET0·max(θ − θr, 0) − k·max(θ − CC, 0) + c·P`, en pp/h, con θr = PMP del cultivo. Es la de M2 (en los modelos entrenados θr vale 0) |
| Entradas | El tiempo real de la finca del 25-jul al 1-sep-2025 (de él salen la ET0, con M1, y la lluvia), los umbrales y el caudal de cada válvula del README del dataset [8] y el coeficiente de cultivo Kc de FAO-56 [4] |
| Salidas | Un CSV con las 36 columnas del registro. La humedad y el riego de los cinco sectores son simulados; el tiempo y el invernadero, los reales |
| De dónde salen los coeficientes | S = (CC − PMP) / agua útil: puntos de sonda por cada mm de agua. En el centro de la franja de trabajo, `b·ET0·(θref − PMP) = S·Kc·ET0` (la evapotranspiración del cultivo sin estrés, ETc = Kc·ET0 [4]) y `a·q·(1 − θref/100) = S·eficiencia·q/superficie` (los mm que deja el riego) |
| Controlador | Abre la válvula cuando la sonda lleva 3 lecturas seguidas (30 min) por debajo del umbral de estrés (MADP), en la lectura siguiente: es la condición de la alerta `regar`. Cierra a tres cuartos de la franja óptima y dosifica el último paso con el modelo. Se enciende el 25-jul a las 07:00 |
| Enclavamientos | Sin lectura válida no riega; a los 30 min sin lectura cierra; como mucho 480 min de válvula abierta al día por sector (REQ-0038) |
| Lo que se supone | El agua útil de la zona de raíces y la superficie regada (tabla 6.13), la eficiencia del goteo (0,90), la lluvia efectiva (0,8, y solo en el arándano, como en los datos reales), el drenaje (k = 0,5 1/h), el ruido de la sonda (0,15 pp) y una demanda que oscila un 12 % |
| Reproducible | Semilla fija: sale el mismo fichero cada vez (PRU-31) |
| Rangos | Sin rango validado contra la finca (fila «Validación»). Se usa del 25-jul al 1-sep-2025, con el tiempo real; en esa ventana mantiene cada sector en su franja óptima entre el 96,9 y el 98,7 % del tiempo (PRU-31) |
| Validación | **Ninguna contra la finca**, y con estos datos no puede haberla: en agosto el tomate no se regó y al registro del arándano le falta el 89 % del riego (§6.8). Lo único comparable es el agua: calabacín, 60,8 L/día simulados frente a 62,8 reales; arándano, 32,1 frente a 34,9. La superficie se eligió para que se parecieran: es un ajuste, no una validación |
| Decisión que se toma con ella | Ninguna sobre la finca. Sirve para la demostración y para probar la cadena |
| Ejecución | Fuera de línea: el CSV se calcula de antemano y se reproduce por la cadena como el registro (D-19) |
| Revalidación | No está validada contra la finca real, ni lo pretende. Se recalcula si cambian sus supuestos de agua útil y superficie (tabla 6.16) o los parámetros de cultivo |

*Tabla 6.13. Parámetros de cada sector simulado. Kc: FAO-56, tabla 12 [4]. Umbrales y caudal: README del dataset [8]. Agua útil y superficie: supuestos. Las dos últimas columnas se deducen de las demás.*

| Sector | Kc | Agua útil | Superficie | Caudal | Riega por debajo de | Para en | Sube regando | Baja sin regar |
|---|---|---|---|---|---|---|---|---|
| S1 · tomate (suelo) | 1,15 | 40 mm | 9,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,6 pp/día |
| S2 · tomate (suelo) | 1,15 | 45 mm | 8,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,0 pp/día |
| S3 · tomate (maceta) | 1,15 | 12 mm | 8,0 m² | 1,1 L/min | 60 % | 75,0 % | 30,9 pp/h | 23,3 pp/día |
| S4 · calabacín | 0,95 | 40 mm | 12,0 m² | 1,1 L/min | 80 % | 87,5 % | 6,2 pp/h | 5,8 pp/día |
| S5 · arándano | 1,05 | 20 mm | 6,5 m² | 0,4 L/min | 70 % | 85,0 % | 9,1 pp/h | 14,0 pp/día |

El agua útil del suelo sale de 0,15 m³/m³ (suelo franco: de 0,13 a 0,18 en la tabla 19 de FAO-56 [4]) por 0,5 m
de raíces con goteo y por la mitad del suelo mojado: unos 40 mm. La maceta y el sustrato del arándano tienen mucho
menos volumen. En el dataset, el arándano tiene el riego en 50 %, por debajo de su umbral de estrés (70 %): con
esos umbrales pasaría el día en «Estrés» sin que nadie regara, que es lo que pasa en los datos reales. En la
simulación se riega al entrar en estrés, y la alerta `regar` de Node-RED usa ese 70 % mientras dura.

*Tabla 6.14. Registro real y finca simulada en la misma ventana (25-jul 06:00 → 1-sep-2025; 5 436 lecturas por sector en la simulada; en el registro, solo las lecturas válidas). Fuente: `python/resultados/simulacion_riego.md`.*

| Sector | En «Óptimo», real | En «Óptimo», simulada | En «Estrés» o «Peligro» tras el primer día, simulada | Hasta «Óptimo» desde el encendido | Riegos | Duración mediana | Agua simulada | Agua real (bruto, §6.8) |
|---|---|---|---|---|---|---|---|---|
| S1 | 0,0 % | 98,7 % | 1,0 % | 2,0 h | 13 | 146 min | 58,7 L/día | 0 |
| S2 | 0,0 % | 98,5 % | 1,2 % | 2,3 h | 12 | 148 min | 56,1 L/día | 0 |
| S3 | sonda caída | 97,0 % | 2,9 % | 0,3 h | 51 | 31 min | 45,6 L/día | 0 |
| S4 | 54,8 % | 97,5 % | 2,3 % | 0,7 h | 26 | 80 min | 60,8 L/día | 62,8 L/día |
| S5 | 23,5 % | 96,9 % | 1,6 % | parte en «Óptimo» | 26 | 118 min | 32,1 L/día | 34,9 L/día |

Ningún episodio de estrés dura más de 30 minutos después del primer día: es lo que tarda el controlador en
confirmar (3 lecturas) antes de abrir. El tope diario de riego no salta ninguna vez. El arándano simulado pasa un
1,2 % del tiempo en «Exceso» y un 0,4 % en «Saturación»: son los 28 mm de lluvia del 30 de agosto.

![Figura 6.2. Humedad del suelo de cada sector: registro real y finca simulada con riego automático.](../python/resultados/finca_real_y_simulada.png)

*Figura 6.2. Humedad del suelo de cada sector del 25-jul al 1-sep-2025: registro real de la finca (gris) y finca
simulada con riego automático (verde). La banda es la franja óptima de cada cultivo, del umbral de estrés a la
capacidad de campo. Una lectura cada 10 minutos; del registro real, solo las válidas. En S3 no se dibuja el
registro: su sonda estuvo caída. Cada panel tiene su escala. La finca simulada no son datos de la finca. Fuente:
`datos/finca_arnesano_10min.csv` [8] y `python/finca_simulada.py`.*

### El gemelo de la finca simulada

Cada finca tiene su gemelo: al cambiar el origen de los datos, el servicio carga `gemelo_simulada.json` y vacía
su memoria (REQ-0039). Ese gemelo usa la ecuación y los coeficientes del simulador, con la recalibración en línea
de `b`. **Acierta por construcción**, así que lo que sigue comprueba la cadena, no el modelo.

*Tabla 6.15. El gemelo en la finca simulada, reproducida por el flujo y el servicio del kit (5 435 lecturas por sector). Fuente: `python/resultados/gemelo_en_simulacion.md` (PRU-33).*

| Sector | Residuo RMS | Residuo máximo (umbral 2 pp) | Horas de estrés en 24 h: máximo tras el primer día (avisa con 6) | Habilidad a 7 días: mediana | mínima | Horas con la habilidad por debajo de 0,1 | Previsión del umbral: error absoluto mediano |
|---|---|---|---|---|---|---|---|
| S1 | 0,22 pp | 0,99 pp | 2 h | 0,86 | 0,84 | 0 | 1,5 h |
| S2 | 0,22 pp | 0,86 pp | 2 h | 0,86 | 0,78 | 0 | 2,0 h |
| S3 | 0,22 pp | 0,95 pp | 2 h | 0,46 | −0,09 | 47 | 0,7 h |
| S4 | 0,22 pp | 0,80 pp | 1 h | 0,68 | 0,53 | 0 | 1,5 h |
| S5 | 0,22 pp | 0,80 pp | 1 h | 0,67 | −0,31 | 34 | 1,3 h |

Saltan 128 avisos y todos son `regar`, uno por riego. No hay ninguna alarma de residuo, de sonda ni de red. La
habilidad baja del umbral durante 47 horas en la maceta y 34 en el arándano: son los dos sectores que más rápido
cambian (la maceta pierde 23 pp al día y se riega 1,35 veces al día), y ahí un error pequeño en `b` pesa más a
24 horas. El KPI lo marca, que es para lo que está.

### Lo que enseña y lo que no

- **Enseña** que la cadena hace lo que debe cuando hay un riego que responde: detecta el estrés, recomienda
  regar, ve subir la humedad y deja de avisar. Y deja ver los KPI y la maqueta con cultivos sanos.
- **No valida** el gemelo ni dice cuánta agua necesitaría la finca. La forma del resultado aguanta los dos
  supuestos, pero las cifras no (tabla 6.16).
- **El lazo se cierra dentro del simulador.** El CSV ya trae el riego decidido y la cadena lo reproduce: Node-RED
  no manda ninguna orden. Los fallos provocados en directo (§7.8) no cambian el riego simulado.
- **La finca real sigue sin actuarse** (§3.3.2): para cerrar el lazo de verdad haría falta, antes que nada, el
  riego completo en el registro (§6.8) y un modelo que sepa cuánto sube la humedad con un riego.

### Qué cambia si los supuestos fueran otros

El agua útil y la superficie regada son supuestos, así que se ha repetido la simulación entera multiplicando las
dos, en los cinco sectores a la vez, por otros factores (misma semilla).

*Tabla 6.16. Sensibilidad de la finca simulada a sus dos supuestos. La fila en negrita es la del kit. Fuente: `python finca_simulada.py --sensibilidad` → `python/resultados/simulacion_sensibilidad.md`.*

| Agua útil | Superficie | En «Óptimo»: el sector que menos | En «Estrés» tras el primer día: el que más | Hasta «Óptimo» desde el encendido: el que más tarda | Riegos (los cinco, 38 días) | Agua (los cinco) |
|---|---|---|---|---|---|---|
| ×0,5 | ×0,7 | 94,3 % | 5,6 % | 0,8 h | 254 | 161 L/día |
| ×0,5 | ×1 | 94,4 % | 5,5 % | 1,2 h | 249 | 241 L/día |
| ×0,5 | ×1,3 | 94,2 % | 5,6 % | 1,5 h | 244 | 315 L/día |
| ×1 | ×0,7 | 96,8 % | 3,1 % | 1,7 h | 131 | 175 L/día |
| **×1** | **×1** | **96,9 %** | **2,9 %** | **2,3 h** | **128** | **253 L/día** |
| ×1 | ×1,3 | 96,7 % | 3,2 % | 3,2 h | 125 | 332 L/día |
| ×2 | ×0,7 | 97,4 % | 1,8 % | 3,3 h | 68 | 189 L/día |
| ×2 | ×1 | 97,6 % | 1,8 % | 4,8 h | 67 | 271 L/día |
| ×2 | ×1,3 | 97,4 % | 1,6 % | 6,3 h | 67 | 357 L/día |

Lo que se mantiene: en las nueve combinaciones todos los sectores pasan más del 94 % del tiempo en «Óptimo», y
ningún episodio de estrés pasa de 40 minutos. Lo que cambia: el número de riegos va con el agua útil (con la
mitad, el doble de riegos), el agua gastada va con la superficie (de 161 a 357 L/día) y el tiempo en recuperarse
el primer día va de 0,8 a 6,3 horas. Con la mitad de agua útil, el estrés después del primer día sube al 5,6 %,
por encima del 5 % que pide el REQ-0038 para la simulación del kit: los 30 minutos de confirmación pesan más
cuando el suelo se seca el doble de rápido. Con el doble, el tope diario de riego salta dos veces. Por eso las
cifras de la tabla 6.14 son las de **esta** simulación, no una estimación para la finca.

## 6.12 Fichas M7 y M8 · Los modelos de los dos servicios que usa una persona

Los dos usan la salida de los modelos anteriores y la entregan a una persona: el asistente, a quien pregunta; los
avisos por correo, al técnico. Ninguno actúa sobre la finca.

*Tabla 6.17. Ficha del modelo M7, asistente gobernado. Fuente: `python/asistente.py`, `python/evaluar_asistente.py`
y `python/resultados/asistente.md`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-007 (M7) · reglas v1.0, congeladas antes de escribir el conjunto ciego. Desde el kit 7.2, espera al modelo de lenguaje 8 s como mucho |
| Nivel | Fuera de los tres niveles de la guía: no representa la finca, traduce preguntas para el gemelo. Reglas, o un modelo de lenguaje si se activa |
| Propósito | Responder en castellano preguntas sobre la finca, sin actuar (CAP-08). Usuarios: U1 y U4 |
| Tipo | Patrón de la S12: un traductor convierte la pregunta en un filtro con esquema cerrado (reglas o, si se activa, un modelo de lenguaje compatible con la API de OpenAI) y el gemelo calcula la respuesta con un motor determinista |
| Entradas | La pregunta (texto). Para calcular: el historial, las previsiones, los KPI y los escenarios del gemelo |
| Salidas | Respuesta con su evidencia, su origen (`reglas` o modelo de lenguaje), su confianza y una fila del registro |
| Interfaz (servicio con API) | Web: `GET /asistente/pregunta?q=…` en Node-RED (puerto 1880) devuelve la respuesta en JSON; si el gemelo no contesta en 10 s, un error 504 que lo dice. Por dentro, MQTT: `finca/cmd/asistente` → `finca/asistente/respuesta` |
| Parámetros | Esquema: `accion` ∈ {consultar, simular, explicar, nula}; 11 métricas; sector S1 a S5 o todos; periodo (ahora, hoy, ayer, 24 h, 7 días, todo); horas de 1 a 168; litros de 1 a 200; factor de ET0 de 1 a 2. Espera al modelo de lenguaje: 8 s (`ASISTENTE_LLM_ESPERA`), menos que los 10 s que espera la página |
| Rango validado | 65 preguntas en castellano sobre los datos del kit: 43 de desarrollo y 22 ciegas, con las reglas v1.0 |
| Rango nominal | Cualquier pregunta. Lo que no cabe en el esquema recibe «no lo sé» o la acción nula |
| Calibración | Reglas escritas con el conjunto de desarrollo y congeladas (v1.0) antes de escribir el conjunto ciego |
| Validación | Métrica F0,5, porque una cifra falsa es peor que un «no lo he entendido». Conjunto ciego: precisión 86 %, recobrado 75 %, **F0,5 = 0,83**. El de desarrollo da 1,00, pero es optimista. Nueve salidas defectuosas de un modelo de lenguaje quedan controladas |
| Gobernanza | Solo lee: no tiene ninguna función de escritura. Al modelo de lenguaje no le llega ningún dato de la finca (REQ-0036, PRU-24). Cada interacción queda en `registro/asistente.jsonl`, encadenada con SHA-256 |
| Límites | Seis fallos en el conjunto ciego; por ejemplo, «¿es fiable la previsión del arándano?» se traduce a la previsión y no a la habilidad. Con un modelo de lenguaje real solo se ha probado a mano (8-dic, Ollama con qwen2.5:3b, §8.4.7): de 5 preguntas tradujo 3, una mal, y su negativa a regar es genérica. Sin evaluar con el conjunto ciego |
| Ejecución | En línea, a petición (una pregunta), en el servicio del gemelo. Con reglas, la respuesta llega en 0,02 a 0,07 s; con un modelo de lenguaje, en 8 s como mucho |
| Revalidación | Al cambiar las reglas o al activar otro modelo de lenguaje: repetir el conjunto ciego (PRU-12) |

*Tabla 6.18. Ficha del modelo M8, decisor de avisos por correo. Fuente: `python/avisos_correo.py`,
`pruebas/test_avisos_correo.py` y `docs/evidencias/ensayo_correo_7_2_2026-12-07.txt`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-008 (M8) · v1: `python/avisos_correo.py` del kit 7.2 (7-dic-2026) |
| Nivel | 2, de sistema: decide sobre los avisos de toda la finca y el estado del gemelo. De diagnóstico: reglas |
| Propósito | Que el técnico (U2) se entere de las averías que alguien tiene que ir a arreglar sin mirar una pantalla (CAP-04) |
| Tipo | Reglas con un presupuesto de alarmas [9], en un servicio aparte del gemelo |
| Entradas | Los avisos (`finca/alerta/#`), el estado del gemelo con su testamento (`finca/gemelo/estado`) y el origen de los datos (`finca/origen`) |
| Salidas | Un correo por SMTP; cada correo, publicado en `finca/aviso/correo`; el estado del servicio, retenido, en `finca/aviso/estado` |
| Interfaz (servicio con API) | MQTT y una API web en `127.0.0.1:8090`: `GET /correos` (lista en JSON), `POST /prueba` y `POST /vaciar`. Hacia fuera, SMTP con TLS (ficha INT-05, §4.9) |
| Parámetros | Mandan correo: `sonda_caida`, `sonda_congelada`, `sin_datos`, `riego_sin_efecto` y el gemelo caído. Lo cierran: `sonda_recuperada`, `datos_recuperados` y el gemelo que vuelve. Reaviso de la misma avería: 12 h. Tope: 2 por hora (`CORREO_MAX_HORA`). Correo de prueba: uno por minuto |
| Rango validado | La demo de la exposición (agosto, finca simulada y gemelo parado), con un servidor de correo de prueba; y la demo de agosto con Gmail de verdad |
| Calibración | No se ajusta a datos: el tope y el reaviso son decisiones de diseño para que lleguen pocos correos (D-24) |
| Validación | 15 pruebas automáticas. Ensayo del 7-dic: 2 correos en 92 s, «Sonda caída» a los 8 s y «Gemelo caído» 0,1 s después de pararlo; ninguno durante la finca simulada, y la red caída no se manda. Con Gmail de verdad, el 8-dic en el portátil del autor y con Docker, llegó «Sonda caída en el sector 3» (PRU-38, figura 8.3) |
| Límites | Comprobado con `verificar.py` en Docker el 8-dic, en el portátil del autor (64 de 64, con el bloque del correo). Si la red bloquea el correo saliente, no sale, y la página lo dice |
| Ejecución | En línea, por eventos: con cada aviso y cada cambio del estado del gemelo, en su propio contenedor (`avisos`) |
| Revalidación | Si cambian los tipos de aviso o el tope de 2 correos por hora: repetir PRU-36 y PRU-37 |

## 6.13 Ficha M5 · PINN

*Tabla 6.19. Ficha del modelo M5, la PINN que rellena huecos. Fuente: `python/modelos.py` (`entrenar_pinn`),
`python/probar_pinn.py` y `python/resultados/resumen.md`.*

| Campo | Contenido |
|---|---|
| Identificador y versión | MOD-005 (M5) · v1: la red del ensayo PRU-08 (22-nov-2026) |
| Nivel | 3, de equipo: el suelo del arándano (S5). De comportamiento |
| Propósito y servicio | Rellenar huecos de la serie de humedad mejor que una recta (CAP-03, relleno de datos). No está en ningún servicio en línea |
| Tipo | Red neuronal informada por la física (PINN) [6]: aprende de los datos y cumple a la vez una ecuación |
| Entradas | La serie de humedad con huecos (%) y la ET0 (mm/h) |
| Salidas | La humedad en los huecos (%) |
| Lógica de operación | Una red θ(t) que pasa por las medidas y, donde no hay datos, cumple la ecuación de secado de M3 |
| Rangos | Validado: un hueco de 72 h en el secado de S5, en septiembre de 2025, sin riego. Nominal: huecos de secado del arándano. Fuera de eso no se ha probado |
| Calibración | 3 capas de 64 neuronas con rasgos de Fourier, 3000 iteraciones y peso de la física λ = 0,1; aprende además los coeficientes c1 y c2 |
| Validación | Se esconden 72 h del secado de S5 y cada método las reconstruye: PINN 1,21 pp, balance 2,00, SINDy 2,57 e interpolación lineal 2,62 (PRU-08). Con λ = 1 el error sube a 1,70 |
| Ejecución | Fuera de línea: entrenarla tarda minutos y necesita PyTorch (D-08) |
| Revalidación | Con otro hueco o con otra serie: hoy solo se ha probado con una serie y un hueco |
