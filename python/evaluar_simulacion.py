#!/usr/bin/env python3
"""Cómo se porta el gemelo en la finca simulada con riego automático. NO son datos de la finca.

Lee la grabación de la finca simulada hecha con el código del kit (el flujo de Node-RED y el servicio del gemelo,
sin MQTT), que se genera con:

    node visor/herramientas/grabar.js --simulacion        → visor/herramientas/grabacion_simulada.jsonl

y resume por sector: el residuo (medida − gemelo), los avisos que saltan, la recalibración de b, los tres KPI y
el error de «horas hasta el umbral de riego» frente a cuándo bajó de verdad la humedad (simulada) de ese umbral.

Sirve para dos cosas: comprobar que el gemelo de la finca simulada acierta (tiene que acertar: la planta simulada
usa la misma ecuación) y enseñar los KPI con un riego que sí funciona. No valida el gemelo contra la finca real.

Uso
    python evaluar_simulacion.py                  escribe resultados/gemelo_en_simulacion.{md,csv}
    python evaluar_simulacion.py --carpeta X      lo mismo, en la carpeta X
    python evaluar_simulacion.py --comprobar      no escribe nada: comprueba la grabación y sale con 1 si algo no cuadra
                                                  (un aviso «regar» por riego y ninguno más, residuo bajo su umbral,
                                                  ningún pico y el KPI de estrés sin avisos después del primer día)
"""
import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
GRABACION = AQUI.parent / "visor" / "herramientas" / "grabacion_simulada.jsonl"
FMT = "%Y-%m-%d %H:%M:%S"


def hora(ts):
    return datetime.strptime(ts, FMT)


def percentil(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, max(0, round(q / 100 * (len(v) - 1))))] if v else None


def leer(ruta):
    """Devuelve, por sector, las salidas del gemelo y los KPI; y los avisos por tipo."""
    gemelo, kpi, avisos = defaultdict(list), defaultdict(list), Counter()
    filas = 0
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            topic, p = json.loads(linea)
            t = topic.split("/")
            if topic == "finca/meteo":
                filas += 1
            elif t[1] == "alerta":
                avisos[t[2]] += 1
            elif t[1] == "gemelo" and t[2] == "kpi":
                kpi[int(t[3][-1])].append(p)
            elif t[1] == "gemelo" and t[2].startswith("sector"):
                gemelo[int(t[2][-1])].append(p)
    return filas, gemelo, kpi, avisos


def horas_hasta_el_umbral(G):
    """Error de «horas_hasta_riego»: lo que dijo el gemelo menos lo que tardó la humedad en bajar del umbral.
    Solo cuenta las lecturas con la humedad en el umbral o por encima y con un cruce posterior a 72 h o menos."""
    cruces, anterior = [], None
    for g in G:
        bajo = g["medida"] < g["umbral_riego"]
        if bajo and anterior is False:
            cruces.append(hora(g["ts"]))
        anterior = bajo
    errores, i = [], 0
    for g in G:
        if g.get("horas_hasta_riego") is None or g["medida"] < g["umbral_riego"]:
            continue
        t = hora(g["ts"])
        while i < len(cruces) and cruces[i] <= t:
            i += 1
        if i == len(cruces):
            break
        real = (cruces[i] - t).total_seconds() / 3600
        if real <= 72:
            errores.append(g["horas_hasta_riego"] - real)
    return errores


