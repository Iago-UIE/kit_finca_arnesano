#!/usr/bin/env python3
"""PRU-30 · Emula la tabla «Qué hacer en cada sector» de Grafana sobre la grabación de agosto.

Aplica, fila a fila (5472 filas de 10 min), dos reglas a los mismos mensajes:

  v6    la que llevaba el panel hasta el 3-dic-2026: manda el último aviso de sonda o de datos de cada sector;
  v6.1  la actual: el aviso dice cuándo empezó el fallo y los datos dicen si sigue («Sin datos» dura hasta que
        llega una lectura posterior al aviso; «Sonda caída», mientras la sonda siga en 0 %), y un salto que el
        gemelo aún no ha confirmado no decide nada.

y cuenta en cuántas filas la tabla se contradice, con la misma función que usa python/verificar.py.

OJO: esto comprueba la REGLA, no la consulta. La consulta Flux de verdad la valida el analizador oficial
(validar_flux.js, PRU-17) y la ejecuta contra InfluxDB python/verificar.py (PRU-26).

Uso:  node visor/herramientas/grabar.js          (genera visor/herramientas/grabacion.jsonl, 5 s)
      python grafana/pruebas/emular_tabla.py     (termina con error si la regla v6.1 se contradice en alguna fila)
      python grafana/pruebas/emular_tabla.py otra_grabacion.jsonl   (vale también una grabación en vivo)
"""
import collections
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "python"))
from verificar import ACCIONES, ESTADOS, incoherencias    # noqa: E402

SECTORES = ["sector1", "sector2", "sector3", "sector4", "sector5"]
REGLAS = ("v6", "v6.1")
FALLOS = ("sonda_caida", "sonda_recuperada", "sin_datos", "datos_recuperados")


def mensajes(ruta):
    """(topic, mensaje) en el orden en que se publicaron. Vale la grabación sin MQTT y una hecha en vivo."""
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            m = json.loads(linea)
            yield (m[1], m[2]) if isinstance(m[0], (int, float)) else (m[0], m[1])


def minutos(ts):
    """Minutos desde el 1 de enero: basta para restar dos horas del mismo año."""
    mes, dia, h, mi = int(ts[5:7]), int(ts[8:10]), int(ts[11:13]), int(ts[14:16])
    return (([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][mes - 1] + dia) * 24 + h) * 60 + mi


def fila(regla, x):
    """(estado, acción) de un sector, con los mismos pasos que la consulta Flux del panel."""
    cad = 1.0 if x.get("caducado") else 0.0
    clase = x.get("clase")
    horas = x.get("horas", 999.0)
    if regla == "v6":
        f = {"sonda_caida": 1.0, "sin_datos": 2.0}.get(x.get("ultimo_fallo"), 0.0)
        estado = 5.0 if f == 1.0 else 6.0 if f == 2.0 else (clase if clase is not None else 6.0)
        revisar = f > 0 or cad == 1.0 or estado == 6.0
    else:
        callada = x.get("t_sin", 0) > 0 and x.get("t_sin", 0) >= x.get("t_hum", 0)
        caida = x.get("sonda") == "sonda_caida" and x.get("humedad") == 0
        estado = 6.0 if callada else 5.0 if caida else (clase if clase is not None else 6.0)
        if x.get("pico"):
            horas = 999.0
        revisar = callada or caida or cad == 1.0 or estado == 6.0
    accion = 3.0 if revisar else 4.0 if (estado == 0.0 or horas == 0.0) else 1.0 if horas <= 6.0 \
        else 2.0 if estado in (3.0, 4.0) else 0.0
    return estado, accion


