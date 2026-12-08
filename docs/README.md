# Documentación técnica del gemelo del riego (finca de Arnesano)

Entregables de la documentación técnica del proyecto, versionados con el código. Cada capítulo corresponde a un
criterio de la rúbrica. Para leerlo todo seguido: `python docs/herramientas/construir_pdf.py` (un solo PDF).

*Tabla 0.1. Capítulos, criterio de la rúbrica y estado a 4-dic-2026.*

| Capítulo | Criterio | Estado |
|---|---|---|
| [Resumen](00_resumen.md) | — | El problema, las decisiones, la evidencia y los límites en tres páginas |
| [1. Propósito y CONOPS](01_conops.md) | A1 · 7 % | Hecho. Sin contrastar con alguien ajeno al proyecto (§1.10) |
| [2. Requisitos y trazabilidad](02_requisitos.md) | A2 · 7 % | 37 requisitos con ficha y trazabilidad en los dos sentidos (generado) |
| [3. Arquitectura y diseño](03_diseno.md) | A3 · 10 % | Hecho: capas, flujos con tiempos medidos y 18 decisiones con su alternativa |
| [4. Interfaces y calidad del dato](04_interfaces.md) | A4 · 8 % | Hecho. Seguridad de la interfaz diseñada y sin implementar |
| [5. Maqueta digital](05_maqueta.md) | A5 · 5 % | Hecho: `visor/maqueta/finca_arnesano.glb`, validado |
| [6. Modelos: fichas, calibración y validación](06_modelos.md) | A6 · 12 % | Hecho: 5 fichas, límites de validez y comprobación con la telemetría en bruto |
| [7. Código, infraestructura y despliegue](07_despliegue.md) | A7 · 5 % | Hecho. Sin historial de git. Desplegado con Docker el 3-dic en el PC del autor (versión 6) |
| [8. Verificación y sostenimiento](08_verificacion.md) | A8 · 3 % | Hecho: matriz, ensayos del 3 y del 4-dic, límites y plan de sostenimiento |
| [9. Glosario y bibliografía](09_glosario_bibliografia.md) | A9 · 3 % | Hecho. Faltan los autores y el DOI del dataset (no publicados en su README) |
| [10. Uso de inteligencia artificial](10_uso_ia.md) | — | Borrador para la plantilla del campus |
| [Guion de la exposición](guion_exposicion.md) | B1 a B5 | 8 minutos y seis diapositivas de reserva. No entra en el PDF |

## Cómo se mantiene

- **Trazabilidad**: la única fuente es [`trazabilidad/trazabilidad.yaml`](trazabilidad/trazabilidad.yaml).
  Tras cambiarla, `python docs/herramientas/trazabilidad.py` regenera las tablas y las fichas de los capítulos
  2 y 8. Con `--comprobar` falla si queda algún hueco.
- **Figuras**: en `figuras/`, en SVG. La de la arquitectura se genera con `herramientas/figura_arquitectura.py`.
  Las gráficas de resultados están en `python/resultados/` y las capturas del ensayo, en `capturas/vivo/`.
- **Pruebas**: `sh scripts/probar.sh` (capítulo 7). **Cadena en marcha**: `python verificar.py` (§7.9).
- **Evidencias**: en `evidencias/`. La salida de `verificar.py` con Docker en el PC del autor (3-dic, versión 6)
  y las pruebas del propio programa hechas sin Docker (4-dic, versión 6.1).
- **Convención**: «✔ comprobado» es que se ejecutó y se vio el resultado; «sin ejecutar», que está escrito y
  no se ha probado.

La estructura sigue los criterios de la rúbrica. Se ajustará a la plantilla del anexo 10.4 de la *Guía para la
construcción de un gemelo digital* cuando se disponga de ella.
