# 6. Modelos: fichas, calibración y validación

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A6 · Fichas de modelo y resultados de calibración y validación | 1.1 | 4-dic-2026 | Iago Casalderrey Casalderrey |

Código en `python/`. Resultados en `python/resultados/` (tablas, figuras y series). Modelos desplegados en
`python/modelos/gemelo.json`.

## 6.1 Qué modelos hay y a qué servicio sirven

Los modelos forman una cadena: cada uno alimenta al siguiente.

*Tabla 6.1. Jerarquía de modelos y servicio del CONOPS al que sirve cada uno. Fuente: elaboración propia.*

| Nivel | Modelo | Entra | Sale | Sirve a | Se ejecuta |
|---|---|---|---|---|---|
| 1 | **M1** · ET0 FAO-56 Penman-Monteith | Meteorología | ET0, mm/h | Todos los demás | En línea, con cada dato del tiempo |
| 2 | **M2** · Balance hídrico con recalibración (FAO-56 + RLS) | Humedad anterior, ET0, riego, lluvia | Humedad esperada, previsión a 24 y 72 h | CAP-03 prever; CAP-07 escenarios | En línea, con cada lectura |
| 2 | **M3** · Ecuación de secado descubierta con SINDy | Lo mismo | Lo mismo | CAP-03 (es el modelo que prevé en S5) | En línea |
| 3 | **M4** · Diagnóstico por residuo en dos escalas | Humedad medida menos esperada | Aviso con su causa probable | CAP-05 detectar lo que el modelo no explica | En línea |
| 4 | Indicadores de confianza (§6.7) | Histórico de una semana | Habilidad, disponibilidad, estrés | CAP-06 saber cuándo no decidir | En línea, cada hora |
| — | **M5** · PINN | Serie con huecos y ET0 | Humedad en los huecos | CAP-03, relleno de datos | Fuera de línea |
| — | Referencias: persistencia y *gradient boosting* | — | — | Contra qué se compara | Fuera de línea |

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
habilidad de 0,1 se fijó el mismo día en que salieron los resultados, y los criterios de aceptación de REQ-17 y
REQ-18 se escribieron el 27-nov con los resultados a la vista. No son pruebas ciegas. Sí lo son dos: el conjunto
de preguntas del asistente, escrito después de congelar sus reglas, y la comprobación con la telemetría en bruto
(§6.8), hecha el 3-dic con una fuente de datos que ningún modelo había visto.

## 6.3 Ficha M1 · ET0 FAO-56 Penman-Monteith

*Tabla 6.3. Ficha del modelo M1. Fuente: `python/fao56.py` y FAO-56 [4].*

| Campo | Valor |
|---|---|
| Propósito | Cuánta agua demanda la atmósfera cada hora. Es la entrada de todos los modelos de suelo |
| Tipo | Norma (caja blanca). No tiene parámetros ajustados |
| Entradas | Temperatura (°C), humedad relativa (%), viento a 10 m (km/h), radiación (W/m²), presión (hPa), fecha y hora; latitud 40,35° N |
| Salida | ET0 en mm/h, nunca negativa |
| Ecuación | Penman-Monteith horaria de FAO-56 (ecuación 53), con el viento pasado de 10 m a 2 m (ecuación 47) |
| Verificación | Reproduce el ejemplo 19 de FAO-56: 0,63 mm/h de día y ≈ 0 de noche, con error ≤ 0,02 mm/h (PRU-06, automática) |
| Rango nominal | El de la norma: cualquier clima con los cinco datos |
| Rango usado aquí | ET0 horaria de 0 a 0,80 mm/h; de 3,8 a 5,0 mm al día (julio a septiembre) |
| Límites | La meteorología es de reanálisis (celda de ERA5), no de una estación en la finca. Dentro del invernadero la ET0 real es otra: se usa la exterior para todos los sectores |

## 6.4 Ficha M2 · Balance hídrico con recalibración en línea

*Tabla 6.4. Ficha del modelo M2. Fuente: `python/modelos.py`, `gemelo.py` y `resultados/resumen.md`.*

| Campo | Valor |
|---|---|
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

## 6.5 Ficha M3 · Ecuación de secado descubierta con SINDy

*Tabla 6.5. Ficha del modelo M3. Fuente: `python/modelos.py` (clase `SINDySuelo`), `ver_sindy.py` y
`resultados/secado_arandano.png`.*

| Campo | Valor |
|---|---|
| Propósito | Que los datos digan qué forma tiene la ecuación. Es el modelo que prevé en S5 |
| Tipo | Descubrimiento de ecuaciones por regresión dispersa (SINDy [5], con PySINDy [7]) |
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

## 6.6 Ficha M4 · Diagnóstico por residuo en dos escalas

*Tabla 6.6. Ficha del modelo M4. Fuente: `python/detectores.py`, función «Alarma de residuo» del flujo y
`resultados/detectores.csv`.*

| Campo | Valor |
|---|---|
| Propósito | Avisar cuando la finca hace algo que el modelo no explica, y decir la causa probable |
| Entrada | Residuo = humedad medida − esperada. A 10 min (un paso) y a 1 h (seis pasos sin corregir entre medias) |
| Regla | El residuo sale de su banda en 3 lecturas seguidas con el mismo signo. Un aviso por episodio; se rearma al volver a la banda o al cambiar de signo |
| Bandas | 10 min: ±4 desviaciones robustas, con un mínimo de 2 pp (2,0 en todos). 1 h: la menor banda que da como mucho 1 aviso al día con los datos con los que se ajusta el modelo desplegado (S4: 20-jul a 27-sep, ±4,5 pp; S5: 1 a 27-sep, ±2,0 pp) |
| Por qué dos escalas | Un riego que falta en el registro es un escalón: a 10 min deja una sola lectura rara y el gemelo la asimila; a 1 h el escalón dura una hora y la regla lo ve |
| Validación | En datos que el modelo no vio. Evento = la humedad horaria sube más de 1,5 pp sin riego en el registro ni lluvia (tabla 6.7) |
| Límites | En S5 da 23,5 avisos por semana, muy por encima del presupuesto. La causa es real y diaria (§6.8): no se arregla subiendo el umbral, se arregla dándole al modelo el riego que le falta |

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
hueco; entrenarla tarda minutos, y por eso no está en el servicio (decisión D-08).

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
- **No se ha exportado a FMU.** El modelo es una ecuación de un estado con cuatro parámetros: el JSON es más
  fácil de reutilizar que un FMU. Si hubiera que integrarlo en una herramienta de simulación, el paso sería
  envolver `GemeloSector` con PythonFMU.
