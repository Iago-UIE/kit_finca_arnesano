# Explotación del gemelo: detectores, causas de las alarmas y KPI

## Detectores de residuo (S09-S10), mismo protocolo y datos no vistos

S4: modelo y σ con 20-jul → 10-ago, prueba 11-ago → 27-sep. S5: modelo y σ con septiembre (el desplegado),
prueba 25-jul → 31-ago. Evento = la humedad horaria sube > 1,5 pp sin riego registrado ni lluvia
(etiqueta por regla física: hipótesis declarada). Acierto = alarma de subida entre 1 h antes y 3 h después.

| Sector | Detector | Umbral | Eventos | Detectados | Recobrado | Alarmas | Con evento | Sin evento | Alarmas/semana | Retardo mediano | Causas probables de las alarmas |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S4 | umbral + confirmación (10 min) | ±2.00 pp, 3 lecturas | 27 | 0 | 0 % | 2 | 0 | 2 | 0.3 | — | riego_reciente 2 |
| S4 | umbral + confirmación (1 h) | ±5.0 pp, 3 lecturas (≤ 1/día en entreno) | 27 | 15 | 56 % | 25 | 15 | 10 | 3.7 | 30 min | agua_sin_registrar 14; riego_reciente 10; lluvia 1 |
| S4 | EWMA | |z| > 1.85 pp (p99) | 27 | 10 | 37 % | 39 | 15 | 24 | 5.8 | 15 min | secado_rapido 20; agua_sin_registrar 15; riego_reciente 3; lluvia 1 |
| S4 | CUSUM | k = 0.04, h = 40.80 pp (p99) | 27 | 0 | 0 % | 0 | 0 | 0 | 0.0 | — |  |
| S4 | Isolation Forest | score > 0.709 (p99) | 27 | 17 | 63 % | 91 | 30 | 61 | 13.6 | 10 min | agua_sin_registrar 59; riego_reciente 18; lluvia 10; secado_rapido 4 |
| S5 | umbral + confirmación (10 min) | ±2.00 pp, 3 lecturas | 65 | 0 | 0 % | 3 | 0 | 3 | 0.6 | — | secado_rapido 2; lluvia 1 |
| S5 | umbral + confirmación (1 h) | ±2.0 pp, 3 lecturas (≤ 1/día en entreno) | 65 | 49 | 75 % | 104 | 51 | 53 | 19.7 | 40 min | agua_sin_registrar 51; secado_rapido 36; riego_reciente 12; lluvia 5 |
| S5 | EWMA | |z| > 0.61 pp (p99) | 65 | 65 | 100 % | 603 | 265 | 338 | 114.1 | 10 min | agua_sin_registrar 418; secado_rapido 91; lluvia 48; riego_reciente 46 |
| S5 | CUSUM | k = 0.00, h = 29.80 pp (p99) | 65 | 21 | 32 % | 54 | 21 | 33 | 10.2 | 50 min | agua_sin_registrar 21; secado_rapido 16; riego_reciente 13; lluvia 4 |
| S5 | Isolation Forest | score > 0.703 (p99) | 65 | 48 | 74 % | 163 | 112 | 51 | 30.8 | 10 min | agua_sin_registrar 131; secado_rapido 15; lluvia 15; riego_reciente 2 |

## Alarmas de S4 en la demo y el riego que las precede

| Alarma | Signo | Fin del último riego | Minutos desde el fin | Duración del riego | Litros |
|---|---|---|---|---|---|
| 2025-07-26 07:10:00 | sube | 2025-07-26 07:20:00 | -10 | 17 min | 18.7 |
| 2025-07-27 07:10:00 | sube | 2025-07-27 06:30:00 | 40 | 29 min | 31.9 |
| 2025-07-29 06:30:00 | sube | nan | — | 0 min | 0.0 |
| 2025-08-13 07:10:00 | sube | 2025-08-13 07:10:00 | 0 | 55 min | 60.5 |
| 2025-08-22 07:30:00 | sube | 2025-08-22 07:30:00 | 0 | 16 min | 17.6 |

Riegos de S4 en la demo: 55, duración mediana 16 min.

## KPI en la demo de agosto (servicio fuera de línea)

| Sector | Horas | % horas en aviso: estrés | % aviso: disponibilidad | % aviso: habilidad | Habilidad media | Alertas del gemelo |
|---|---|---|---|---|---|---|
| sector1 | 911 | 98 % | 22 % | 79 % | 0.0 | 0 |
| sector2 | 911 | 99 % | 21 % | 72 % | 0.0 | 0 |
| sector3 | 911 | 2 % | 99 % | 0 % | nan | 0 |
| sector4 | 911 | 86 % | 16 % | 77 % | -0.17 | 5 |
| sector5 | 911 | 99 % | 21 % | 90 % | -6.4 | 3 |

Último valor de cada sector:

```
                          ts  horas_estres_24h  disponibilidad_24h  habilidad_7d                                                                habilidad_motivo  edad_dato_min  caducado
sector                                                                                                                                                                                   
sector1  2025-08-31 23:00:00              24.0                96.5         0.000                                                                             NaN             10     False
sector2  2025-08-31 23:00:00              13.0                52.8           NaN  el sector apenas cambia en 24 h (persistencia 0.45 pp): no hay nada que prever            660      True
sector3  2025-08-31 23:00:00               NaN                 0.0           NaN                                                               sector sin gemelo          54310      True
sector4  2025-08-31 23:00:00              11.0                97.2        -0.803                                                                             NaN             10     False
sector5  2025-08-31 23:00:00               7.0                53.5       -10.386                                                                             NaN            660      True
```
