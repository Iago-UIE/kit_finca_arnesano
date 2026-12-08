# Finca simulada con riego automático: resumen

> **No son datos de la finca.** Es un escenario ficticio calculado por `python/finca_simulada.py`: el mismo
> tiempo de agosto de 2025, un suelo simulado y un controlador que riega al entrar en estrés.

Ventana: 2025-07-25 06:00 → 2025-09-01 (37,8 días, 5436 lecturas por sector). El riego automático se enciende el 2025-07-25 07:00. ET0 media: 4,86 mm/día.

## Tiempo en cada estado: registro real y finca simulada

| Sector | Cultivo | | Peligro | Estrés | Óptimo | Exceso | Saturación |
|---|---|---|---|---|---|---|---|
| S1 | tomate (suelo) | real | 12,2 % | 87,8 % | 0,0 % | 0,0 % | 0,0 % |
| | | simulada | 0,0 % | 1,3 % | 98,7 % | 0,0 % | 0,0 % |
| S2 | tomate (suelo) | real | 67,5 % | 32,5 % | 0,0 % | 0,0 % | 0,0 % |
| | | simulada | 0,1 % | 1,5 % | 98,5 % | 0,0 % | 0,0 % |
| S3 | tomate (maceta) | real | 100,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| | | simulada | 0,0 % | 3,0 % | 97,0 % | 0,0 % | 0,0 % |
| S4 | calabacín | real | 0,0 % | 43,5 % | 54,8 % | 1,6 % | 0,1 % |
| | | simulada | 0,0 % | 2,5 % | 97,5 % | 0,0 % | 0,0 % |
| S5 | arándano | real | 0,0 % | 63,5 % | 23,5 % | 0,3 % | 12,7 % |
| | | simulada | 0,0 % | 1,6 % | 96,9 % | 1,2 % | 0,4 % |

En el registro real, el S3 es la sonda rota (marca 0 %): su «Peligro» es del aparato, no del cultivo.

## El riego automático

| Sector | Parte de | Horas hasta «Óptimo» desde el encendido | Estrés después del primer día | Episodio más largo | Riegos | Duración mediana | Agua simulada | Agua real (bruto) |
|---|---|---|---|---|---|---|---|---|
| S1 | 24 % | 2,0 h | 1,02 % | 30 min | 13 (0,34 al día) | 146 min | 58,7 L/día | 0,0 L/día |
| S2 | 20 % | 2,3 h | 1,17 % | 30 min | 12 (0,32 al día) | 148 min | 56,1 L/día | 0,0 L/día |
| S3 | 52 % | 0,3 h | 2,89 % | 30 min | 51 (1,35 al día) | 31 min | 45,6 L/día | 0,0 L/día |
| S4 | 74 % | 0,7 h | 2,34 % | 30 min | 26 (0,69 al día) | 80 min | 60,8 L/día | 62,8 L/día |
| S5 | 87 % | 0,0 h | 1,61 % | 30 min | 26 (0,69 al día) | 118 min | 32,1 L/día | 34,9 L/día |

## Parámetros de cada sector simulado

| Sector | Kc (FAO-56) | Agua útil (supuesto) | Superficie (supuesto) | Caudal (dataset) | Riega por debajo de | Para en | Sube regando | Baja sin regar |
|---|---|---|---|---|---|---|---|---|
| S1 | 1,15 | 40 mm | 9,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,6 pp/día |
| S2 | 1,15 | 45 mm | 8,0 m² | 1,1 L/min | 40 % | 55,0 % | 6,6 pp/h | 5,0 pp/día |
| S3 | 1,15 | 12 mm | 8,0 m² | 1,1 L/min | 60 % | 75,0 % | 30,9 pp/h | 23,3 pp/día |
| S4 | 0,95 | 40 mm | 12,0 m² | 1,1 L/min | 80 % | 87,5 % | 6,2 pp/h | 5,8 pp/día |
| S5 | 1,05 | 20 mm | 6,5 m² | 0,4 L/min | 70 % | 85,0 % | 9,1 pp/h | 14,0 pp/día |

Ecuación: `dθ/dt = a·q·(1-θ/100) - b·ET0·max(θ-θr,0) - k·max(θ-CC,0) + c·P   [pp/h; q en L/h, ET0 y P en mm/h]`

Límites: no está validada contra la finca (no hay con qué: en agosto no se regó el tomate y al registro del
arándano le falta el 89 % del riego). El lazo se cierra dentro del simulador; la cadena en vivo lo reproduce.