def resumir(ruta=GRABACION):
    filas, gemelo, kpi, avisos = leer(ruta)
    sectores = {}
    for n in sorted(gemelo):
        G, K = gemelo[n], kpi[n]
        res = [g["residuo"] for g in G if g.get("residuo") is not None]
        res1h = [abs(g["residuo_1h"]) for g in G if g.get("residuo_1h") is not None]
        b = [g["b"] for g in G if g.get("b") is not None]
        hab = [k["habilidad_7d"] for k in K if k.get("habilidad_7d") is not None]
        tras_dia1 = K[24:]
        err = horas_hasta_el_umbral(G)
        ultimo = K[-1] if K else {}
        sectores[n] = {
            "cultivo": G[0].get("cultivo"),
            "lecturas": len(G),
            "residuo_rms_pp": round(math.sqrt(sum(x * x for x in res) / len(res)), 3),
            "residuo_max_abs_pp": round(max(abs(x) for x in res), 2),
            "residuo_1h_max_abs_pp": round(max(res1h), 2),
            "umbral_residuo_pp": G[0].get("umbral_residuo"),
            "umbral_residuo_1h_pp": G[0].get("umbral_residuo_1h"),
            "picos": sum(1 for g in G if g.get("pico")),
            "b_inicial": b[0], "b_min": min(b), "b_max": max(b),
            "kpi": len(K),
            "kpi_con_habilidad": len(hab),
            "habilidad_7d_mediana": round(statistics.median(hab), 2) if hab else None,
            "habilidad_7d_min": round(min(hab), 2) if hab else None,
            "habilidad_7d_final": ultimo.get("habilidad_7d"),
            "rmse_gemelo_7d_final_pp": ultimo.get("rmse_gemelo_7d"),
            "rmse_persistencia_7d_final_pp": ultimo.get("rmse_persistencia_7d"),
            "horas_estres_24h_max_tras_el_primer_dia": max((k["horas_estres_24h"] for k in tras_dia1), default=None),
            "horas_con_kpi_de_estres_en_aviso": sum(1 for k in tras_dia1 if (k.get("estado") or {}).get("horas_estres_24h") == "aviso"),
            "disponibilidad_24h_min": min((k["disponibilidad_24h"] for k in K), default=None),
            "horas_con_habilidad_en_aviso": sum(1 for k in K if (k.get("estado") or {}).get("habilidad_7d") == "aviso"),
            "estado_final": ultimo.get("estado"),
            "prevision_del_umbral_n": len(err),
            "prevision_del_umbral_error_mediano_h": round(statistics.median(err), 2) if err else None,
            "prevision_del_umbral_error_abs_mediano_h": round(statistics.median(abs(e) for e in err), 2) if err else None,
            "prevision_del_umbral_error_abs_p90_h": round(percentil([abs(e) for e in err], 90), 2) if err else None,
        }
    return {"origen": "simulacion", "aviso": "NO son datos de la finca: finca simulada con riego automático (finca_simulada.py)",
            "grabacion": str(Path(ruta).name), "filas": filas, "avisos": dict(sorted(avisos.items())),
            "avisos_total": sum(avisos.values()), "sectores": sectores}


def comprobar(R, resumen=None):
    """Lo que tiene que cumplir la grabación de la finca simulada. Devuelve la lista de lo que no cuadra."""
    resumen = resumen or json.loads((AQUI / "resultados" / "simulacion_riego.json").read_text(encoding="utf-8"))
    riegos = sum(s["simulada"]["riegos"] for s in resumen["sectores"].values())
    filas = resumen["ventana"]["filas"]
    fallos = []
    if R["filas"] != filas:
        fallos.append(f"la grabación tiene {R['filas']} filas y la finca simulada {filas}")
    otros = {k: v for k, v in R["avisos"].items() if k != "regar"}
    if otros:
        fallos.append(f"saltan avisos que no son «regar»: {otros}")
    if R["avisos"].get("regar", 0) != riegos:
        fallos.append(f"{R['avisos'].get('regar', 0)} avisos «regar» para {riegos} riegos")
    if sorted(R["sectores"]) != [1, 2, 3, 4, 5]:
        fallos.append(f"sectores con gemelo: {sorted(R['sectores'])}")
    for n, s in R["sectores"].items():
        if s["residuo_max_abs_pp"] >= s["umbral_residuo_pp"]:
            fallos.append(f"S{n}: residuo máximo {s['residuo_max_abs_pp']} pp, por encima del umbral ({s['umbral_residuo_pp']} pp)")
        if s["residuo_1h_max_abs_pp"] >= s["umbral_residuo_1h_pp"]:
            fallos.append(f"S{n}: residuo a 1 h máximo {s['residuo_1h_max_abs_pp']} pp, por encima del umbral ({s['umbral_residuo_1h_pp']} pp)")
        if s["picos"]:
            fallos.append(f"S{n}: {s['picos']} picos")
        if s["horas_con_kpi_de_estres_en_aviso"]:
            fallos.append(f"S{n}: el KPI de horas de estrés avisa {s['horas_con_kpi_de_estres_en_aviso']} h después del primer día")
        if s["disponibilidad_24h_min"] is None or s["disponibilidad_24h_min"] < 100:
            fallos.append(f"S{n}: disponibilidad mínima {s['disponibilidad_24h_min']} %")
    return fallos


