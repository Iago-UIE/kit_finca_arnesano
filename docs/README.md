# Documentación técnica del gemelo del riego (finca de Arnesano)

Entregables de la documentación técnica del proyecto (60 % de la nota según la rúbrica), versionados con el
código. Cada capítulo corresponde a un criterio de la rúbrica.

*Tabla 0.1. Capítulos, criterio de la rúbrica y estado a 27-nov-2026.*

| Capítulo | Criterio | Estado |
|---|---|---|
| [1. Propósito y CONOPS](01_conops.md) | A1 · 7 % | Hecho. Falta el contraste con alguien ajeno al proyecto (§1.10) |
| [2. Requisitos y trazabilidad](02_requisitos.md) | A2 · 7 % | Hecho: 33 requisitos con ficha y trazabilidad en los dos sentidos (generado) |
| 3. Arquitectura y diseño | A3 · 10 % | Por hacer |
| 4. Interfaces y calidad del dato | A4 · 8 % | Por hacer (el contrato de datos del README es la base) |
| 5. Maqueta digital | A5 · 5 % | Por hacer (exportación glTF con los tags) |
| 6. Modelos: fichas, calibración y validación | A6 · 12 % | Por hacer (resultados en `python/resultados/resumen.md`) |
| [7. Código, infraestructura y despliegue](07_despliegue.md) | A7 · 5 % | Hecho. Faltan dos pruebas con Docker en el PC del autor (copia y fallos en directo) |
| [8. Verificación y sostenimiento](08_verificacion.md) | A8 · 3 % | Matriz e informe de pruebas generados; falta el plan de sostenimiento |
| 9. Glosario y bibliografía | A9 · 3 % | Por hacer |

## Cómo se mantiene

- **Trazabilidad**: la única fuente es [`trazabilidad/trazabilidad.yaml`](trazabilidad/trazabilidad.yaml).
  Tras cambiarla, `python docs/herramientas/trazabilidad.py` regenera las tablas y las fichas de los capítulos
  2 y 8. Con `--comprobar` falla si queda algún hueco.
- **Figuras**: en `figuras/`, en SVG, para que se lean en el repositorio y en el PDF.
- **Pruebas**: `sh scripts/probar.sh` (capítulo 7).

La estructura se ajustará a la plantilla del anexo 10.4 de la *Guía para la construcción de un gemelo digital*
cuando esté disponible.
