#!/usr/bin/env python3
"""Dibuja docs/figuras/arquitectura.svg (figura 3.1): la arquitectura por capas del gemelo.

    python docs/herramientas/figura_arquitectura.py

Se genera con un guion para que los textos y las cajas se puedan cambiar sin descolocar el dibujo.
"""
from html import escape
from pathlib import Path

SALIDA = Path(__file__).resolve().parents[1] / "figuras" / "arquitectura.svg"
TINTA, GRIS, AZUL, NARANJA = "#15211B", "#46524B", "#2B6CB0", "#B86A2E"
X0, ANCHO = 168, 834            # zona de las cajas

# (título de la capa, subtítulo, color de fondo, alto, [cajas]); cada caja es una lista de líneas (la primera, en negrita)
CAPAS = [
    ("Activo", "la finca y el tiempo", "#F4EFE2", 92, [
        ["5 sectores", "sondas SUT y SNPK", "válvulas AIRR"],
        ["Invernadero", "clima interior y exterior", "STI, SUI, STE y SUE"],
        ["Tiempo", "Open-Meteo (ERA5)", "en las coordenadas"],
        ["Registro de 2025", "CSV de 10 min", "33 259 filas"]]),
    ("Conector", "uno por sistema externo", "#F6F4EE", 70, [
        ["Reproductor del CSV (Node-RED, pestaña 1): publica cada fila como si midieran los sensores",
         "Es la única pieza que conoce el origen. Con la plataforma real del ensayo solo cambiaría esta"]]),
    ("Comunicación", "bus de mensajes", "#EEF4FA", 70, [
        ["Mosquitto 2 · MQTT en el puerto 1883 y WebSocket en el 9001 · temas finca/#",
         "QoS 0 en las lecturas · QoS 1 en avisos y órdenes · estado retenido y testamento del gemelo"]]),
    ("Plataforma de datos", "Node-RED e InfluxDB", "#F6F4EE", 92, [
        ["Lago de datos", "cada lectura en bruto", "con su hora de origen"],
        ["Validación", "lo imposible, a cuarentena", "con su motivo y su valor"],
        ["Sombra digital", "estado agronómico", "de cada sector"],
        ["InfluxDB 2.7", "bucket finca", "13 medidas"]]),
    ("Modelos y analítica", "Python y Node-RED", "#EEF4FA", 110, [
        ["Servicio del gemelo", "ET0 FAO-56 · balance + RLS", "SINDy · previsión a 24 h", "residuo a 10 min y a 1 h"],
        ["Reglas y vigilante", "regar · peligro · riego sin", "efecto · sonda · sin datos", "red caída"],
        ["KPI y frescura", "estrés · disponibilidad", "habilidad del gemelo", "edad de cada dato"],
        ["Fuera de línea", "entrenar y validar", "SINDy, PINN y ML", "→ gemelo.json"]]),
    ("Servicios", "lo que recibe el usuario", "#F6F4EE", 92, [
        ["Avisos", "MQTT con QoS 1", "y averías por correo"],
        ["Grafana", "vista de decisión", "y panel técnico"],
        ["Maqueta 3D", "three.js · glTF", "en directo"],
        ["Asistente", "traduce la pregunta", "nunca actúa"],
        ["Escenarios", "«¿y si no riego?»", "sin tocar la finca"]]),
    ("Usuarios", "quién decide", "#F4EFE2", 70, [
        ["U1 · Responsable de riego", "decide cuándo regar"],
        ["U2 · Técnico", "repara sondas, goteros y red"],
        ["U3 · Analista del gemelo", "revalida los modelos"],
        ["U4 · Dirección", "decide en qué invertir"]]),
]