def emular(ruta):
    e = {s: {} for s in SECTORES}
    sale = {r: collections.Counter() for r in REGLAS}
    mal = {r: collections.Counter() for r in REGLAS}
    falso = {r: collections.Counter() for r in REGLAS}       # «Sin datos» con una lectura de hace 30 min o menos
    reloj, ultima, n_filas, i = None, {}, 0, 0

    def cerrar_fila():
        nonlocal n_filas
        n_filas += 1
        for r in REGLAS:
            for s in SECTORES:
                x = e[s]
                estado, accion = fila(r, x)
                sale[r][(s, ESTADOS[estado], ACCIONES[accion])] += 1
                if incoherencias({"estado": estado, "accion": accion, "edad": x.get("edad"), "caducado": 1 if x.get("caducado") else 0}):
                    mal[r][s] += 1
                if estado == 6.0 and s in ultima and reloj - ultima[s] <= 30:
                    falso[r][s] += 1

    for topic, p in mensajes(ruta):
        i += 1
        if not isinstance(p, dict):
            continue
        t = topic.split("/")
        if topic == "finca/meteo":                 # empieza una fila nueva: la anterior ya está entera
            if reloj is not None:
                cerrar_fila()
            reloj = minutos(p["ts"])
        elif len(t) == 3 and t[2] == "estado" and t[1] in e:
            e[t[1]].update(humedad=p["humedad"], clase=float(p["clase"]), t_hum=i)
            ultima[t[1]] = minutos(p["ts"])
        elif topic.startswith("finca/gemelo/kpi/") and t[3] in e:
            e[t[3]].update(caducado=bool(p.get("caducado")), edad=p.get("edad_dato_min"))
        elif topic.startswith("finca/gemelo/sector") and "medida" in p and t[2] in e:
            e[t[2]].update(horas=999.0 if p.get("horas_hasta_riego") is None else float(p["horas_hasta_riego"]), pico=bool(p.get("pico")))
        elif topic.startswith("finca/alerta/") and len(t) == 4 and t[3] in e:
            if t[2] in FALLOS:
                e[t[3]]["ultimo_fallo"] = t[2]
            if t[2] in ("sonda_caida", "sonda_recuperada"):
                e[t[3]]["sonda"] = t[2]
            if t[2] == "sin_datos":
                e[t[3]]["t_sin"] = i
    cerrar_fila()
    return n_filas, sale, mal, falso


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else str(KIT / "visor" / "herramientas" / "grabacion.jsonl")
    if not Path(ruta).exists():
        sys.exit(f"No encuentro {ruta}. Genera antes la grabación:  node visor/herramientas/grabar.js")
    n, sale, mal, falso = emular(ruta)

    def pct(v):
        return f"{100 * v / n:5.1f} %"
    print(f"PRU-30 · tabla «Qué hacer» emulada sobre {Path(ruta).name}: {n} filas de 10 min\n")
    print("Filas en las que la tabla se contradice (estado, acción y edad del dato), por sector:")
    print("  sector    regla v6          regla v6.1")
    for s in SECTORES:
        print(f"  {s}   {mal['v6'][s]:5d} ({pct(mal['v6'][s])})   {mal['v6.1'][s]:5d} ({pct(mal['v6.1'][s])})")
    print("\nFilas que dicen «Sin datos» de un sector cuya última lectura tiene 30 min o menos:")
    for s in SECTORES:
        print(f"  {s}   {falso['v6'][s]:5d} ({pct(falso['v6'][s])})   {falso['v6.1'][s]:5d} ({pct(falso['v6.1'][s])})")
    print("\nQué enseña la tabla (porcentaje de las filas), regla v6 → regla v6.1:")
    for k in sorted(set(sale["v6"]) | set(sale["v6.1"])):
        a, b = sale["v6"].get(k, 0), sale["v6.1"].get(k, 0)
        if max(a, b) / n >= 0.0005:
            print(f"  {k[0]} · {k[1]:11s} · {k[2]:43s} {pct(a)} → {pct(b)}")
    total = sum(mal["v6.1"].values()) + sum(falso["v6.1"].values())
    print(f"\nPRU-30: {'la regla v6.1 no se contradice en ninguna fila' if not total else f'la regla v6.1 se contradice en {total} filas'}")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
