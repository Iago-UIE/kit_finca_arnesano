# Documentación técnica del gemelo del riego (finca de Arnesano)

Entregables de la documentación técnica del proyecto, versionados con el código en <https://github.com/Iago-UIE/kit_finca_arnesano>. La versión corta, un
documento de una página por criterio de la rúbrica, está en `documentos_rubrica/`. Cada capítulo corresponde a un
criterio de la rúbrica. Para leerlo todo seguido: `python docs/herramientas/construir_pdf.py` (un solo PDF, con el
formato de la plantilla de documentos de la UIE: portada con el logo, «Contenido» y «Cuadros, gráficos, tablas y otros
elementos» con su página; para los números de página hace falta `pip install pypdf`). Ya construido:
`documentos_rubrica/documentacion_tecnica_completa.pdf`.

*Tabla 0.1. Capítulos, criterio de la rúbrica y estado a 8-dic-2026.*

| Capítulo | Criterio | Estado |
|---|---|---|
| [Resumen](00_resumen.md) | — | El problema, las decisiones, la evidencia y los límites en tres páginas |
| [1. Propósito y CONOPS](01_conops.md) | A1 · 7 % | Hecho. Contrastado el 9-dic con una persona ajena al proyecto (§1.10) |
| [2. Requisitos y trazabilidad](02_requisitos.md) | A2 · 7 % | 40 requisitos con la ficha de la guía (su tabla 10.1) y trazabilidad en los dos sentidos (generado) |
| [3. Arquitectura y diseño](03_diseno.md) | A3 · 10 % | Hecho, con la estructura del documento de diseño de la guía (apartado 10.4): capas, flujos con tiempos medidos, 24 decisiones con su alternativa y asignación de requisitos |
| [4. Interfaces y calidad del dato](04_interfaces.md) | A4 · 8 % | Hecho: una ficha por interfaz y por tag (tabla 10.2 de la guía) y la estructura V/Q/K. Seguridad de la interfaz diseñada y sin implementar |
| [5. Maqueta digital](05_maqueta.md) | A5 · 5 % | Hecho: `visor/maqueta/finca_arnesano.glb`, validado |
| [6. Modelos: fichas, calibración y validación](06_modelos.md) | A6 · 12 % | Hecho: 8 fichas con los campos de la guía (su tabla 10.3) (la sexta, la finca simulada con riego automático; la séptima y la octava, el asistente y los avisos por correo), límites de validez y comprobación con la telemetría en bruto |
| [7. Código, infraestructura y despliegue](07_despliegue.md) | A7 · 5 % | Hecho. Repositorio git con las doce entregas, importadas el 8-dic (sin git durante el desarrollo). Desplegado con Docker en el PC del autor el 3-dic (versión 6) y el 6-dic (versión 7), y en el portátil de la exposición el 8-dic (versión 7.2: 64 de 64), con una copia de seguridad hecha allí y aún sin restaurar |
| [8. Verificación y sostenimiento](08_verificacion.md) | A8 · 3 % | Hecho: matriz, ensayos del 3 y del 4-dic (el último, con la finca simulada), el fallo del cambio de demo (6-dic), el despliegue en el portátil, el asistente con Ollama y la copia de seguridad (8-dic), límites y plan de sostenimiento |
| [9. Glosario y bibliografía](09_glosario_bibliografia.md) | A9 · 3 % | Hecho. Cita completa del dataset (Mendeley Data, V2) desde el 8-dic. El PDF, con el formato de la plantilla de documentos de la UIE desde el 8-dic |
| [10. Uso de inteligencia artificial](10_uso_ia.md) | — | Versión larga de la declaración. La que se entrega es la de una página, que firma el autor (no se ha encontrado plantilla en el campus) |
| [Guion de la exposición](guion_exposicion.md) | B1 a B5 | 15 minutos, siete de ellos con el programa en marcha: diez diapositivas (una dice qué temas de la asignatura hay dentro y otra, lo que enseñaron los datos), dieciséis de reserva (entre ellas los modelos parámetro por parámetro, la PINN y los avisos por correo) y una chuleta de conceptos y preguntas. No entra en el PDF |

## Cómo se mantiene

- **Trazabilidad**: la única fuente es [`trazabilidad/trazabilidad.yaml`](trazabilidad/trazabilidad.yaml).
  Tras cambiarla, `python docs/herramientas/trazabilidad.py` regenera las tablas y las fichas de los capítulos
  2 y 8. Con `--comprobar` falla si queda algún hueco.
- **Figuras**: en `figuras/`, en SVG. La de la arquitectura se genera con `herramientas/figura_arquitectura.py`.
  Las gráficas de resultados están en `python/resultados/` y las capturas del ensayo, en `capturas/vivo/`.
- **Pruebas**: `sh scripts/probar.sh` (capítulo 7). **Cadena en marcha**: `python verificar.py` (§7.9).
- **Evidencias**: en `evidencias/`. Las salidas de `verificar.py` con Docker en el PC del autor (3-dic, versión 6;
  6-dic, versión 7), las pruebas del propio programa hechas sin Docker (4-dic, versiones 6.1 y 7), la finca
  simulada entera por la cadena real, comparada con su grabación (4-dic), el cambio de demo sin «⏹ Parar»
  antes y después de corregirlo (6-dic), el ensayo sin Docker de la demo de la exposición con la 7.1 (6-dic) y
  los avisos por correo de la 7.2 con un servidor de correo de mentira: la demo y el bloque 10 de `verificar.py` (7-dic).
- **Finca simulada** (§6.11): se regenera con `python python/finca_simulada.py`. No son datos de la finca, y
  en cada tabla y figura que sale de ella se dice.
- **Convención**: «✔ comprobado» es que se ejecutó y se vio el resultado; «sin ejecutar», que está escrito y
  no se ha probado.

La estructura sigue los criterios de la rúbrica. Se ajustará a la plantilla del anexo 10.4 de la *Guía para la
construcción de un gemelo digital* cuando se disponga de ella.
