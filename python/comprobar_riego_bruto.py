#!/usr/bin/env python3
"""¿De dónde sale el agua que el gemelo ve entrar y el registro de riego no trae?

El CSV del kit sale de la capa procesada del dataset, y esa capa descarta los riegos de menos de 15 minutos
(README del dataset, §5.1, «noise filtering»). Este guion lee la capa EN BRUTO (raw_actuators.csv: el estado de
cada válvula, minuto a minuto) y la compara con el registro procesado, con los saltos de humedad y con los
avisos de residuo del gemelo en la demo de agosto.

    python comprobar_riego_bruto.py --bruto "<dataset>/01_raw_data/raw_irrigation_actuators/raw_actuators.csv"
    python comprobar_riego_bruto.py          (sin el dataset: usa resultados/riego_bruto_10min.csv, ya calculado)

Escribe resultados/riego_bruto.md, resultados/riego_bruto_s5.png y resultados/riego_bruto_10min.csv.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
KIT = AQUI.parent
RES = AQUI / "resultados"
D0, D1 = pd.Timestamp("2025-07-25"), pd.Timestamp("2025-09-01")
CAUDAL = {1: 1.1, 2: 1.1, 3: 1.1, 4: 1.1, 5: 0.4}          # L/min nominales (README del dataset)
CULTIVO = {1: "tomate", 2: "tomate", 3: "tomate (maceta)", 4: "calabacín", 5: "arándano"}
DIA = "2025-08-13"                                           # el día de la figura (el mismo con el que abre la maqueta)


def leer_bruto(ruta, rejilla):
    """Minutos de válvula abierta en cada tramo de 10 min (la plataforma da un registro por minuto y válvula).
    Solo cuentan los registros observados físicamente (is_raw = True), que son los que el dataset da por fiables."""
    a = pd.read_csv(ruta, usecols=["time", "fk_iot_node", "is_raw", "open"], parse_dates=["time"])
    a = a[(a.time >= D0) & (a.time < D1) & a.fk_iot_node.str.startswith("AIRR") & (a.open == 1) & a.is_raw]
    rachas = {}
    out = pd.DataFrame(index=rejilla)
    for n in range(1, 6):
        v = a[a.fk_iot_node == f"AIRR0000{n}"].sort_values("time")
        out[f"s{n}_bruto_min"] = v.groupby(v.time.dt.floor("10min")).size().reindex(rejilla, fill_value=0).clip(upper=10)
        if len(v):                                           # rachas: minutos consecutivos con la válvula abierta
            corte = (v.time.diff() != pd.Timedelta(minutes=1)).cumsum()
            g = v.groupby(corte).time.agg(["first", "size"])
            rachas[n] = {"rachas": int(len(g)), "mediana_min": float(g["size"].median()), "de_menos_de_15_min": int((g["size"] < 15).sum()),
                         "por_dia": round(len(g) / 38, 1)}
        else:
            rachas[n] = {"rachas": 0, "mediana_min": None, "de_menos_de_15_min": 0, "por_dia": 0.0}
    out.index.name = "ts"
    return out, rachas


def avisos_de_la_demo():
    d = json.loads((KIT / "visor" / "herramientas" / "datos_visor.json").read_text(encoding="utf-8"))
    t0 = pd.Timestamp(d["t0"])
    return [(tipo, int(sector), t0 + pd.Timedelta(minutes=10 * paso)) for paso, sector, tipo, *_ in d["alertas"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bruto", help="raw_actuators.csv de la capa en bruto del dataset (140 MB)")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    c = pd.read_csv(KIT / "datos" / "finca_arnesano_10min.csv", parse_dates=["ts"]).set_index("ts")
    c = c[(c.index >= D0) & (c.index < D1)]
    guardado = RES / "riego_bruto_10min.csv"
    rachas_json = RES / "riego_bruto_rachas.json"
    if a.bruto:
        bruto, rachas = leer_bruto(a.bruto, c.index)
        bruto.to_csv(guardado)
        rachas_json.write_text(json.dumps(rachas, ensure_ascii=False, indent=1), encoding="utf-8")
    elif guardado.exists():
        bruto = pd.read_csv(guardado, parse_dates=["ts"]).set_index("ts")
        rachas = {int(k): v for k, v in json.loads(rachas_json.read_text(encoding="utf-8")).items()}
    else:
        sys.exit("Falta --bruto <raw_actuators.csv> (no hay resultados/riego_bruto_10min.csv ya calculado)")
    avisos = avisos_de_la_demo()
    de_dia = (c.index.hour >= 6) & (c.index.hour < 18)

    L = ["# El riego que el registro procesado no trae (comprobación con la telemetría en bruto)", "",
         "Demo de agosto (25-jul → 31-ago-2025). «Registro» es la capa procesada del dataset, la que usa el CSV del kit:",
         "al reconstruir los riegos descarta los de menos de 15 minutos (README del dataset, §5.1). «Bruto» es la telemetría",
         "de cada válvula minuto a minuto (`raw_actuators.csv`), contando solo los registros observados físicamente",
         "(`is_raw = True`). Los litros son minutos × caudal nominal: no hay caudalímetro.", "",
         "## Minutos de válvula abierta: bruto frente a registro", "",
         "| Sector | Riegos en bruto | Duración mediana | De menos de 15 min | Por día | Minutos en bruto | Minutos en el registro | Falta en el registro | Litros en bruto (nominal) | Litros en el registro |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    R = {}
    for n in range(1, 6):
        b, g = bruto[f"s{n}_bruto_min"], c[f"s{n}_riego_min"].fillna(0)
        mb, mg = int(b.sum()), float(g.sum())
        falta = f"{100 * (1 - mg / mb):.0f} %" if mb > 0 and mg < mb else ("—" if mb == 0 else "0 %")
        k = rachas[n]
        mediana = "—" if k["mediana_min"] is None else "%.0f min" % k["mediana_min"]
        litros_reg = c["s%d_litros" % n].sum()
        L.append(f"| S{n} {CULTIVO[n]} | {k['rachas']} | {mediana} | {k['de_menos_de_15_min']} | {k['por_dia']} | {mb} | {mg:.0f} | "
                 f"{falta} | {mb * CAUDAL[n]:.0f} | {litros_reg:.0f} |")
        R[n] = {"min_bruto": mb, "min_registro": mg}
    L += ["", "S1, S2 y S3 no tienen ninguna apertura en la demo: su último riego en bruto es de mediados de julio.", ""]

    L += ["## ¿Explican esos riegos los saltos de humedad?", "",
          "Salto = la humedad sube 6 puntos o más de una lectura de 10 min a la siguiente. Cada salto se asigna a la primera",
          "causa que se cumple, por este orden. «Al azar» es la fracción de los tramos del día (06-18 h, cuando se riega) en",
          "los que la válvula del sector está abierta en ese tramo o en el anterior: lo que coincidiría por casualidad.", "",
          "| Sector | Saltos | Entre las 06 y las 18 h | Válvula del sector abierta en ese tramo | …o en el tramo anterior | Suma | Al azar (de día) | Solo la válvula del otro sector | Ninguna apertura en bruto | Con riego en el registro | Correlación riego-subida: bruto / registro |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in (4, 5):
        b, g, h = bruto[f"s{n}_bruto_min"], c[f"s{n}_riego_min"].fillna(0), c[f"s{n}_humedad"]
        otro = bruto[f"s{9 - n}_bruto_min"]
        dh = h.diff()
        saltos = dh[dh >= 6].index
        dia_s = int(((saltos.hour >= 6) & (saltos.hour < 18)).sum())
        antes = saltos - pd.Timedelta(minutes=10)
        mismo = (b.reindex(saltos) > 0).to_numpy()
        previo = (b.reindex(antes).fillna(0) > 0).to_numpy() & ~mismo
        vecino = ((otro.reindex(saltos) > 0).to_numpy() | (otro.reindex(antes).fillna(0) > 0).to_numpy()) & ~mismo & ~previo
        nada = ~mismo & ~previo & ~vecino
        con_g = int(((g.reindex(saltos) > 0).to_numpy() | (g.reindex(antes).fillna(0) > 0).to_numpy()).sum())
        azar = float(((b > 0) | (b.shift(1, fill_value=0) > 0))[de_dia].mean())
        N = len(saltos)
        L.append(f"| S{n} {CULTIVO[n]} | {N} | {dia_s} ({100 * dia_s / N:.0f} %) | {mismo.sum()} ({100 * mismo.sum() / N:.0f} %) | {previo.sum()} | "
                 f"{mismo.sum() + previo.sum()} ({100 * (mismo.sum() + previo.sum()) / N:.0f} %) | {100 * azar:.0f} % | {vecino.sum()} | "
                 f"{nada.sum()} ({100 * nada.sum() / N:.0f} %) | {con_g} ({100 * con_g / N:.0f} %) | {b.corr(dh):.2f} / {g.corr(dh):.2f} |")
        R[n].update({"saltos": N, "saltos_de_dia": dia_s, "saltos_con_bruto": int(mismo.sum() + previo.sum()), "saltos_mismo_tramo": int(mismo.sum()),
                     "saltos_sin_apertura": int(nada.sum()), "saltos_con_registro": con_g, "azar_dia": azar})
    L += ["", "## Avisos del gemelo «sube más de lo previsto en 1 h» frente al bruto", "",
          "Para cada aviso se mira la hora anterior (la ventana del residuo a 1 h): ¿hubo al menos 2 minutos de válvula",
          "abierta en bruto que el registro no trae? La columna «al azar» es la misma cuenta en un tramo cualquiera del día:",
          "con unos 15 pulsos diarios casi cualquier hora del día tiene alguno, así que esta tabla confirma la causa de los",
          "avisos, pero no mide su precisión.", "",
          "| Sector | Avisos de subida a 1 h | Con riego en bruto que el registro no trae | Al azar (de día) | Con riego en el registro | Sin ninguna apertura en bruto en la hora anterior | Días con aviso / días con riego sin registrar |",
          "|---|---|---|---|---|---|---|"]
    for n in (4, 5):
        b, g = bruto[f"s{n}_bruto_min"], c[f"s{n}_riego_min"].fillna(0)
        b1h, g1h = b.rolling(6, min_periods=1).sum(), g.rolling(6, min_periods=1).sum()
        falta = (b1h - g1h) >= 2
        ts = [t for tipo, s, t in avisos if tipo == "gemelo_sube_1h" and s == n and t in b.index]
        con = sum(bool(falta.loc[t]) for t in ts)
        con_reg = sum(bool(g1h.loc[t] > 0) for t in ts)
        sin = [t for t in ts if b1h.loc[t] == 0]
        dias_aviso = len({t.date() for t in ts})
        sin_reg = (b - g).clip(lower=0)
        dias_riego = int((sin_reg.groupby(sin_reg.index.date).sum() >= 2).sum())
        L.append(f"| S{n} {CULTIVO[n]} | {len(ts)} | {con} ({100 * con / max(len(ts), 1):.0f} %) | {100 * float(falta[de_dia].mean()):.0f} % | "
                 f"{con_reg} | {len(sin)} | {dias_aviso} / {dias_riego} |")
        R[n].update({"avisos_sube_1h": len(ts), "con_riego_sin_registrar": con, "sin_apertura": len(sin), "dias_aviso": dias_aviso, "dias_riego_sin_registrar": dias_riego,
                     "avisos_sin_apertura": [str(t) for t in sin]})
    L += ["", "## Qué se concluye", "",
          f"1. **El agua «que nadie ha apuntado» sí está apuntada, pero en la capa en bruto.** En el arándano (S5) la válvula se abre "
          f"{rachas[5]['rachas']} veces en la demo (unas {rachas[5]['por_dia']:.0f} al día, {rachas[5]['mediana_min']:.0f} min de mediana); "
          f"{rachas[5]['de_menos_de_15_min']} duran menos de 15 min, y el procesado del dataset descarta como ruido los riegos de menos de 15 min. "
          f"Al registro le falta el "
          f"{100 * (1 - R[5]['min_registro'] / R[5]['min_bruto']):.0f} % de los minutos de riego de S5 y el "
          f"{100 * (1 - R[4]['min_registro'] / R[4]['min_bruto']):.0f} % de los de S4.",
          f"2. **La mayoría de los saltos de humedad son esos riegos.** En S5, {R[5]['saltos_de_dia']} de {R[5]['saltos']} saltos caen entre las 06 "
          f"y las 18 h, el horario en el que la válvula se abre; {R[5]['saltos_con_bruto']} ({100 * R[5]['saltos_con_bruto'] / R[5]['saltos']:.0f} %) "
          f"llegan con la válvula abierta en ese tramo de 10 min o en el anterior (al azar coincidiría el {100 * R[5]['azar_dia']:.0f} %) y el registro "
          f"solo explica {R[5]['saltos_con_registro']}. Quedan {R[5]['saltos_sin_apertura']} sin ninguna apertura tampoco en bruto: unos son el rebote "
          "de una lectura suelta baja y otros tienen la forma de un pulso que no consta en ningún registro.",
          "3. **El residuo del gemelo señaló un fallo real del dato**, no una fuga ni una sonda rota: el modelo esperaba que la humedad "
          "bajase porque no le constaba riego, y subía.",
          "4. **El siguiente paso no es un caudalímetro, es usar la telemetría en bruto.** Reconstruir el riego de S4 y S5 sin el filtro de "
          "15 minutos y volver a calibrar: entonces el gemelo podría aprender cuánto sube la humedad con cada riego. El caudalímetro sigue "
          "haciendo falta para saber los litros reales (aquí son minutos × caudal nominal).", ""]
    (RES / "riego_bruto.md").write_text("\n".join(L), encoding="utf-8")
    (RES / "riego_bruto_resumen.json").write_text(json.dumps({f"S{k}": v for k, v in R.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    figura(c, bruto, avisos, RES / "riego_bruto_s5.png")
    print("\n".join(L))


def figura(c, bruto, avisos, ruta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    TINTA, TINTA2, AZUL, NARANJA, FONDO = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834", "#fcfcfb"
    d0, d1 = pd.Timestamp(DIA + " 04:00"), pd.Timestamp(DIA + " 20:00")
    v = pd.DataFrame({"h": c["s5_humedad"], "bruto": bruto["s5_bruto_min"], "reg": c["s5_riego_min"].fillna(0)}).loc[d0:d1]
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 5.4), sharex=True, gridspec_kw={"height_ratios": [3, 2]}, facecolor=FONDO)
    for a in (ax, ax2):
        a.set_facecolor(FONDO)
        for lado in ("top", "right"):
            a.spines[lado].set_visible(False)
        a.spines["left"].set_color("#c9c8c3")
        a.spines["bottom"].set_color("#c9c8c3")
        a.tick_params(colors=TINTA2, labelsize=9)
        a.grid(axis="y", color="#ebeae6", lw=0.8)
        a.set_axisbelow(True)
    ax.plot(v.index, v.h, color=TINTA, lw=1.6, marker="o", ms=2.8)
    ax.set_ylabel("humedad de la sonda (%)", fontsize=9, color=TINTA2)
    ts = [t for tipo, s, t in avisos if tipo == "gemelo_sube_1h" and s == 5 and d0 <= t <= d1]
    for t in ts:
        ax.plot([t], [v.h.max() + 4], marker="v", ms=9, color=NARANJA, mec=FONDO, mew=1.5, ls="none")
    if ts:
        ax.annotate("aviso del gemelo: sube más\nde lo previsto en 1 h", (ts[0], v.h.max() + 4), xytext=(10, -2), textcoords="offset points",
                    fontsize=8.5, color=TINTA2, va="center")
    ax.set_ylim(top=v.h.max() + 9)
    ax.set_title(f"Arándano (S5), {pd.Timestamp(DIA).strftime('%d-%m-%Y')}: la humedad salta cada vez que se abre la válvula, "
                 "pero el registro de riego no lo trae", fontsize=10.5, loc="left", color=TINTA)
    ancho = pd.Timedelta(minutes=4)
    ax2.bar(v.index - ancho / 2, v.bruto, width=ancho, color=AZUL, label="telemetría en bruto de la válvula (AIRR00005)", align="center")
    ax2.bar(v.index + ancho / 2, v.reg, width=ancho, color=NARANJA, label="registro procesado (el que usa el gemelo)", align="center")
    ax2.set_ylabel("min de válvula abierta\nen cada tramo de 10 min", fontsize=9, color=TINTA2)
    ax2.set_ylim(0, 10.5)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper right", ncols=2)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax2.xaxis.set_major_locator(mdates.HourLocator(interval=2))
    ax2.text(0, -0.32, f"Ese día: {int(v.bruto.sum())} min de riego en bruto y {int(v.reg.sum())} min en el registro. "
             "Fuente: dataset de Arnesano (capas en bruto y procesada) y avisos de la demo del kit.", transform=ax2.transAxes, fontsize=8.5, color=TINTA2)
    fig.tight_layout()
    fig.savefig(ruta, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    main()
