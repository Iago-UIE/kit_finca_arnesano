#!/usr/bin/env python3
"""Junta los capítulos de docs/ en un solo HTML imprimible y, si hay Chromium, en un PDF con el formato de la
plantilla de documentos de la UIE (campus virtual, carpeta «Proyectos, informes, exposiciones»): portada con el
logo, «Contenido», «Cuadros, gráficos, tablas y otros elementos» y el logo corto en la cabecera de cada página.

    python docs/herramientas/construir_pdf.py            → docs/salida/documentacion_tecnica.html (+ .pdf)

Necesita pandoc (https://pandoc.org). Para el PDF usa Chromium con Playwright si está instalado (variable CHROMIUM
para indicar la ruta); si no, abre el HTML en el navegador e imprime a PDF. Los números de página de los dos índices
salen de un primer PDF de prueba, y la portada se une al resto con pypdf (pip install pypdf). Sin pypdf, el PDF sale
de una pieza y los índices llevan enlaces, pero no números. Como en la plantilla, la portada no lleva número: la
página 1 es la del índice.
"""
import base64
import html as html_mod
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
SALIDA = DOCS / "salida"
UIE = Path(__file__).resolve().parent / "plantilla_uie"   # logos sacados de la plantilla de documentos de la UIE
CAPITULOS = ["00_resumen.md", "01_conops.md", "02_requisitos.md", "03_diseno.md", "04_interfaces.md", "05_maqueta.md",
             "06_modelos.md", "07_despliegue.md", "08_verificacion.md", "09_glosario_bibliografia.md", "10_uso_ia.md"]
TITULO = "Gemelo digital del riego de la finca de Arnesano · documentación técnica"
AUTOR = "Iago Casalderrey Casalderrey"
LETRA = "Calibri, Carlito, 'Segoe UI', Arial, sans-serif"   # la de la plantilla (Carlito mide igual que Calibri)

CSS = """
@page { size: A4; margin: 19mm 16mm 17mm 16mm; }
body { font: 10pt/1.4 %(letra)s; color: #15211B; max-width: 178mm; margin: 0 auto; }
h1 { font-size: 20pt; margin: 0 0 8pt; page-break-before: always; color: #15211B; }
h2 { font-size: 13pt; margin: 16pt 0 6pt; border-bottom: 1px solid #DCD6C9; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; }
h4 { font-size: 10pt; margin: 10pt 0 3pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
p:has(> em:only-child), p:has(> img) { break-after: avoid; page-break-after: avoid; }
p:has(> img) { break-inside: avoid; }
table { border-collapse: collapse; width: 100%%; margin: 4pt 0 10pt; font-size: 8.5pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #DCD6C9; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #F0ECE2; }
code { font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 8.2pt; background: #F4F1EA; padding: 0 2pt; }
pre { background: #F4F1EA; padding: 6pt 8pt; font-size: 8.2pt; white-space: pre-wrap; }
blockquote { margin: 8pt 0; padding: 6pt 10pt; background: #FFF6E8; border-left: 3pt solid #B86A2E; }
img { max-width: 100%%; }
figure { margin: 8pt 0; } figcaption { display: none; }
em { color: #46524B; }

/* portada, como la de la plantilla: logo arriba a la izquierda, título y autor */
.portada { height: 297mm; box-sizing: border-box; padding: 14mm 19mm 30mm; display: flex; flex-direction: column;
           page-break-after: always; }
.portada-logo { width: 82mm; }
.portada-centro { margin-top: 72mm; }
.portada-titulo { font-size: 30pt; line-height: 1.12; font-weight: 700; margin: 0 0 10pt; color: #15211B; }
.portada-sub { font-size: 15pt; margin: 0 0 26pt; color: #15211B; }
.portada-dato { font-size: 12pt; margin: 0 0 3pt; color: #46524B; }
.portada-autor { margin-top: auto; font-size: 13pt; font-weight: 700; color: #15211B; }

/* «Contenido» y «Cuadros, gráficos, tablas y otros elementos» */
.indice { page-break-before: always; page-break-after: always; }
.indice-titulo { font-size: 16pt; font-weight: 700; margin: 0 0 10pt; }
.indice p { margin: 0; break-inside: avoid; }
.indice a { display: flex; align-items: flex-end; color: inherit; text-decoration: none; }
.indice .t { flex: 0 1 auto; }
.indice .puntos { flex: 1 0 6mm; border-bottom: 1px dotted #8A948E; margin: 0 1.5mm 0.28em; }
.indice .n { flex: 0 0 9mm; text-align: right; }
.indice .i1 { font-weight: 700; margin-top: 5pt; }
.indice .i2 { padding-left: 7mm; font-size: 10pt; line-height: 1.38; }
.indice .il { font-size: 9.5pt; line-height: 1.32; margin-bottom: 1.5pt; }
.indice .il .t { padding-left: 17mm; text-indent: -17mm; }
.ancla { display: inline-block; width: 0; }
""" % {"letra": LETRA}