def f(x, d=2):
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def informe(R):
    S = R["sectores"]
    otros = {k: v for k, v in R["avisos"].items() if k != "regar"}
    L = ["# El gemelo en la finca simulada con riego automático", "",
         "> **No son datos de la finca.** Es la grabación de la finca simulada (`python/finca_simulada.py`) pasada por el",
         "> flujo de Node-RED y el servicio del gemelo del kit, sin MQTT (`node visor/herramientas/grabar.js --simulacion`).",
         "> El gemelo acierta porque la planta simulada usa su misma ecuación: esto comprueba que la cadena hace lo que",
         "> debe, **no valida el gemelo contra la finca real**.", "",
         f"Filas reproducidas: {R['filas']}. Avisos: {R['avisos_total']} en total; «regar»: {R['avisos'].get('regar', 0)}; "
         + ("ningún otro." if not otros else "otros: " + ", ".join(f"{k} ({v})" for k, v in otros.items()) + "."), "",
         "## Residuo (medida − gemelo) y recalibración", "",
         "| Sector | Lecturas | Residuo RMS | Residuo máximo | Umbral | Residuo a 1 h máximo | Umbral a 1 h | Picos | b al empezar | b mínimo y máximo |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for n, s in S.items():
        L.append(f"| S{n} · {s['cultivo']} | {s['lecturas']} | {f(s['residuo_rms_pp'])} pp | {f(s['residuo_max_abs_pp'])} pp | {f(s['umbral_residuo_pp'], 0)} pp | "
                 f"{f(s['residuo_1h_max_abs_pp'])} pp | {f(s['umbral_residuo_1h_pp'], 0)} pp | {s['picos']} | {f(s['b_inicial'], 4)} | {f(s['b_min'], 4)} – {f(s['b_max'], 4)} |")
    L += ["", "## Los tres KPI", "",
          "| Sector | Horas de estrés en 24 h: máximo tras el primer día | Horas con ese KPI en aviso | Disponibilidad mínima | Habilidad a 7 días: mediana | mínima | al final | Horas con la habilidad en aviso | RMSE del gemelo y de la persistencia al final |",
          "|---|---|---|---|---|---|---|---|---|"]
    for n, s in S.items():
        L.append(f"| S{n} | {s['horas_estres_24h_max_tras_el_primer_dia']} h | {s['horas_con_kpi_de_estres_en_aviso']} | {f(s['disponibilidad_24h_min'], 0)} % | "
                 f"{f(s['habilidad_7d_mediana'])} | {f(s['habilidad_7d_min'])} | {f(s['habilidad_7d_final'])} | {s['horas_con_habilidad_en_aviso']} | "
                 f"{f(s['rmse_gemelo_7d_final_pp'])} y {f(s['rmse_persistencia_7d_final_pp'])} pp |")
    L += ["", "## «Horas hasta el umbral de riego»: lo previsto menos lo que pasó", "",
          "Cada lectura con la humedad en el umbral o por encima se compara con el momento en que la humedad simulada bajó de él.",
          "", "| Sector | Previsiones comparadas | Error mediano | Error absoluto mediano | Error absoluto, percentil 90 |", "|---|---|---|---|---|"]
    for n, s in S.items():
        L.append(f"| S{n} | {s['prevision_del_umbral_n']} | {f(s['prevision_del_umbral_error_mediano_h'], 1)} h | "
                 f"{f(s['prevision_del_umbral_error_abs_mediano_h'], 1)} h | {f(s['prevision_del_umbral_error_abs_p90_h'], 1)} h |")
    L += ["", "Un error negativo quiere decir que el gemelo avisa antes de tiempo (lado seguro para el cultivo).", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--grabacion", default=str(GRABACION))
    ap.add_argument("--carpeta", help="deja los ficheros en esta carpeta en vez de en resultados/")
    ap.add_argument("--comprobar", action="store_true", help="no escribe nada: comprueba la grabación y sale con 1 si algo no cuadra")
    a = ap.parse_args()
    if not Path(a.grabacion).is_file():
        raise SystemExit(f"No está {a.grabacion}. Se genera con:  node visor/herramientas/grabar.js --simulacion")
    R = resumir(a.grabacion)
    if a.comprobar:
        fallos = comprobar(R)
        for x in fallos:
            print(" ✘", x)
        print(f"PRU-33: finca simulada por el flujo y el servicio del kit: {R['filas']} filas, {R['avisos_total']} avisos "
              f"(«regar»: {R['avisos'].get('regar', 0)}) → " + ("correcto" if not fallos else f"{len(fallos)} cosas no cuadran"))
        raise SystemExit(1 if fallos else 0)
    destino = Path(a.carpeta) if a.carpeta else AQUI / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "gemelo_en_simulacion.md").write_text(informe(R), encoding="utf-8")
    columnas = [k for k in next(iter(R["sectores"].values())) if k != "estado_final"]
    with open(destino / "gemelo_en_simulacion.csv", "w", newline="", encoding="utf-8") as fich:
        w = csv.writer(fich, lineterminator="\n")
        w.writerow(["sector"] + columnas)
        for n, s in R["sectores"].items():
            w.writerow([n] + [s[c] for c in columnas])
    print(informe(R))
    return R


if __name__ == "__main__":
    main()
