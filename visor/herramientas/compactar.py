#!/usr/bin/env python3
"""Convierte la grabación (todas las líneas [topic, payload] que publicarían Node-RED y el gemelo) en el JSON
compacto que lleva dentro el visor: una posición por cada 10 minutos, columnas por dato y sector, y las listas
de KPI y de alertas con la posición en la que llegan.
Uso: python compactar.py [grabacion.jsonl] [datos_visor.json]
     python compactar.py --simulacion        grabacion_simulada.jsonl → datos_visor_simulada.json (finca simulada)"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SIMULACION = len(sys.argv) > 1 and sys.argv[1] == "--simulacion"
if SIMULACION:
    ENTRADA, SALIDA = AQUI / "grabacion_simulada.jsonl", AQUI / "datos_visor_simulada.json"
else:
    ENTRADA = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "grabacion.jsonl"
    SALIDA = Path(sys.argv[2]) if len(sys.argv) > 2 else AQUI / "datos_visor.json"
PASO = timedelta(minutes=10)
FMT = "%Y-%m-%d %H:%M:%S"

UMBRALES = {  # los mismos del nodo «Estado agronómico» (README del dataset)
    1: {"cultivo": "tomate (suelo)", "pmp": 20, "madp": 40, "cc": 60, "sat": 80, "inicio": 40},
    2: {"cultivo": "tomate (suelo)", "pmp": 20, "madp": 40, "cc": 60, "sat": 80, "inicio": 40},
    3: {"cultivo": "tomate (maceta)", "pmp": 30, "madp": 60, "cc": 80, "sat": 90, "inicio": 60},
    4: {"cultivo": "calabacín", "pmp": 40, "madp": 80, "cc": 90, "sat": 95, "inicio": 80},
    5: {"cultivo": "arándano", "pmp": 35, "madp": 70, "cc": 90, "sat": 95, "inicio": 50},
}
ESTADO_KPI = {"ok": 0, "aviso": 1, "sin_dato": 2}
if SIMULACION:      # en la finca simulada el riego empieza en el MADP de cada cultivo (python/finca_simulada.py)
    _sim = json.loads((AQUI.parents[1] / "python" / "modelos" / "gemelo_simulada.json").read_text(encoding="utf-8"))
    for _n, _u in _sim["umbrales"].items():
        UMBRALES[int(_n)]["inicio"] = _u["inicio"]
        UMBRALES[int(_n)]["fin"] = _u["fin"]


def motivo(m):
    """Por qué no hay habilidad: 0 sí la hay · 1 faltan previsiones · 2 el sector apenas cambia · 3 sin gemelo · 4 otro."""
    if not m:
        return 0
    if m.startswith("solo"):
        return 1
    if "apenas cambia" in m:
        return 2
    if "sin gemelo" in m:
        return 3
    return 4


def r1(x):
    return None if x is None else round(float(x), 1)


mensajes = [json.loads(l) for l in ENTRADA.open(encoding="utf-8")]
ts_meteo = [p["ts"] for t, p in mensajes if t == "finca/meteo"]
t0 = datetime.strptime(ts_meteo[0], FMT)
N = len(ts_meteo)
for i, ts in enumerate(ts_meteo):                       # la rejilla tiene que ser continua
    assert datetime.strptime(ts, FMT) == t0 + i * PASO, f"hueco en la rejilla: {ts}"
pos = {ts: i for i, ts in enumerate(ts_meteo)}

meteo = {k: [None] * N for k in ("temp", "hr", "lluvia", "viento", "radiacion", "et0")}
S = {n: {k: [None] * N for k in ("h", "c", "l", "e", "r", "hh", "p24")} for n in range(1, 6)}
kpi = {n: [] for n in range(1, 6)}
alertas = []
pico = {n: [] for n in range(1, 6)}

for t, p in mensajes:
    partes = t.split("/")
    if t == "finca/meteo":
        i = pos[p["ts"]]
        for k in ("temp", "hr", "lluvia", "viento", "radiacion"):
            meteo[k][i] = r1(p.get(k))
    elif len(partes) == 3 and partes[1].startswith("sector"):
        n, i = int(partes[1][6:]), pos[p["ts"]]
        if partes[2] == "suelo" and p.get("humedad") is not None:
            S[n]["h"][i] = r1(p["humedad"])
        elif partes[2] == "riego":
            S[n]["l"][i] = r1(p.get("litros") or 0)
        elif partes[2] == "estado":
            S[n]["c"][i] = p["clase"]
    elif t.startswith("finca/gemelo/sector"):
        n, i = int(p["sector"][6:]), pos[p["ts"]]
        S[n]["e"][i] = r1(p.get("fao"))
        S[n]["r"][i] = r1(p.get("residuo"))
        hh = p.get("horas_hasta_riego")
        S[n]["hh"][i] = -1 if hh is None else r1(hh)       # -1: más de 72 h
        S[n]["p24"][i] = r1(p.get("prevision_24h"))
        if meteo["et0"][i] is None and p.get("et0") is not None:
            meteo["et0"][i] = round(float(p["et0"]), 3)
        if p.get("pico"):
            pico[n].append(i)
    elif t.startswith("finca/gemelo/kpi/"):
        n, i = int(p["sector"][6:]), pos[p["ts"]]
        est = p.get("estado") or {}
        kpi[n].append([i, p.get("horas_estres_24h"), p.get("disponibilidad_24h"), p.get("habilidad_7d"),
                       ESTADO_KPI.get(est.get("horas_estres_24h"), 2), ESTADO_KPI.get(est.get("disponibilidad_24h"), 2),
                       ESTADO_KPI.get(est.get("habilidad_7d"), 2), p.get("edad_dato_min"), 1 if p.get("caducado") else 0,
                       motivo(p.get("habilidad_motivo")), r1(p.get("rmse_gemelo_7d")), r1(p.get("rmse_persistencia_7d"))])
    elif t.startswith("finca/alerta/"):
        s = p.get("sector", "todos")
        alertas.append([pos[p["ts"]], 0 if s == "todos" else int(s[6:]), p["tipo"], p["nivel"], p["mensaje"]])

datos = {
    "fuente": "Demo de agosto reproducida con el código del kit: funciones de Node-RED (flujo_finca_arnesano.json) "
              "y Núcleo del gemelo (gemelo_servicio.py, modelos/gemelo.json).",
    "t0": ts_meteo[0], "paso_min": 10, "n": N,
} if not SIMULACION else {
    "origen": "simulacion",
    "fuente": "SIMULACIÓN, no son datos de la finca: finca simulada con riego automático (python/finca_simulada.py) "
              "reproducida con el código del kit: funciones de Node-RED y Núcleo del gemelo (modelos/gemelo_simulada.json).",
    "t0": ts_meteo[0], "paso_min": 10, "n": N,
}
datos = {
    **datos,
    "umbrales": UMBRALES, "meteo": meteo, "sectores": S, "pico": pico, "kpi": kpi, "alertas": alertas,
}
SALIDA.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{N} pasos desde {ts_meteo[0]} · {len(alertas)} alertas · KPI {sum(map(len, kpi.values()))} · "
      f"{SALIDA.stat().st_size / 1e6:.2f} MB → {SALIDA}")
