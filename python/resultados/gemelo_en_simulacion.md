# El gemelo en la finca simulada con riego automático

> **No son datos de la finca.** Es la grabación de la finca simulada (`python/finca_simulada.py`) pasada por el
> flujo de Node-RED y el servicio del gemelo del kit, sin MQTT (`node visor/herramientas/grabar.js --simulacion`).
> El gemelo acierta porque la planta simulada usa su misma ecuación: esto comprueba que la cadena hace lo que
> debe, **no valida el gemelo contra la finca real**.

Filas reproducidas: 5436. Avisos: 128 en total; «regar»: 128; ningún otro.

## Residuo (medida − gemelo) y recalibración

| Sector | Lecturas | Residuo RMS | Residuo máximo | Umbral | Residuo a 1 h máximo | Umbral a 1 h | Picos | b al empezar | b mínimo y máximo |
|---|---|---|---|---|---|---|---|---|---|
| S1 · tomate (suelo) | 5435 | 0,22 pp | 0,99 pp | 2 pp | 0,93 pp | 3 pp | 0 | 0,0418 | 0,0377 – 0,0451 |
| S2 · tomate (suelo) | 5435 | 0,22 pp | 0,86 pp | 2 pp | 0,89 pp | 3 pp | 0 | 0,0372 | 0,0337 – 0,0415 |
| S3 · tomate (maceta) | 5435 | 0,22 pp | 0,95 pp | 2 pp | 0,93 pp | 3 pp | 0 | 0,1278 | 0,1174 – 0,1360 |
| S4 · calabacín | 5435 | 0,22 pp | 0,80 pp | 2 pp | 0,92 pp | 3 pp | 0 | 0,0271 | 0,0237 – 0,0310 |
| S5 · arándano | 5435 | 0,22 pp | 0,80 pp | 2 pp | 1,13 pp | 3 pp | 0 | 0,0679 | 0,0637 – 0,0733 |

## Los tres KPI

| Sector | Horas de estrés en 24 h: máximo tras el primer día | Horas con ese KPI en aviso | Disponibilidad mínima | Habilidad a 7 días: mediana | mínima | al final | Horas con la habilidad en aviso | RMSE del gemelo y de la persistencia al final |
|---|---|---|---|---|---|---|---|---|
| S1 | 2 h | 0 | 100 % | 0,86 | 0,84 | 0,85 | 0 | 1,02 y 6,68 pp |
| S2 | 2 h | 0 | 100 % | 0,86 | 0,78 | 0,87 | 0 | 0,87 y 6,73 pp |
| S3 | 2 h | 0 | 100 % | 0,46 | -0,09 | 0,56 | 47 | 3,07 y 7,07 pp |
| S4 | 1 h | 0 | 100 % | 0,68 | 0,53 | 0,80 | 0 | 0,91 y 4,44 pp |
| S5 | 1 h | 0 | 100 % | 0,67 | -0,31 | 0,82 | 34 | 1,66 y 9,33 pp |

## «Horas hasta el umbral de riego»: lo previsto menos lo que pasó

Cada lectura con la humedad en el umbral o por encima se compara con el momento en que la humedad simulada bajó de él.

| Sector | Previsiones comparadas | Error mediano | Error absoluto mediano | Error absoluto, percentil 90 |
|---|---|---|---|---|
| S1 | 4196 | 0,5 h | 1,5 h | 19,2 h |
| S2 | 4537 | -0,2 h | 2,0 h | 11,5 h |
| S3 | 5185 | 0,2 h | 0,7 h | 4,3 h |
| S4 | 5076 | 0,5 h | 1,5 h | 10,8 h |
| S5 | 4984 | -0,2 h | 1,3 h | 18,7 h |

Un error negativo quiere decir que el gemelo avisa antes de tiempo (lado seguro para el cultivo).
