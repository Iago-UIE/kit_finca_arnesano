# 5. Maqueta digital

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A5 · Maqueta en formato estándar, estructura y configuración | 1.1 | 4-dic-2026 | Iago Casalderrey Casalderrey |

Ficheros: `visor/maqueta/finca_arnesano.glb` (la maqueta en glTF 2.0), `visor/gemelo_3d.html` (el visor que la
dibuja y la exporta) y `visor/herramientas/estructura_maqueta.py` (lee el `.glb` y escribe la tabla 5.1).

## 5.1 Para qué sirve

La maqueta no es un adorno: es **el índice del gemelo**. Su jerarquía (finca → sector → equipo) es la misma que
la de los temas MQTT (`finca/sectorN/…`), y cada elemento lleva escritos su identificador y sus tags. Tres
servicios la usan:

- **Localizar**: un aviso se enciende sobre su sector y un fallo de comunicaciones, en la antena de la pasarela.
- **Separar el aparato del cultivo**: una sonda caída pone el sector en gris con su LED parpadeando. No lo pinta
  como «peligro», porque el fallo es del aparato y no de la planta.
- **Decidir con la edad del dato a la vista**: al elegir un sector, el panel enseña su humedad, lo que esperaba
  el gemelo, las horas hasta regar y hace cuánto llegó el último dato.

El visor tiene tres modos: la grabación de agosto (el registro real), el directo (lo que llega por MQTT) y,
desde la versión 7, la **simulación con riego** (§6.11). En ese modo, y en directo cuando lo que se reproduce es
la finca simulada, lleva fijo un rótulo ámbar: «Simulación · riego automático ficticio. No son datos de la
finca.» (REQ-0039, figura 8.2). El fichero `.glb` no cambia: describe la finca real.

## 5.2 Estructura e identificadores

*Tabla 5.1. Jerarquía de la maqueta y datos de cada elemento, leídos del propio fichero `finca_arnesano.glb`.
S2 a S5 tienen la misma estructura que S1. Fuente: `python visor/herramientas/estructura_maqueta.py`.*

| Elemento (jerarquía) | Tags MQTT | Otros datos del elemento |
|---|---|---|
| `finca_arnesano` | — | Lugar: Arnesano (Lecce, Apulia, Italia). Fuente: el dataset [8]. Nota: maqueta esquemática; 1 unidad = 1 m |
| · `pasarela` | — | Pasarela IoT y antena (supuesta: el dataset no la describe) |
| · `sector1` | `finca/sector1/suelo`, `…/riego`, `…/estado`, `finca/gemelo/sector1`, `finca/gemelo/kpi/sector1`, `finca/alerta/+/sector1` | Sector 1; cultivo: tomate en suelo; modelo de suelo: `TOMATO_SOIL`; caudal nominal: 1,1 L/min |
| · · `SUT00001` | `finca/sector1/suelo` | Sonda de humedad del suelo, con conductividad y pH (`SNPK00001`) |
| · · `AIRR00001` | `finca/sector1/riego` | Válvula de riego y línea de goteo. Los litros son minutos × caudal nominal: no hay caudalímetro |
| · · `cultivo` | — | Las plantas del sector (solo geometría) |
| · `sector2` … `sector5` | Los suyos | Tomate en suelo, tomate en maceta, calabacín y arándano (0,4 L/min). `sector3` no tiene tag de gemelo |

El fichero tiene 610 nodos, 22 con nombre propio. El resto son piezas de la geometría.

## 5.3 Formato estándar

La maqueta se guarda en **glTF 2.0 binario** (`.glb`) [15], que abren Blender, el visor 3D de Windows y cualquier
motor. La exporta el propio visor (botón «Exportar glTF», o `node visor/pruebas/exportar_maqueta.js`), de modo
que la maqueta y lo que se ve en pantalla no pueden divergir. Los datos de cada elemento van en el campo `extras`
de su nodo, que es el sitio que el estándar reserva para ello.

*Tabla 5.2. Validación del fichero con el validador oficial de Khronos (PRU-21, 3-dic-2026).*

| Comprobación | Resultado |
|---|---|
| Validador glTF de Khronos | ✔ 0 errores, 0 avisos |
| Extensiones obligatorias | ✔ Ninguna: se abre en cualquier programa |
| Tamaño y geometría | 379 kB · 104 mallas · 37 materiales · 5600 triángulos |
| Una sola raíz (`finca_arnesano`) y nodo de la pasarela | ✔ |
| Cada sector cuelga de la finca y contiene su sonda y su válvula, con sus tags | ✔ Los cinco |
| Abrirlo en Blender | Sin ejecutar aquí |

## 5.4 Configuración de cada equipo (*as-built*)

*Tabla 5.3. Configuración conocida de cada sector. Fuente: README del dataset [8].*

| Sector | Cultivo y sustrato | Sonda | Válvula | Caudal nominal | Marchitez / MADP / CC / saturación | Riega entre | Estado del equipo en agosto de 2025 |
|---|---|---|---|---|---|---|---|
| S1 | Tomate, suelo | `SUT00001`, `SNPK00001` | `AIRR00001` | 1,1 L/min | 20 / 40 / 60 / 80 | 40 y 60 % | Sonda bien. Última apertura de la válvula: 15-jul |
| S2 | Tomate, suelo | `SUT00002`, `SNPK00002` | `AIRR00002` | 1,1 L/min | 20 / 40 / 60 / 80 | 40 y 60 % | Sonda bien. Última apertura: 15-jul |
| S3 | Tomate, maceta | `SUT00003`, `SNPK00003` | `AIRR00003` | 1,1 L/min | 30 / 60 / 80 / 90 | 60 y 80 % | **Sonda averiada: marca 0 %**. Última apertura: 13-jul |
| S4 | Calabacín | `SUT00004`, `SNPK00004` | `AIRR00004` | 1,1 L/min | 40 / 80 / 90 / 95 | 80 y 90 % | Sonda bien. 7,5 riegos al día de 7 min (mediana) |
| S5 | Arándano | `SUT00005`, `SNPK00005` | `AIRR00005` | 0,4 L/min | 35 / 70 / 90 / 95 | 50 y 60 % | Sonda bien. 15 pulsos al día de 5 min (mediana) |

Datos comunes: coordenadas 40,349306° N, 18,081556° E; una lectura cada 10 min; equipos compartidos `AFIRR00001`
(fertirrigación), `STI00001`, `SUI00001`, `STE00001` y `SUE00001` (clima). El «estado en agosto» sale de la
telemetría en bruto de las válvulas (§6.8).

**Lo que no se conoce.** El dataset no publica el número de serie, el firmware, la fecha de calibración ni la
profundidad de cada sonda. Esos campos son los que más importan en una configuración *as-built* y aquí faltan:
se declaran como desconocidos en vez de inventarlos. En una instalación propia irían en el mismo campo `extras`
de cada nodo.

**Configuración del propio gemelo** (lo que sí se controla): imágenes y versiones en §7.1; modelos de
`python/modelos/gemelo.json`, entrenados el 22-nov-2026 y con las bandas de residuo recalculadas el 3-dic-2026.

## 5.5 Límites de la maqueta

- **La geometría es esquemática.** No hay plano de la finca: los cinco bancales están en fila y a una escala
  supuesta. Vale para localizar y comunicar. No vale para medir distancias ni para calcular sombras o pendientes.
- **Una sonda por sector.** La maqueta pinta todo el bancal con la humedad de un punto.
- **El fichero `.glb` es una foto.** Guarda la estructura y los vínculos, no los datos en vivo, que siguen
  llegando por MQTT al visor.
