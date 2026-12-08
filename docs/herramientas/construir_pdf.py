#!/usr/bin/env python3
"""Junta los capítulos de docs/ en un solo HTML imprimible y, si hay Chromium, en un PDF.

    python docs/herramientas/construir_pdf.py            → docs/salida/documentacion_tecnica.html (+ .pdf)

Necesita pandoc (https://pandoc.org). Para el PDF usa Chromium con Playwright si está instalado
(variable CHROMIUM para indicar la ruta); si no, abre el HTML en el navegador e imprime a PDF.
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
SALIDA = DOCS / "salida"
CAPITULOS = ["00_resumen.md", "01_conops.md", "02_requisitos.md", "03_diseno.md", "04_interfaces.md", "05_maqueta.md",
             "06_modelos.md", "07_despliegue.md", "08_verificacion.md", "09_glosario_bibliografia.md", "10_uso_ia.md"]

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font: 10.5pt/1.45 "Inter", "Segoe UI", Arial, sans-serif; color: #15211B; max-width: 178mm; margin: 0 auto; }
h1 { font-size: 20pt; margin: 0 0 8pt; page-break-before: always; color: #15211B; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 13.5pt; margin: 16pt 0 6pt; border-bottom: 1px solid #DCD6C9; padding-bottom: 2pt; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; }
h4 { font-size: 10.5pt; margin: 10pt 0 3pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
p:has(> em:only-child), p:has(> img) { break-after: avoid; page-break-after: avoid; }
p:has(> img) { break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 10pt; font-size: 8.6pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #DCD6C9; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #F0ECE2; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 8.8pt; background: #F4F1EA; padding: 0 2pt; }
pre { background: #F4F1EA; padding: 6pt 8pt; font-size: 8.6pt; white-space: pre-wrap; }
blockquote { margin: 8pt 0; padding: 6pt 10pt; background: #FFF6E8; border-left: 3pt solid #B86A2E; }
img { max-width: 100%; }
figure { margin: 8pt 0; } figcaption { display: none; }
em { color: #46524B; }
.portada { page-break-after: always; padding-top: 60mm; }
.portada h1 { page-break-before: avoid; font-size: 26pt; }
.portada p { font-size: 12pt; color: #46524B; }
"""


def main():
    if not shutil.which("pandoc"):
        sys.exit("Falta pandoc: https://pandoc.org/installing.html")
    SALIDA.mkdir(exist_ok=True)
    partes = [f"""<div class="portada">

# Gemelo digital del riego · finca de Arnesano

Documentación técnica del proyecto · Empresa Inteligente y Gemelos Digitales (UIE)

Iago Casalderrey Casalderrey · {date.today().strftime('%d-%m-%Y')}

</div>
"""]
    for c in CAPITULOS:
        ruta = DOCS / c
        if ruta.exists():
            texto = ruta.read_text(encoding="utf-8")
            texto = re.sub(r"<!-- (inicio|fin):[a-z-]+ -->\n", "", texto)
            # en el PDF, que un identificador (REQ-01) o un número con separador de miles (27 360) no se partan en dos líneas
            texto = re.sub(r"\b(COMP|REQ|PRU|CAP|OBJ|INT|D)-(\d)", "\\1\u2011\\2", texto)
            texto = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", texto)
            partes.append(texto)
        else:
            partes.append(f"# {c[3:-3].replace('_', ' ').capitalize()}\n\n> Capítulo por escribir.\n")
    md = SALIDA / "documentacion_tecnica.md"
    md.write_text("\n\n".join(partes), encoding="utf-8")
    css = SALIDA / "estilo.css"
    css.write_text(CSS, encoding="utf-8")
    html = SALIDA / "documentacion_tecnica.html"
    subprocess.run(["pandoc", str(md), "-f", "markdown-implicit_figures", "-t", "html5", "--standalone",
                    "--embed-resources", "--resource-path", str(DOCS), "--css", str(css), "--columns=10000",
                    "--metadata", "title=Gemelo digital del riego · documentación técnica", "--metadata", "lang=es",
                    "-o", str(html)], check=True)
    texto = html.read_text(encoding="utf-8")
    texto = re.sub(r'<header id="title-block-header">.*?</header>', "", texto, flags=re.S)
    html.write_text(texto, encoding="utf-8")
    print(f"HTML: {html}")
    pdf = SALIDA / "documentacion_tecnica.pdf"
    script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch({{ executablePath: process.env.CHROMIUM || undefined }});
  const p = await b.newPage();
  await p.goto('file://{html.as_posix()}');
  await p.pdf({{ path: '{pdf.as_posix()}', format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:7pt;width:100%;text-align:center;color:#6B766E">Gemelo digital del riego · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
    margin: {{ top: '16mm', bottom: '16mm', left: '14mm', right: '14mm' }} }});
  await b.close();
}})();
"""
    try:
        subprocess.run(["node", "-e", script], check=True, env={**os.environ})
        print(f"PDF:  {pdf}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Sin Playwright: abre el HTML en el navegador e imprime a PDF.")


if __name__ == "__main__":
    main()