CABECERA = """<div style="width:100%%;box-sizing:border-box;padding:0 16mm;margin-top:1mm;display:flex;
justify-content:space-between;align-items:center;font-family:%(letra)s;font-size:7.5pt;color:#6B766E">
<img src="data:image/png;base64,%(logo)s" style="height:5.5mm"><span>Gemelo digital del riego · documentación
técnica</span></div>"""
PIE = """<div style="width:100%%;box-sizing:border-box;padding:0 16mm;display:flex;justify-content:space-between;
font-family:%(letra)s;font-size:7.5pt;color:#6B766E"><span>%(autor)s · Empresa Inteligente y Gemelos Digitales ·
UIE</span><span class="pageNumber"></span></div>"""


def version_y_fecha():
    """La versión y la fecha de la tabla del principio de 00_resumen.md."""
    texto = (DOCS / "00_resumen.md").read_text(encoding="utf-8")
    m = re.search(r"^\|\s*Gemelo digital[^|]*\|\s*([\d.]+)\s*\|\s*([^|]+?)\s*\|", texto, re.M)
    return (m.group(1), m.group(2)) if m else ("", date.today().strftime("%d-%m-%Y"))


def portada(version, fecha):
    return f"""<div class="portada">
<img class="portada-logo" src="herramientas/plantilla_uie/uie_logo.png" alt="Universidad Intercontinental de la Empresa">
<div class="portada-centro">
<p class="portada-titulo">Gemelo digital del riego<br>de la finca de Arnesano</p>
<p class="portada-sub">Documentación técnica del proyecto final</p>
<p class="portada-dato">Empresa Inteligente y Gemelos Digitales · curso 2026-2027</p>
<p class="portada-dato">Versión {version} · {fecha}</p>
</div>
<p class="portada-autor">{AUTOR}</p>
</div>

<!--INDICES-->
"""


def texto_plano(fragmento):
    return re.sub(r"[ \t\r\n]+", " ", html_mod.unescape(re.sub(r"<[^>]+>", "", fragmento))).strip()   # sin tocar los espacios duros


