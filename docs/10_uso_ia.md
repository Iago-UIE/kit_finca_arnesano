# 10. Uso de inteligencia artificial

| Documento | Versión | Fecha | Autor |
|---|---|---|---|
| Borrador de la declaración responsable de uso de IA | 0.1 | 3-dic-2026 | Iago Casalderrey Casalderrey |

> **Borrador.** La declaración que cuenta es la de la plantilla del campus virtual. Este capítulo reúne lo que
> hay que trasladar a ella. La columna «Qué he comprobado yo» solo puede rellenarla el autor, con lo que haya
> hecho de verdad: las casillas marcadas como «por hacer» no deben declararse hasta hacerlas.

## 10.1 Herramienta

Claude, de Anthropic, usado como asistente conversacional y de programación entre el 22 de noviembre y el 3 de
diciembre de 2026 (anotar aquí la versión del modelo que figure en la aplicación).

## 10.2 Para qué se ha usado y qué se ha comprobado

*Tabla 10.1. Uso de la IA por partes del proyecto. La última columna la rellena el autor.*

| Parte | Qué hizo la herramienta | Qué he comprobado yo |
|---|---|---|
| Elección del activo y de los datos | Proponer cómo convertir el dataset de Arnesano en un flujo de sensores | *Por rellenar* |
| Flujo de Node-RED (5 pestañas) | Generar las funciones y el flujo; corregirlo tras los fallos del despliegue | Lo desplegué en mi PC el 23-nov y comuniqué los fallos (Node-RED arrancaba vacío, puertos ocupados). *Completar: ¿puedo explicar cada pestaña?* |
| Servicio del gemelo, modelos (FAO-56, SINDy, PINN), KPI y detectores | Generar el código, entrenar los modelos y calcular las métricas | *Por hacer: ejecutar `python entrenar_gemelo.py --sin-pinn` y `python ver_sindy.py --sector 5`, y comparar con las tablas del capítulo 6* |
| Asistente | Generar el código, las reglas y los conjuntos de preguntas | *Por hacer: probar 5 preguntas propias en la página y anotar las respuestas* |
| Maqueta 3D y paneles de Grafana | Generar el visor, la exportación glTF y las consultas | *Por hacer: abrir la maqueta en directo y los dos paneles con la demo en marcha; guardar una captura de cada uno* |
| Ensayo del 3-dic y análisis de la telemetría en bruto | Ejecutar la cadena sin Docker, medir los tiempos y hacer el análisis | El 23-nov, con el sistema en mi PC, pregunté por qué el arándano no se regaba nunca y si faltaba algún dato esencial; la telemetría en bruto contestó el 3-dic: faltaba el 89 % del riego. *Por hacer: `docker compose exec gemelo python verificar.py --con-fallo` y `python comprobar_riego_bruto.py` en mi PC* |
| Pruebas automáticas | Escribirlas | *Por hacer: `sh scripts/probar.sh` (o `scripts\probar.ps1`) y comprobar que pasan las 50* |
| Documentación técnica y diapositivas | Redactar los capítulos, las tablas y las figuras a partir del código y de los resultados | *Por hacer: leer cada capítulo y corregir lo que no entienda o no comparta* |
| Bibliografía | Proponer las referencias | *Por hacer: comprobar cada referencia y completar los autores y el DOI del dataset desde su página de Mendeley* |

## 10.3 Lo que la herramienta no pudo hacer y queda sin comprobar

- Ejecutar el sistema con Docker, InfluxDB y Grafana (tabla 8.7).
- Contrastar el CONOPS con una persona ajena al proyecto (§1.10).
- Comprobar los umbrales agronómicos con quien cultiva.

## 10.4 Regla que me aplico

Lo que no sepa explicar en la exposición cuenta como no hecho. Antes de entregar tengo que poder responder, sin
mirar el documento, a estas preguntas: qué decisión mejora el gemelo y para quién; por qué no riega solo; qué
hace cada una de las cinco capas; por qué el modelo del arándano vale en septiembre y no en agosto; qué es el
residuo y por qué hay dos escalas; qué pasa cuando una lectura es imposible, cuando se cae la red y cuando se cae
el servicio; qué recibe y qué no recibe el modelo de lenguaje; y qué partes no se han ejecutado.
