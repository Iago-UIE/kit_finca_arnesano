# Gemelo digital del riego · resultados de los modelos

## Ecuaciones ajustadas con el entrenamiento

Balance FAO-56: `dθ/dt = a·q·(1-θ/100) - b·ET0·max(θ-θr,0) - k·max(θ-CC,0) + c·P` (pp/h).

| Sector | a (pp/L) | b (1/mm) | θr (%) | k (1/h) | c (pp/mm) | SINDy (θ en escala 0-1) |
|---|---|---|---|---|---|---|
| S1 tomate (suelo) | 0.000 | 0.0000 | 0.0 | 0.309 | 0.052 | `dθ/dt = 0` |
| S2 tomate (suelo) | 0.000 | 0.0000 | 0.0 | 0.050 | 0.000 | `dθ/dt = 0` |
| S4 calabacín | 0.646 | 0.0118 | 0.0 | 0.050 | 0.000 | `dθ/dt = 0.06537·q` |
| S5 arándano | 0.000 | 0.0785 | 0.0 | 0.050 | 0.000 | `dθ/dt = -4.116·θ·ET0 -8.511·θ²·ET0` |

## Error de previsión en el periodo de prueba (RMSE, puntos de humedad)

| Sector | Horizonte | Persistencia | FAO-56 | FAO-56 + RLS | SINDy | ML | Ventanas |
|---|---|---|---|---|---|---|---|
| S1 | 24 h | 0.43 | 0.67 | 0.67 | 0.43 | 0.44 | 41 |
| S1 | 72 h | 0.45 | 1.03 | 1.03 | 0.45 | 0.75 | 33 |
| S2 | 24 h | 0.31 | 0.31 | 0.31 | 0.31 | 0.29 | 83 |
| S2 | 72 h | 0.37 | 0.37 | 0.37 | 0.37 | 0.91 | 59 |
| S4 | 24 h | 1.28 | 2.20 | 1.21 | 1.28 | 1.79 | 83 |
| S4 | 72 h | 2.88 | 6.18 | 3.52 | 2.88 | 2.99 | 59 |
| S5 | 24 h | 1.62 | 1.13 | 1.06 | 0.68 | 2.63 | 53 |
| S5 | 72 h | 4.76 | 1.88 | 1.76 | 0.74 | 22.63 | 29 |

## PINN: relleno de huecos e identificación de parámetros (S5, 1-12 de septiembre)

Se esconden 3 días (72 horas con dato) y cada método los reconstruye.

| Método | RMSE en los huecos |
|---|---|
| lineal | 2.62 |
| FAO-56 | 2.00 |
| SINDy | 2.57 |
| PINN | 1.21 |

Física de la PINN: la forma que descubre SINDy, dθ/dt = c1·θ·ET0 + c2·θ²·ET0 (θ en escala 0-1),
con peso λ = 0,1 frente a los datos (con λ = 1 el error en los huecos sube a 1,70).
Coeficientes que identifica la PINN (media de 2 semillas): c1 = -3.898 ± 0.040, c2 = -4.087 ± 0.022.
SINDy con los mismos datos: `dθ/dt = -15.14·θ²·ET0`. Balance FAO-56 lineal: b = 0.0602 1/mm.

## Modelo desplegado (modelos/gemelo.json)

| Sector | b | θr | Ecuación SINDy | Previsión con | Habilidad en prueba (24 h) | Umbral de residuo (10 min / 1 h) | Alarmas 10 min / avisos 1 h en la demo |
|---|---|---|---|---|---|---|---|
| S1 | 0.0000 | 0.0 | `dθ/dt = 0` | sindy | 0.0 | 2.0 / 2.0 pp | 0 / 0 |
| S2 | 0.0000 | 0.0 | `dθ/dt = 0` | sindy | 0.0 | 2.0 / 2.0 pp | 0 / 0 |
| S4 | 0.0066 | 0.0 | `dθ/dt = 0.06537·q` | fao_rls | 0.056 | 2.0 / 4.5 pp | 5 / 58 |
| S5 | 0.0708 | 0.0 | `dθ/dt = -2.077·θ·ET0 -13.37·θ²·ET0` | sindy | 0.583 | 2.0 / 2.0 pp | 3 / 124 |

Avisos de 1 h recontados el 3-dic-2026 (`python entrenar_gemelo.py --solo-umbrales`, sin reentrenar): la regla
de residuo se rearma ahora también cuando el residuo cambia de signo, y en S5 pasan de 104 a 124. Los modelos
y las bandas no cambian.

Habilidad = 1 − RMSE(modelo elegido)/RMSE(persistencia) a 24 h en el periodo de prueba: es el KPI 3
(habilidad_7d) calculado fuera de línea. Por debajo de 0,1 el gemelo no aporta sobre «mañana igual que hoy».