def marcar(texto):
    """Pone un ancla en cada título de nivel 1 y 2 y en cada leyenda de tabla o figura, y devuelve las dos listas."""
    cabeceras, leyendas = [], []

    def cabecera(m):
        ancla = f"ix-{len(cabeceras) + 1}"
        cabeceras.append((m.group(1), ancla, texto_plano(m.group(3))))
        return f'<{m.group(1)}{m.group(2)}><span class="ancla" id="{ancla}"></span>{m.group(3)}</{m.group(1)}>'

    def leyenda(m):
        ancla = f"ix-c{len(leyendas) + 1}"
        plano = re.split(r"\s+Fuentes?:", texto_plano(m.group(1)))[0]
        tipo, numero, resto = re.match(r"(Tabla|Figura) (\d+\.\d+)\.\s*(.*)", plano).groups()
        titulo = re.split(r"\.\s", resto, maxsplit=1)[0].rstrip(".")
        leyendas.append((f"{tipo} {numero}", ancla, titulo))
        return f'<p id="{ancla}"><em>{m.group(1)}</em>'

    def celda(m):   # que una ruta (visor/pruebas/x.js) o un tag (SUT0000n.humedad) puedan partirse en / _ y .
        trozos = re.split(r"(<[^>]+>)", m.group(2))
        trozos = [t if t.startswith("<") else re.sub(r"(?<=\w)([/_.])(?=[^\W\d])", r"\1<wbr>", t) for t in trozos]
        return m.group(1) + "".join(trozos) + m.group(3)

    texto = re.sub(r"(<t[dh](?: [^>]*)?>)(.*?)(</t[dh]>)", celda, texto, flags=re.S)
    texto = re.sub(r"<(h[12])((?: [^>]*)?)>(.*?)</\1>", cabecera, texto, flags=re.S)
    texto = re.sub(r"<p><em>((?:Tabla|Figura) \d+\.\d+\..*?)</em>", leyenda, texto, flags=re.S)
    return texto, cabeceras, leyendas


def indices(cabeceras, leyendas, paginas):
    def fila(clase, ancla, texto, etiqueta=""):
        et = f"<b>{etiqueta}</b>  " if etiqueta else ""
        return (f'<p class="{clase}"><a href="#{ancla}"><span class="t">{et}{html_mod.escape(texto)}</span>'
                f'<span class="puntos"></span><span class="n">{paginas.get(ancla, "")}</span></a></p>')

    contenido = "\n".join(fila("i1" if nivel == "h1" else "i2", ancla, t) for nivel, ancla, t in cabeceras)
    lista = "\n".join(fila("il", ancla, t, etiqueta) for etiqueta, ancla, t in leyendas)
    return (f'<nav class="indice"><p class="indice-titulo">Contenido</p>\n{contenido}\n</nav>\n'
            f'<nav class="indice"><p class="indice-titulo">Cuadros, gráficos, tablas y otros elementos</p>\n'
            f'{lista}\n</nav>\n')


