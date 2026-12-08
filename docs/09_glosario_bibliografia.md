# 9. Glosario y bibliografía

| Entregable | Versión | Fecha | Autor |
|---|---|---|---|
| A9 · Glosario, siglas y bibliografía | 1.2 | 8-dic-2026 | Iago Casalderrey Casalderrey |

## 9.1 Glosario

*Tabla 9.1. Términos y siglas usados en la documentación. Fuente: elaboración propia a partir de [1], [4] y [14].*

| Término | Significado en este proyecto |
|---|---|
| Activo | Lo que se gemela: el riego de los cinco sectores de la finca de Arnesano. Aquí lo representa el registro real de 2025, reproducido por MQTT |
| Agua útil | Agua que el suelo de la zona de raíces guarda entre la capacidad de campo y el punto de marchitez, en mm (TAW en FAO-56 [4]) |
| Borde y nube | Borde: lo que se ejecuta junto al activo (broker, validación, reglas). Nube: lo que puede vivir lejos (histórico, analítica). Lo que decide en poco tiempo vive en el borde |
| Bucket | Almacén de InfluxDB. El del proyecto se llama `finca` |
| Caducado | Dato más viejo que su edad máxima admisible (30 min de la finca). No se decide con él |
| Capacidad de campo (CC) | Humedad que el suelo retiene después de drenar. Por encima sobra agua |
| CONOPS | Concepto de operación: para qué sirve el sistema, quién lo usa y en qué situaciones |
| Cuarentena | Donde va una lectura imposible (por ejemplo, humedad de 104 %): se guarda con su motivo y su valor, y no llega a los modelos |
| CUSUM | Detector que acumula las desviaciones pequeñas y avisa cuando la suma pasa un umbral [13] |
| Enclavamiento | Condición que impide una acción aunque el controlador la pida. Aquí: no regar sin lectura válida y un tope de minutos al día (solo en la finca simulada) |
| ET0 | Evapotranspiración de referencia: el agua que pierde por hora un cultivo tipo, en mm/h. Se calcula con la meteorología [4] |
| EWMA | Media móvil con pesos que decaen. Detector de derivas lentas [11] |
| Fallo abierto y fallo cerrado | Ante un fallo, lo informativo se sigue dando en modo degradado (abierto). Lo que tendría efecto físico no se ejecuta y pasa a una persona (cerrado) |
| FAO-56 | Método de la FAO para calcular la ET0 (ecuación de Penman-Monteith) y el balance de agua del suelo [4] |
| Finca simulada | Escenario calculado con el tiempo real de agosto, un suelo simulado y riego automático (§6.11). No son datos de la finca y va siempre rotulada |
| Flux | Lenguaje de consulta de InfluxDB 2 |
| Gemelo digital | Representación de un activo que se mantiene fiel con sus datos y devuelve decisiones o acciones. Ver «sombra digital» |
| glTF | Formato estándar abierto para modelos 3D (ISO/IEC 12113) [15] |
| Habilidad | 1 − RMSE del modelo / RMSE de la persistencia. Mayor que 0: el modelo mejora a «mañana igual que hoy». KPI 3 |
| Idempotente | Que da el mismo resultado si el mismo mensaje llega dos veces |
| Isolation Forest | Detector de anomalías por aprendizaje automático: aísla los puntos raros con pocos cortes [10] |
| Kc | Coeficiente de cultivo: lo que evapotranspira un cultivo respecto a la referencia (ETc = Kc·ET0) [4] |
| KPI | Indicador con fórmula, ventana, umbral y decisión que dispara. Aquí son tres: horas de estrés, disponibilidad del dato y habilidad del gemelo |
| Lago de datos | Copia de cada lectura tal cual llega, antes de validarla (medida `crudo`) |
| Lazo cerrado | Cuando la decisión vuelve al activo sin pasar por una persona. Aquí solo existe en la finca simulada |
| MADP | Punto de agotamiento permitido: por debajo, el cultivo sufre estrés hídrico |
| Measurement (medida) | «Tabla» de InfluxDB: `suelo`, `riego`, `gemelo`… |
| MQTT | Protocolo de mensajes por publicación y suscripción [14]. Un *tema* (topic) es la dirección de un mensaje: `finca/sector4/suelo` |
| OV-1 | Vista operacional de alto nivel: un dibujo del sistema, sus usuarios y su entorno |
| Origen de los datos | De dónde sale lo que se reproduce: el registro real o la finca simulada. Lo anuncia el tema `finca/origen` |
| p95 | Percentil 95: el valor que no se supera el 95 % de las veces. Se diseña con él y no con la media |
| Persistencia | El modelo más simple: «dentro de 24 h, la humedad será la de ahora». Es la referencia que hay que mejorar |
| PINN | Red neuronal informada por la física: aprende de los datos y a la vez cumple una ecuación [6] |
| PMP | Punto de marchitez permanente: por debajo, la planta no se recupera |
| pp | Puntos porcentuales de humedad (de 60 % a 62 % hay 2 pp) |
| QoS | Garantía de entrega de MQTT. QoS 0: como mucho una vez. QoS 1: al menos una vez (puede llegar repetido) |
| Residuo | Humedad medida menos humedad que esperaba el gemelo. Si se sale de su banda, pasa algo que el modelo no conoce |
| Retenido | Mensaje MQTT que el broker guarda y entrega a quien se suscriba después |
| RLS | Mínimos cuadrados recursivos: recalibra un parámetro con cada dato nuevo |
| RMSE | Raíz del error cuadrático medio. Aquí, en puntos de humedad |
| SINDy | Método que descubre la ecuación de un sistema a partir de sus datos, eligiendo pocos términos de una lista [5] |
| Sombra digital | Representación que recibe datos del activo de forma automática, pero no le devuelve nada automáticamente [1, 19] |
| Tag | Señal identificada de forma única, con su valor, su calidad, su coherencia y su marca de tiempo [22]. Aquí se nombra `EQUIPO.magnitud` y viaja como tema MQTT más campo; fichas en las tablas 4.4 y 4.5 |
| Testamento (LWT) | Mensaje que el broker publica por un cliente cuando este se desconecta sin despedirse |
| V/Q/K | Valor (V), calidad de la comunicación (Q) y coherencia del valor (K): lo que lleva cada tag, con su marca de tiempo [22]. Aquí, Q y K se deducen y todavía no viajan en cada mensaje (§4.5) |

