# El riego que el registro procesado no trae (comprobación con la telemetría en bruto)

Demo de agosto (25-jul → 31-ago-2025). «Registro» es la capa procesada del dataset, la que usa el CSV del kit:
al reconstruir los riegos descarta los de menos de 15 minutos (README del dataset, §5.1). «Bruto» es la telemetría
de cada válvula minuto a minuto (`raw_actuators.csv`), contando solo los registros observados físicamente
(`is_raw = True`). Los litros son minutos × caudal nominal: no hay caudalímetro.

## Minutos de válvula abierta: bruto frente a registro

| Sector | Riegos en bruto | Duración mediana | De menos de 15 min | Por día | Minutos en bruto | Minutos en el registro | Falta en el registro | Litros en bruto (nominal) | Litros en el registro |
|---|---|---|---|---|---|---|---|---|---|
| S1 tomate | 0 | — | 0 | 0.0 | 0 | 0 | — | 0 | 0 |
| S2 tomate | 0 | — | 0 | 0.0 | 0 | 0 | — | 0 | 0 |
| S3 tomate (maceta) | 0 | — | 0 | 0.0 | 0 | 0 | — | 0 | 0 |
| S4 calabacín | 284 | 7 min | 238 | 7.5 | 2156 | 1112 | 48 % | 2372 | 1223 |
| S5 arándano | 582 | 5 min | 569 | 15.3 | 3294 | 362 | 89 % | 1318 | 145 |

S1, S2 y S3 no tienen ninguna apertura en la demo: su último riego en bruto es de mediados de julio.

## ¿Explican esos riegos los saltos de humedad?

Salto = la humedad sube 6 puntos o más de una lectura de 10 min a la siguiente. Cada salto se asigna a la primera
causa que se cumple, por este orden. «Al azar» es la fracción de los tramos del día (06-18 h, cuando se riega) en
los que la válvula del sector está abierta en ese tramo o en el anterior: lo que coincidiría por casualidad.

| Sector | Saltos | Entre las 06 y las 18 h | Válvula del sector abierta en ese tramo | …o en el tramo anterior | Suma | Al azar (de día) | Solo la válvula del otro sector | Ninguna apertura en bruto | Con riego en el registro | Correlación riego-subida: bruto / registro |
|---|---|---|---|---|---|---|---|---|---|---|
| S4 calabacín | 171 | 150 (88 %) | 82 (48 %) | 32 | 114 (67 %) | 23 % | 25 | 32 (19 %) | 22 (13 %) | 0.13 / 0.08 |
| S5 arándano | 656 | 635 (97 %) | 360 (55 %) | 125 | 485 (74 %) | 47 % | 46 | 125 (19 %) | 20 (3 %) | 0.28 / 0.05 |

## Avisos del gemelo «sube más de lo previsto en 1 h» frente al bruto

Para cada aviso se mira la hora anterior (la ventana del residuo a 1 h): ¿hubo al menos 2 minutos de válvula
abierta en bruto que el registro no trae? La columna «al azar» es la misma cuenta en un tramo cualquiera del día:
con unos 15 pulsos diarios casi cualquier hora del día tiene alguno, así que esta tabla confirma la causa de los
avisos, pero no mide su precisión.

| Sector | Avisos de subida a 1 h | Con riego en bruto que el registro no trae | Al azar (de día) | Con riego en el registro | Sin ninguna apertura en bruto en la hora anterior | Días con aviso / días con riego sin registrar |
|---|---|---|---|---|---|---|
| S4 calabacín | 48 | 30 (62 %) | 32 % | 16 | 5 | 33 / 35 |
| S5 arándano | 83 | 70 (84 %) | 73 % | 11 | 7 | 37 / 38 |

## Qué se concluye

1. **El agua «que nadie ha apuntado» sí está apuntada, pero en la capa en bruto.** En el arándano (S5) la válvula se abre 582 veces en la demo (unas 15 al día, 5 min de mediana); 569 duran menos de 15 min, y el procesado del dataset descarta como ruido los riegos de menos de 15 min. Al registro le falta el 89 % de los minutos de riego de S5 y el 48 % de los de S4.
2. **La mayoría de los saltos de humedad son esos riegos.** En S5, 635 de 656 saltos caen entre las 06 y las 18 h, el horario en el que la válvula se abre; 485 (74 %) llegan con la válvula abierta en ese tramo de 10 min o en el anterior (al azar coincidiría el 47 %) y el registro solo explica 20. Quedan 125 sin ninguna apertura tampoco en bruto: unos son el rebote de una lectura suelta baja y otros tienen la forma de un pulso que no consta en ningún registro.
3. **El residuo del gemelo señaló un fallo real del dato**, no una fuga ni una sonda rota: el modelo esperaba que la humedad bajase porque no le constaba riego, y subía.
4. **El siguiente paso no es un caudalímetro, es usar la telemetría en bruto.** Reconstruir el riego de S4 y S5 sin el filtro de 15 minutos y volver a calibrar: entonces el gemelo podría aprender cuánto sube la humedad con cada riego. El caudalímetro sigue haciendo falta para saber los litros reales (aquí son minutos × caudal nominal).