def main():
    partes, y = [], 14
    centros = []
    for titulo, sub, fondo, alto, cajas in CAPAS:
        partes.append(f'<rect x="14" y="{y}" width="1000" height="{alto}" rx="12" fill="{fondo}" stroke="#DCD6C9"/>')
        def partir(texto, ancho):                # parte un texto en líneas de «ancho» caracteres como mucho
            linea, lineas = "", []
            for p in texto.split():
                if len(linea) + len(p) + 1 > ancho and linea:
                    lineas.append(linea)
                    linea = p
                else:
                    linea = (linea + " " + p).strip()
            return lineas + [linea]
        ty = y + 30
        for l in partir(titulo, 13):
            partes.append(f'<text x="28" y="{ty}" font-size="16" font-weight="700" fill="{TINTA}">{escape(l)}</text>')
            ty += 19
        for i, l in enumerate(partir(sub, 19)):
            partes.append(f'<text x="28" y="{ty + 1 + 17 * i}" font-size="13.5" fill="{GRIS}">{escape(l)}</text>')
        n, hueco = len(cajas), 10
        w = (ANCHO - hueco * (n - 1)) / n
        h = alto - 24
        for i, caja in enumerate(cajas):
            x = X0 + i * (w + hueco)
            partes.append(f'<rect x="{x:.0f}" y="{y + 12}" width="{w:.0f}" height="{h}" rx="8" fill="#FFFFFF" stroke="#CFC8B8"/>')
            alto_texto = 18 * len(caja)
            base = y + 12 + (h - alto_texto) / 2 + 14
            for j, l in enumerate(caja):
                negrita = j == 0
                partes.append(f'<text x="{x + 12:.0f}" y="{base + 18 * j:.0f}" font-size="{14.5 if negrita else 13.5}" '
                              f'font-weight="{700 if negrita else 400}" fill="{TINTA if negrita else GRIS}">{escape(l)}</text>')
        centros.append((y, alto))
        y += alto + 16
    for (ya, ha), (yb, _) in zip(centros, centros[1:]):      # flechas de una capa a la siguiente
        partes.append(f'<path d="M585 {ya + ha + 1}V{yb - 2}" stroke="{AZUL}" stroke-width="2.4" marker-end="url(#fa)"/>')
    # lazo de retorno: de los usuarios al activo, con una persona en medio
    y_u, h_u = centros[-1]
    y_a, h_a = centros[0]
    partes.append(f'<path d="M1014 {y_u + h_u / 2}H1040V{y_a + h_a / 2}H1018" fill="none" stroke="{NARANJA}" stroke-width="2.4" '
                  f'stroke-dasharray="7 5" marker-end="url(#fr)"/>')
    partes.append(f'<text x="14" y="{y + 8}" font-size="14" fill="{NARANJA}" font-weight="700">Lazo de retorno (línea discontinua): '
                  f'el gemelo recomienda y una persona programa el riego. No hay orden automática a las válvulas.</text>')
    alto_total = y + 22
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 {alto_total}" font-family="Inter, 'Segoe UI', Arial, sans-serif" role="img" aria-labelledby="t d">
  <title id="t">Arquitectura por capas del gemelo del riego</title>
  <desc id="d">Siete capas de arriba abajo: activo (finca, invernadero, tiempo y registro de 2025), conector (reproductor del CSV), comunicación (Mosquitto), plataforma de datos (lago, validación, sombra digital e InfluxDB), modelos y analítica (servicio del gemelo, reglas, KPI y entrenamiento fuera de línea), servicios (avisos por MQTT y, las averías, por correo; Grafana, maqueta 3D, asistente y escenarios) y usuarios. El lazo de retorno vuelve de los usuarios al activo a través de una persona.</desc>
  <defs>
    <marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{AZUL}"/></marker>
    <marker id="fr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{NARANJA}"/></marker>
  </defs>
  <rect width="1060" height="{alto_total}" fill="#FFFFFF"/>
  {chr(10).join("  " + p for p in partes).strip()}
</svg>
'''
    SALIDA.write_text(svg, encoding="utf-8")
    print(f"{SALIDA} ({alto_total} px de alto)")


if __name__ == "__main__":
    main()