Equipos del ensayo (identificadores del dataset [8]): `SUT0000n`, sonda de humedad del sector *n*; `SNPK0000n`, sonda
de conductividad y pH; `AIRR0000n`, válvula de riego; `AFIRR00001`, unidad de fertirrigación compartida;
`STI00001` y `SUI00001`, temperatura y humedad del aire dentro del invernadero; `STE00001` y `SUE00001`, fuera.

## 9.2 Bibliografía

Formato: autor (año), título y fuente, en orden de primera aparición por capítulos. Los números entre corchetes
del texto remiten a esta lista.

1. Ferreiroa, R. (2026). *Sesión 01. Introducción a los gemelos digitales: conectando el mundo físico y el
   digital* [diapositivas, 2-sep-2026]. Asignatura Gemelo Digital, UIE.
2. Verdantix (2019). Clasificación de cinco niveles de madurez de un gemelo digital. Citada a través de [1]
   (diapositiva «La escalera de madurez»).
3. ISO/IEC 30186:2025. *Digital twin — Maturity model and guidance for a maturity assessment*. 1.ª ed.,
   julio de 2025. ISO/IEC JTC 1/SC 41.
4. Allen, R. G., Pereira, L. S., Raes, D. y Smith, M. (1998). *Crop evapotranspiration: guidelines for
   computing crop water requirements*. FAO Irrigation and Drainage Paper 56. FAO, Roma.
5. Brunton, S. L., Proctor, J. L. y Kutz, J. N. (2016). Discovering governing equations from data by sparse
   identification of nonlinear dynamical systems. *Proceedings of the National Academy of Sciences*, 113(15),
   3932-3937.
6. Raissi, M., Perdikaris, P. y Karniadakis, G. E. (2019). Physics-informed neural networks: a deep learning
   framework for solving forward and inverse problems involving nonlinear partial differential equations.
   *Journal of Computational Physics*, 378, 686-707.