def imprimir(html, pdf, modo):
    """modo: «cuerpo» (todo menos la portada, con cabecera y pie), «portada» (solo ella) o «todo» (sin pypdf)."""
    logo = base64.b64encode((UIE / "uie_corto.png").read_bytes()).decode()
    if modo == "portada":
        estilo = "body > *:not(.portada){display:none!important} body{max-width:none!important} @page{margin:0}"
        opciones = {"path": str(pdf), "format": "A4", "printBackground": True, "tagged": True}
    else:
        estilo = ".portada{display:none!important}" if modo == "cuerpo" else ""
        opciones = {"path": str(pdf), "format": "A4", "printBackground": True, "displayHeaderFooter": True,
                    "headerTemplate": CABECERA % {"letra": LETRA, "logo": logo},
                    "footerTemplate": PIE % {"letra": LETRA, "autor": AUTOR},
                    "outline": True, "tagged": True}
    script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch({{ executablePath: process.env.CHROMIUM || undefined }});
  const p = await b.newPage();
  await p.goto({json.dumps(html.as_uri())});
  if ({json.dumps(estilo)}) await p.addStyleTag({{ content: {json.dumps(estilo)} }});
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({json.dumps(opciones, ensure_ascii=False)});
  await b.close();
}})();
"""
    subprocess.run(["node", "-e", script], check=True, env={**os.environ})


def paginas_de(pdf):
    """Página impresa de cada ancla, según los destinos con nombre que Chromium deja en el PDF."""
    from pypdf import PdfReader
    lector = PdfReader(str(pdf))
    paginas = {}
    for nombre, destino in lector.named_destinations.items():
        try:
            paginas[str(nombre).lstrip("/")] = lector.get_destination_page_number(destino) + 1
        except Exception:
            pass
    return {k: v for k, v in paginas.items() if k.startswith("ix-")}


def unir(portada_pdf, cuerpo_pdf, destino, version, fecha):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, TextStringObject
    escritor = PdfWriter()
    escritor.append(PdfReader(str(portada_pdf)))
    escritor.append(PdfReader(str(cuerpo_pdf)))
    escritor.add_metadata({"/Title": TITULO, "/Author": AUTOR,
                           "/Subject": f"Empresa Inteligente y Gemelos Digitales (UIE) · versión {version} · {fecha}"})
    escritor.set_page_label(0, 0, prefix="Portada")
    escritor.set_page_label(1, len(escritor.pages) - 1, style="/D", start=1)
    escritor._root_object[NameObject("/Lang")] = TextStringObject("es-ES")
    escritor.page_mode = "/UseOutlines"
    with open(destino, "wb") as f:
        escritor.write(f)


def main():
    if not shutil.which("pandoc"):
        sys.exit("Falta pandoc: https://pandoc.org/installing.html")
    SALIDA.mkdir(exist_ok=True)
    version, fecha = version_y_fecha()
    partes = [portada(version, fecha)]
    for c in CAPITULOS:
        ruta = DOCS / c
        if ruta.exists():
            texto = ruta.read_text(encoding="utf-8")
            texto = re.sub(r"<!-- (inicio|fin):[a-z-]+ -->\n", "", texto)
            # en el PDF, que un identificador (REQ-0001) o un número con separador de miles (27 360) no se partan en dos líneas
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
                    "--metadata", f"title={TITULO}", "--metadata", "lang=es", "-o", str(html)], check=True)
    texto = html.read_text(encoding="utf-8")
    texto = re.sub(r'<header id="title-block-header">.*?</header>', "", texto, flags=re.S)
    texto, cabeceras, leyendas = marcar(texto)
    if "<!--INDICES-->" not in texto:
        sys.exit("No encuentro dónde poner los índices (<!--INDICES--> tras la portada)")

    def escribir(paginas):
        html.write_text(texto.replace("<!--INDICES-->", indices(cabeceras, leyendas, paginas), 1), encoding="utf-8")

    escribir({})
    print(f"HTML: {html}  ({len(cabeceras)} títulos y {len(leyendas)} tablas y figuras en los índices)")
    pdf = SALIDA / "documentacion_tecnica.pdf"
    if not shutil.which("node"):
        print("Sin Node.js ni Playwright: abre el HTML en el navegador e imprime a PDF.")
        return
    try:
        if importlib.util.find_spec("pypdf") is None:
            imprimir(html, pdf, "todo")
            print(f"PDF:  {pdf}  (sin pypdf: índices sin números de página; pip install pypdf)")
            return
        with tempfile.TemporaryDirectory() as tmp:
            cuerpo, primera = Path(tmp) / "cuerpo.pdf", Path(tmp) / "portada.pdf"
            paginas = {}
            for _ in range(3):   # los números no cambian la maquetación: basta con dos pasadas
                imprimir(html, cuerpo, "cuerpo")
                nuevas = paginas_de(cuerpo)
                if nuevas == paginas:
                    break
                paginas = nuevas
                escribir(paginas)
            else:
                print("Aviso: los números de página de los índices no se estabilizan; revísalos.")
            faltan = len(cabeceras) + len(leyendas) - len(paginas)
            if faltan:
                print(f"Aviso: {faltan} entradas de los índices se quedan sin número de página.")
            imprimir(html, primera, "portada")
            from pypdf import PdfReader
            if len(PdfReader(str(primera)).pages) != 1:
                sys.exit("La portada no cabe en una página")
            unir(primera, cuerpo, pdf, version, fecha)
        print(f"PDF:  {pdf}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Sin Playwright: abre el HTML en el navegador e imprime a PDF.")


if __name__ == "__main__":
    main()