7. de Silva, B. M., Champion, K., Quade, M., Loiseau, J.-C., Kutz, J. N. y Brunton, S. L. (2020). PySINDy: a
   Python package for the sparse identification of nonlinear dynamical systems from data. *Journal of Open
   Source Software*, 5(49), 2104.
8. Adamo, T., Colizzi, L., Dimauro, G., Guerriero, E. y Lomonte, N. (2026). *Soil Moisture, Irrigation
   Actuator and Weather Dataset from a Multi-Sector Precision-Irrigation Field Trial (Arnesano, Apulia, Italy,
   2025)* (V2) [Conjunto de datos]. Mendeley Data. <https://doi.org/10.17632/c837v6p8ph.2>. Licencia CC BY 4.0;
   publicada el 14-9-2026. Los ficheros usados llevan fecha del 18-9-2026, posterior a
   esa publicación; el README interno, escrito antes de publicar, aún dice «Version 1.0» y deja el DOI por
   asignar. Los autores piden citar también el artículo que usa el dataset: Adamo, T., Colizzi, L., Dimauro, G.,
   Guerriero, E. y Lomonte, N. (2026). Empirical decision model learning for multi-sector greenhouse irrigation
   under water supply restrictions. *Smart Agricultural Technology*, 15, 102558.
   doi:10.1016/j.atech.2026.102558.
9. ANSI/ISA-18.2-2016. *Management of Alarm Systems for the Process Industries*. International Society of
   Automation.
10. Liu, F. T., Ting, K. M. y Zhou, Z.-H. (2008). Isolation Forest. *Eighth IEEE International Conference on
    Data Mining*, 413-422.
11. Roberts, S. W. (1959). Control chart tests based on geometric moving averages. *Technometrics*, 1(3), 239-250.
12. Zippenfenig, P. (2023). *Open-Meteo.com Weather API* [software]. Zenodo. doi:10.5281/zenodo.7970649. Datos
    del reanálisis ERA5: Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal
    Meteorological Society*, 146(730), 1999-2049.
13. Page, E. S. (1954). Continuous inspection schemes. *Biometrika*, 41(1-2), 100-115.
14. OASIS (2014). *MQTT Version 3.1.1*. OASIS Standard.
15. Khronos Group (2021). *glTF 2.0 Specification*. Publicada también como ISO/IEC 12113:2022.
16. ISO 23247:2021. *Automation systems and integration — Digital twin framework for manufacturing* (partes 1 a 4).
17. Ferreiroa, R. (2026). *Rúbrica de evaluación del proyecto de gemelo digital. Documentación técnica y
    exposición con demostración*. UIE.
18. Material de la asignatura (2026). *Gemelo digital de un fan coil con herramientas de código abierto:
    tutorial paso a paso* (manual, versión 2) y sesiones S04, S08, S09, S10, S11 y S12. UIE.
19. Kritzinger, W., Karner, M., Traar, G., Henjes, J. y Sihn, W. (2018). Digital Twin in manufacturing: a
    categorical literature review and classification. *IFAC-PapersOnLine*, 51(11), 1016-1022.
20. InfluxData (2025). *The future of Flux*. Documentación de Flux.
    <https://docs.influxdata.com/flux/v0/future-of-flux/> (consultada el 3-dic-2026).
21. Casalderrey, I. (2026). *Borrador S01: gemelo del sistema de riego de un invernadero* [actividad de la
    sesión 01, sin publicar].
22. Universidad Intercontinental de la Empresa (2026). *Guía para la construcción de un gemelo digital*.
    Asignatura de Gemelos Digitales. Sus plantillas (capítulo 10) dan forma a las fichas de requisito
    (tabla 10.1), de tag (10.2) y de modelo (10.3), y a la estructura del documento de diseño (10.4).

Programas usados (versiones en el capítulo 7): Eclipse Mosquitto, Node-RED y `node-red-contrib-influxdb`,
InfluxDB, Grafana, Python (NumPy, pandas, SciPy, scikit-learn, PySINDy, PyTorch, paho-mqtt), three.js y
Docker Compose.
