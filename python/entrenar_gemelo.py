"""Entrena, evalúa y exporta los modelos del gemelo digital: balance FAO-56, SINDy y PINN.

Uso (desde la carpeta python/ del kit):
    python entrenar_gemelo.py                 # todo, con la PINN (unos minutos en CPU)
    python entrenar_gemelo.py --sin-pinn      # sin PyTorch, en segundos

Lee ../datos/finca_arnesano_10min.csv y deja:
    modelos/gemelo.json        lo que carga gemelo_servicio.py
    resultados/metricas.csv    error de previsión por sector, modelo y horizonte
    resultados/resumen.md      ecuaciones, parámetros y tablas (para la memoria)
    resultados/*.png           figuras para la memoria y la presentación

Protocolo de evaluación: partición temporal (se entrena con el pasado y se prueba con lo que
viene después, nunca al revés). Desde cada punto de prueba se prevé la humedad a 24 y 72 h con
las entradas observadas (ET0, riego registrado, lluvia) y se compara con lo medido.
"""
import argparse
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from datos import SECTORES, horario, leer_csv, meteo_horaria, tramos
from gemelo import GemeloSector
from modelos import (BalanceFAO, RLSb, SINDySuelo, entrenar_pinn, rmse, simular,
                     simular_ventana, ventanas)

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent

# Sector: entrenamiento (desde, hasta) | prueba (desde, hasta). El sector 3 no entra: su sonda marca 0.
PARTICION = {
    1: ("2025-08-01", "2025-08-25 23:00", "2025-08-26", "2025-09-07 23:00"),
    2: ("2025-08-01", "2025-08-31 23:00", "2025-09-01", "2025-09-27 23:00"),
    4: ("2025-07-20", "2025-08-31 23:00", "2025-09-01", "2025-09-27 23:00"),
    5: ("2025-09-01", "2025-09-04 23:00", "2025-09-05", "2025-09-20 23:00"),
}
# El modelo final se ajusta con todos los datos útiles de cada sector. En agosto el arándano (S5)
# recibe riegos por pulsos que no están en el registro del actuador: solo sirve su secado de septiembre.
DESPLIEGUE = {1: ("2025-07-20", "2025-09-27 23:00"), 2: ("2025-07-20", "2025-09-27 23:00"),
              4: ("2025-07-20", "2025-09-27 23:00"), 5: ("2025-09-01", "2025-09-27 23:00")}
DEMO = ("2025-07-25", "2025-08-31 23:50")            # ventana del botón «Demo: agosto»
HORIZONTES = (24, 72)

# colores por modelo (paleta categórica validada, orden fijo)
COLOR = {"medido": "#0b0b0b", "persistencia": "#8a8984", "FAO-56": "#2a78d6", "SINDy": "#eb6834",
         "PINN": "#1baf7a", "ML": "#eda100", "FAO-56 + RLS": "#e87ba4", "lineal": "#8a8984"}
TINTA2 = "#52514e"


# ============================================================================ previsión y evaluación

def secuencia_b(fao, s, lam=0.98):
    """b que conoce el gemelo al empezar cada hora de un tramo (RLS con las horas anteriores)."""
    from modelos import horas_limpias
    rls = RLSb(fao.b, lam=lam)
    ok = horas_limpias(s)
    th, e, q, p = (s[c].values for c in ("theta", "et0", "litros", "lluvia"))
    bs, ultimo = [], -99
    for i in range(len(s)):
        bs.append(rls.b)
        if q[i] > 0 or (i + 1 < len(s) and not ok[i + 1]):
            ultimo = i                                  # riego o subida sin explicar: no aprender en 3 h
        if i + 1 < len(s) and ok[i + 1] and q[i] == 0 and i - ultimo >= 3:
            phi = -e[i] * max(th[i] - fao.theta_r, 0.0)
            otros = fao.a * q[i] * (1 - th[i] / 100) - fao.k * max(th[i] - fao.cc, 0.0) + fao.c * p[i]
            rls.actualizar(phi, th[i + 1] - th[i] - otros)
    return np.array(bs)


def rasgos_ml(s, i, H, n):
    th = s["theta"].values
    e, q, p = (s[c].values for c in ("et0", "litros", "lluvia"))
    et_next = e[i:i + H].sum()
    return [th[i], th[i] - th[i - 6] if i >= 6 else np.nan, th[i] - th[i - 24] if i >= 24 else np.nan,
            et_next, q[i:i + H].sum(), p[i:i + H].sum(), s.index[i].hour, n, th[i] * et_next / 100]


def entrenar_ml(datos_tr, H):
    from sklearn.ensemble import HistGradientBoostingRegressor
    X, y = [], []
    for n, segs in datos_tr.items():
        for s in segs:
            th = s["theta"].values
            for i in range(0, len(s) - H):
                X.append(rasgos_ml(s, i, H, n))
                y.append(th[i + H] - th[i])
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                      min_samples_leaf=20, categorical_features=[7], random_state=0)
    m.fit(np.array(X), np.array(y))
    return m


def evaluar(n, segs_te, fao, sindy, ml, H, paso=6):
    filas = []
    for s in segs_te:
        bs = secuencia_b(fao, s)
        th = s["theta"].values
        for i in range(0, len(s) - H, paso):
            w = s.iloc[i:i + H + 1]
            real = th[i + H]
            fao_rls = BalanceFAO(fao.cc, fao.a, bs[i], fao.theta_r, fao.k, fao.c)
            pred = {
                "persistencia": th[i],
                "FAO-56": simular_ventana(fao.f, w)[-1],
                "FAO-56 + RLS": simular_ventana(fao_rls.f, w)[-1],
                "SINDy": simular_ventana(sindy.f, w)[-1],
                "ML": th[i] + float(ml.predict(np.array([rasgos_ml(s, i, H, n)]))[0]),
            }
            for mod, v in pred.items():
                filas.append({"sector": n, "horizonte_h": H, "origen": s.index[i], "modelo": mod,
                              "real": real, "previsto": v, "error": v - real})
    return filas


# ============================================================================ PINN: relleno de huecos

def elegir_prevision(met_df, H=24):
    """Modelo con el que prevé cada sector: el de menor RMSE a 24 h en el periodo de prueba,
    entre los que pueden decir cuándo se cruza un umbral (FAO-56 + RLS o SINDy)."""
    claves = {"FAO-56 + RLS": "fao_rls", "SINDy": "sindy"}
    out = {}
    for n, d in met_df[met_df.horizonte_h == H].groupby("sector"):
        r = d.set_index("modelo")["rmse"]
        mejor = min(claves, key=lambda m: r[m])
        out[int(n)] = {"modelo_prevision": claves[mejor],
                       "rmse_prueba_24h": {m: round(float(r[m]), 3) for m in r.index},
                       "habilidad_prueba_24h": round(1 - float(r[mejor]) / float(r["persistencia"]), 3)}
    return out


def experimento_pinn(h5, semillas=(0, 1)):
    """Arándano (S5), secado de septiembre: se esconden 3 días y se reconstruyen."""
    v = h5.loc["2025-09-01 06:00":"2025-09-12 00:00"].copy()
    huecos = [("2025-09-02 12:00", "2025-09-03 12:00"), ("2025-09-05 06:00", "2025-09-06 06:00"),
              ("2025-09-08 00:00", "2025-09-09 00:00")]
    oculto = np.zeros(len(v), bool)
    for a, b in huecos:
        oculto |= (v.index >= a) & (v.index < b)
    medido = v["theta"].notna().values
    obs = medido & ~oculto
    evalm = medido & oculto
    t = np.arange(len(v), dtype=float)
    tc = np.arange(0, len(v) - 1, 1 / 6)
    ec = v["et0"].values[np.floor(tc).astype(int)]

    # referencias: interpolación lineal y modelos calibrados SOLO con lo observado
    v_obs = v.copy()
    v_obs.loc[~obs, "theta"] = np.nan
    lineal = v_obs["theta"].interpolate(limit_area="inside").where(oculto | obs).values
    segs_obs = tramos(v_obs, min_horas=12)
    fao = BalanceFAO(SECTORES[5]["cc"]).ajustar(segs_obs)
    sindy = SINDySuelo().ajustar(segs_obs)

    def rellenar(f):
        out = v_obs["theta"].values.copy()
        i = 0
        while i < len(out):
            if oculto[i] and np.isnan(out[i]) and i > 0:
                j = i
                while j < len(out) and oculto[j] and np.isnan(out[j]):
                    j += 1
                sim = simular(f, out[i - 1], v["et0"].values[i - 1:j - 1], v["litros"].values[i - 1:j - 1],
                              v["lluvia"].values[i - 1:j - 1])
                out[i:j] = sim[1:]
                i = j
            else:
                i += 1
        return out

    res = {"lineal": lineal, "FAO-56": rellenar(fao.f), "SINDy": rellenar(sindy.f)}
    params, perdidas = [], None
    pinn_curvas = []
    for sem in semillas:
        f, par, hist = entrenar_pinn(t[obs], v["theta"].values[obs], tc, ec, iteraciones=3000, semilla=sem)
        pinn_curvas.append(f(t))
        params.append(par)
        perdidas = perdidas or hist
    res["PINN"] = np.mean(pinn_curvas, axis=0)
    real = v["theta"].values
    errores = {k: rmse(c[evalm] - real[evalm]) for k, c in res.items()}
    return {
        "v": v, "oculto": oculto, "obs": obs, "curvas": res, "rmse_huecos": errores,
        "pinn_params": params, "fao_params": fao.parametros(), "sindy": sindy.ecuacion(),
        "horas_ocultas": int(evalm.sum()), "perdidas": perdidas, "huecos": huecos,
    }


# ============================================================================ el gemelo en línea

def repetir_gemelo(df, n, conf, desde, hasta):
    """Pasa el CSV de 10 min por el gemelo de un sector, como lo haría el servicio MQTT."""
    from fao56 import ET0EnVivo
    g = GemeloSector(n, conf)
    calc = ET0EnVivo()
    v = df.loc[desde:hasta]
    salidas = []
    for ts, r in v.iterrows():
        g.meteo(ts, calc(ts.to_pydatetime(), r.temp, r.hr, r.viento, r.radiacion, r.presion), r.lluvia)
        g.riego(ts, r[f"s{n}_litros"])
        h = r[f"s{n}_humedad"]
        if pd.notna(h) and 0 <= h <= 100:
            out = g.lectura(ts.to_pydatetime(), h)
            if out:
                salidas.append(out)
    return pd.DataFrame(salidas)


def contar_alarmas(res, umbral, persistencia=3):
    """Misma regla que Node-RED: |residuo| > umbral, mismo signo, `persistencia` lecturas seguidas;
    se rearma al volver a la banda o al cambiar de signo."""
    alarmas, racha, signo_racha, activa = [], 0, 0, False
    for _, r in res.iterrows():
        if r["pico"]:
            continue
        sg = 1 if r["residuo"] > umbral else (-1 if r["residuo"] < -umbral else 0)
        if sg != 0 and sg == signo_racha:
            racha += 1
        else:
            racha, signo_racha = (1, sg) if sg != 0 else (0, 0)
            activa = False                      # vuelta a la banda o cambio de signo: episodio nuevo
        if racha >= persistencia and not activa:
            alarmas.append((r["ts"], sg))
            activa = True
    return alarmas


def ajustar_umbrales(df, n, c):
    """Umbrales de residuo (10 min y 1 h) del sector n y recuento de avisos en la demo de agosto.
    Escribe en c: umbral_residuo, umbral_residuo_1h, alarmas_demo, alarmas_demo_detalle y avisos_1h_demo."""
    from detectores import umbral_por_presupuesto
    c["umbral_residuo"] = 3.0
    res = repetir_gemelo(df, n, c, *DESPLIEGUE[n])
    r = res.loc[~res.pico, "residuo"]
    # escala robusta (MAD): los picos y los riegos no registrados no inflan el umbral
    sigma = 1.4826 * float(np.median(np.abs(r - r.median())))
    c["umbral_residuo"] = round(max(4 * sigma, 2.0), 2)
    # residuo a 1 h (detector de escalones, ver detectores.py y evaluar_explotacion.py)
    # umbral con presupuesto de avisos: ≤ 1 al día en el periodo de despliegue (detectores.py)
    r1 = res.loc[~res.pico, "residuo_1h"].astype(float).to_numpy()
    dias = (pd.Timestamp(res["ts"].iloc[-1]) - pd.Timestamp(res["ts"].iloc[0])).total_seconds() / 86400
    c["umbral_residuo_1h"], _ = umbral_por_presupuesto(r1, dias)
    demo = repetir_gemelo(df, n, c, *DEMO)
    alarmas = contar_alarmas(demo, c["umbral_residuo"])
    c["alarmas_demo"] = len(alarmas)
    c["alarmas_demo_detalle"] = [f"{ts} {'sube' if sg > 0 else 'baja'}" for ts, sg in alarmas]
    al1h = contar_alarmas(demo.assign(residuo=demo["residuo_1h"].astype(float).fillna(0.0)), c["umbral_residuo_1h"])
    c["avisos_1h_demo"] = len(al1h)
    print(f"  S{n}: umbral residuo {c['umbral_residuo']} pp (1 h: {c['umbral_residuo_1h']}) · alarmas en la demo "
          f"de agosto {len(alarmas)} (avisos de 1 h: {len(al1h)})"
          f" · previsión con {c['modelo_prevision']} (habilidad en prueba {c['habilidad_prueba_24h']})")
    return demo, alarmas


def recalcular_umbrales(df):
    """Con los modelos ya entrenados (modelos/gemelo.json, sin reajustarlos) recalcula los umbrales de residuo
    y los recuentos de la demo. Sirve cuando cambia la regla de aviso o su presupuesto, no el modelo."""
    ruta = AQUI / "modelos" / "gemelo.json"
    salida = json.loads(ruta.read_text(encoding="utf-8"))
    print("Recalculando umbrales de residuo con los modelos de", salida.get("creado"), "…")
    for clave, c in salida["sectores"].items():
        ajustar_umbrales(df, int(clave), c)
    salida["umbrales_recalculados"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Listo: {ruta} (los modelos no cambian; reinicia el servicio para que los cargue)")


# ============================================================================ figuras

def _estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color("#c9c8c3")
    ax.spines["bottom"].set_color("#c9c8c3")
    ax.tick_params(colors=TINTA2, labelsize=9)
    ax.grid(axis="y", color="#ebeae6", lw=0.8)
    ax.set_axisbelow(True)


def figura_prevision(met_df, ruta):
    import matplotlib.pyplot as plt
    modelos = ["persistencia", "FAO-56", "FAO-56 + RLS", "SINDy", "ML"]
    sectores = sorted(met_df["sector"].unique())
    fig, axs = plt.subplots(len(HORIZONTES), len(sectores), figsize=(3.4 * len(sectores), 6.2),
                            facecolor="#fcfcfb")
    for fi, H in enumerate(HORIZONTES):
        for ci, n in enumerate(sectores):
            ax = axs[fi, ci]
            _estilo(ax)
            d = met_df[(met_df.sector == n) & (met_df.horizonte_h == H)].set_index("modelo")["rmse"]
            vals = [d.get(m, np.nan) for m in modelos]
            barras = ax.bar(range(len(modelos)), vals, color=[COLOR[m] for m in modelos], width=0.72,
                            edgecolor="#fcfcfb", linewidth=2)
            ax.set_ylim(0, np.nanmax(vals) * 1.18)
            for b, val in zip(barras, vals):
                ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{val:.1f}", ha="center",
                        va="bottom", fontsize=8, color=TINTA2)
            ax.set_xticks(range(len(modelos)))
            ax.set_xticklabels(["pers.", "FAO", "FAO+\nRLS", "SINDy", "ML"], fontsize=8)
            if fi == 0:
                ax.set_title(f"S{n} · {SECTORES[n]['cultivo']}", fontsize=10, color="#0b0b0b")
            if ci == 0:
                ax.set_ylabel(f"RMSE a {H} h (puntos de humedad)", fontsize=9, color=TINTA2)
    fig.suptitle("Error de previsión en el periodo de prueba (menos es mejor)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def figura_secado(h5, fao, sindy, corte, ruta):
    import matplotlib.pyplot as plt
    v = h5.loc["2025-09-01":"2025-09-20"]
    s = tramos(v, min_horas=12)[0]
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, gridspec_kw={"height_ratios": [3, 1]},
                                  facecolor="#fcfcfb")
    _estilo(ax)
    _estilo(ax2)
    ax.plot(v.index, v["theta"], "o", ms=2.2, color=COLOR["medido"], label="medido (media horaria)")
    for nombre, f in (("FAO-56", fao.f), ("SINDy", sindy.f)):
        sim = simular_ventana(f, s)
        ax.plot(s.index, sim, color=COLOR[nombre], lw=2, label=f"{nombre} (simulado desde el 1-sep)")
    ax.axvline(pd.Timestamp(corte), color=TINTA2, lw=1, ls=":")
    ax.text(pd.Timestamp(corte), 52, "  fin del entrenamiento →\n  todo lo de la derecha es prueba", fontsize=8,
            color=TINTA2, va="top")
    ax.set_ylabel("humedad (%)", fontsize=9, color=TINTA2)
    ax.set_title("Arándano (S5): secado tras el último riego, medido frente a los modelos", fontsize=11,
                 loc="left")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax2.fill_between(v.index, v["et0"], step="mid", color="#c9c8c3")
    ax2.set_ylabel("ET0 (mm/h)", fontsize=9, color=TINTA2)
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def figura_pinn(exp, ruta):
    import matplotlib.pyplot as plt
    v, oc, obs = exp["v"], exp["oculto"], exp["obs"]
    fig, ax = plt.subplots(figsize=(10, 4.4), facecolor="#fcfcfb")
    _estilo(ax)
    for a, b in exp["huecos"]:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#ebeae6", lw=0)
    ax.plot(v.index[obs], v["theta"].values[obs], "o", ms=2.4, color=COLOR["medido"], label="medido (lo que ve la PINN)")
    ax.plot(v.index[oc], v["theta"].values[oc], "o", ms=3, mfc="none", mec=COLOR["medido"], mew=0.8,
            label="medido escondido (para evaluar)")
    ax.plot(v.index, exp["curvas"]["lineal"], color=COLOR["lineal"], lw=1.5, ls="--", label="interpolación lineal")
    ax.plot(v.index, exp["curvas"]["FAO-56"], color=COLOR["FAO-56"], lw=1.5, label="FAO-56 desde el último dato")
    ax.plot(v.index, exp["curvas"]["PINN"], color=COLOR["PINN"], lw=2, label="PINN")
    e = exp["rmse_huecos"]
    ax.set_title(f"Relleno de 3 días sin datos · RMSE en los huecos: PINN {e['PINN']:.2f} · FAO-56 {e['FAO-56']:.2f}"
                 f" · lineal {e['lineal']:.2f} puntos", fontsize=10.5, loc="left")
    ax.set_ylabel("humedad (%)", fontsize=9, color=TINTA2)
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def figura_en_linea(res, umbral, alarmas, n, desde, hasta, ruta):
    import matplotlib.pyplot as plt
    r = res.copy()
    r["ts"] = pd.to_datetime(r["ts"])
    r = r[(r.ts >= desde) & (r.ts <= hasta)]
    fig, axs = plt.subplots(3, 1, figsize=(10, 7), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.4, 1.2]},
                            facecolor="#fcfcfb")
    for ax in axs:
        _estilo(ax)
    axs[0].plot(r.ts, r.medida, "o", ms=1.6, color=COLOR["medido"], label="medido")
    axs[0].plot(r.ts, r.fao, color=COLOR["FAO-56"], lw=1.2, label="previsto por el gemelo (10 min antes)")
    axs[0].set_ylabel("humedad (%)", fontsize=9, color=TINTA2)
    axs[0].legend(frameon=False, fontsize=8, loc="lower left")
    axs[0].set_title(f"El gemelo en línea · S{n} {SECTORES[n]['cultivo']}", fontsize=11, loc="left")
    axs[1].axhspan(-umbral, umbral, color="#ebeae6", lw=0)
    axs[1].plot(r.ts, r.residuo.where(~r.pico), color=TINTA2, lw=0.8)
    for ts, sg in alarmas:
        ts = pd.Timestamp(ts)
        if desde <= ts <= hasta:
            axs[1].plot(ts, sg * umbral * 1.6, marker="v" if sg < 0 else "^", color="#e34948", ms=7)
    axs[1].set_ylabel("residuo (pp)", fontsize=9, color=TINTA2)
    axs[1].set_title(f"residuo = medido − previsto · banda gris ±{umbral:.1f} pp · ▲▼ alarma (3 lecturas seguidas fuera)",
                     fontsize=9, color=TINTA2, loc="left")
    hr = r.horas_hasta_riego.astype(float)
    axs[2].plot(r.ts, hr.fillna(72), color=COLOR["FAO-56"], lw=1)
    axs[2].set_ylabel("horas hasta\nel umbral de riego", fontsize=9, color=TINTA2)
    axs[2].set_title("si no se riega, horas hasta bajar del umbral de inicio de riego (0 = ya está por debajo)",
                     fontsize=9, color=TINTA2, loc="left")
    axs[2].set_ylim(-2, 75)
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


# ============================================================================ principal

def main():
    try:                                   # que una consola de Windows no se caiga con «θ» o «→»
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=str(AQUI.parent / "datos" / "finca_arnesano_10min.csv"))
    ap.add_argument("--sin-pinn", action="store_true", help="no entrena la PINN (no necesita PyTorch)")
    ap.add_argument("--solo-umbrales", action="store_true",
                    help="no reentrena: recalcula los umbrales de residuo y los avisos de la demo con los modelos que hay")
    args = ap.parse_args()
    if args.solo_umbrales:
        print("Leyendo datos…")
        return recalcular_umbrales(leer_csv(args.csv))

    (AQUI / "modelos").mkdir(exist_ok=True)
    out = AQUI / "resultados"
    out.mkdir(exist_ok=True)

    print("Leyendo datos y calculando ET0 FAO-56…")
    df = leer_csv(args.csv)
    met = meteo_horaria(df)
    hor = {n: horario(df, n, met) for n in PARTICION}

    # ---------------------------------------------------------------- 1. evaluación con partición temporal
    print("Ajustando y evaluando (entrenamiento → prueba)…")
    modelos_tr, segs_tr, segs_te = {}, {}, {}
    for n, (a, b, c, d) in PARTICION.items():
        segs_tr[n], segs_te[n] = tramos(hor[n], a, b), tramos(hor[n], c, d)
        fao = BalanceFAO(SECTORES[n]["cc"]).ajustar(segs_tr[n])
        sindy = SINDySuelo().ajustar(segs_tr[n])
        modelos_tr[n] = (fao, sindy)
        print(f"  S{n}: FAO {({k: round(v, 4) for k, v in fao.parametros().items()})}")
        print(f"       SINDy {sindy.ecuacion()}")
    filas = []
    for H in HORIZONTES:
        ml = entrenar_ml(segs_tr, H)
        for n in PARTICION:
            fao, sindy = modelos_tr[n]
            filas += evaluar(n, segs_te[n], fao, sindy, ml, H)
    det = pd.DataFrame(filas)
    met_df = (det.groupby(["sector", "horizonte_h", "modelo"])
                 .agg(rmse=("error", lambda e: rmse(e.values)), mae=("error", lambda e: float(np.mean(np.abs(e)))),
                      n=("error", "size")).reset_index())
    met_df.to_csv(out / "metricas.csv", index=False)
    figura_prevision(met_df, out / "prevision_rmse.png")
    corte5 = pd.Timestamp(PARTICION[5][2])
    figura_secado(hor[5], *modelos_tr[5], corte5, out / "secado_arandano.png")

    # ---------------------------------------------------------------- 2. PINN
    exp = None
    if not args.sin_pinn:
        print("Entrenando la PINN (relleno de huecos e identificación de parámetros)…")
        import torch
        torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
        exp = experimento_pinn(hor[5])
        figura_pinn(exp, out / "pinn_huecos.png")
        print("  RMSE en huecos:", {k: round(v, 2) for k, v in exp["rmse_huecos"].items()})

    # ---------------------------------------------------------------- 3. modelo final y umbral de residuo
    print("Ajustando el modelo final de cada sector y su umbral de residuo…")
    eleccion = elegir_prevision(met_df)
    conf = {}
    for n in PARTICION:
        segs = tramos(hor[n], *DESPLIEGUE[n])
        fao = BalanceFAO(SECTORES[n]["cc"]).ajustar(segs)
        sindy = SINDySuelo().ajustar(segs)
        u = SECTORES[n]
        c = {"cultivo": u["cultivo"],
             "umbrales": {k: u[k] for k in ("pmp", "madp", "cc", "sat", "inicio", "fin")},
             "fao": fao.parametros(), "sindy": sindy.coef, "sindy_ecuacion": sindy.ecuacion(),
             "umbral_residuo": 3.0, "rls_lambda": 0.98, **eleccion[n]}
        demo, alarmas = ajustar_umbrales(df, n, c)
        conf[n] = c
        if n == 4:
            figura_en_linea(demo, c["umbral_residuo"], alarmas, n, pd.Timestamp("2025-07-25"),
                            pd.Timestamp("2025-08-01"), out / "gemelo_en_linea_s4.png")

    salida = {
        "creado": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "datos": Path(args.csv).name,
        "despliegue": {str(n): {"desde": a, "hasta": b} for n, (a, b) in DESPLIEGUE.items()},
        "ecuacion_fao": "dθ/dt = a·q·(1-θ/100) - b·ET0·max(θ-θr,0) - k·max(θ-CC,0) + c·P   [pp/h; q en L/h, ET0 y P en mm/h]",
        "umbrales": {str(n): {k: u[k] for k in ("pmp", "madp", "cc", "sat", "inicio", "fin")} for n, u in SECTORES.items()},
        "sectores": {str(n): c for n, c in conf.items()},
    }
    (AQUI / "modelos" / "gemelo.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    escribir_resumen(out / "resumen.md", met_df, modelos_tr, conf, exp)
    print(f"Listo: {AQUI / 'modelos' / 'gemelo.json'} y {out}")


def escribir_resumen(ruta, met_df, modelos_tr, conf, exp):
    L = ["# Gemelo digital del riego · resultados de los modelos", ""]
    L += ["## Ecuaciones ajustadas con el entrenamiento", "",
          "Balance FAO-56: `dθ/dt = a·q·(1-θ/100) - b·ET0·max(θ-θr,0) - k·max(θ-CC,0) + c·P` (pp/h).", "",
          "| Sector | a (pp/L) | b (1/mm) | θr (%) | k (1/h) | c (pp/mm) | SINDy (θ en escala 0-1) |",
          "|---|---|---|---|---|---|---|"]
    for n, (fao, sindy) in modelos_tr.items():
        p = fao.parametros()
        L.append(f"| S{n} {SECTORES[n]['cultivo']} | {p['a']:.3f} | {p['b']:.4f} | {p['theta_r']:.1f} | "
                 f"{p['k']:.3f} | {p['c']:.3f} | `{sindy.ecuacion()}` |")
    L += ["", "## Error de previsión en el periodo de prueba (RMSE, puntos de humedad)", "",
          "| Sector | Horizonte | Persistencia | FAO-56 | FAO-56 + RLS | SINDy | ML | Ventanas |",
          "|---|---|---|---|---|---|---|---|"]
    for (n, H), d in met_df.groupby(["sector", "horizonte_h"]):
        r = d.set_index("modelo")["rmse"]
        L.append(f"| S{n} | {H} h | {r['persistencia']:.2f} | {r['FAO-56']:.2f} | {r['FAO-56 + RLS']:.2f} | "
                 f"{r['SINDy']:.2f} | {r['ML']:.2f} | {int(d['n'].iloc[0])} |")
    if exp:
        e = exp["rmse_huecos"]
        bs = [p["θ·ET0"] for p in exp["pinn_params"]]
        trs = [p["θ²·ET0"] for p in exp["pinn_params"]]
        L += ["", "## PINN: relleno de huecos e identificación de parámetros (S5, 1-12 de septiembre)", "",
              f"Se esconden 3 días ({exp['horas_ocultas']} horas con dato) y cada método los reconstruye.", "",
              "| Método | RMSE en los huecos |", "|---|---|"]
        for k in ("lineal", "FAO-56", "SINDy", "PINN"):
            L.append(f"| {k} | {e[k]:.2f} |")
        L += ["", f"Física de la PINN: la forma que descubre SINDy, dθ/dt = c1·θ·ET0 + c2·θ²·ET0 (θ en escala 0-1),",
              "con peso λ = 0,1 frente a los datos (con λ = 1 el error en los huecos sube a 1,70).",
              f"Coeficientes que identifica la PINN (media de {len(bs)} semillas): c1 = {np.mean(bs):.3f} ± {np.std(bs):.3f}, "
              f"c2 = {np.mean(trs):.3f} ± {np.std(trs):.3f}.",
              f"SINDy con los mismos datos: `{exp['sindy']}`. Balance FAO-56 lineal: b = {exp['fao_params']['b']:.4f} 1/mm."]
    L += ["", "## Modelo desplegado (modelos/gemelo.json)", "",
          "| Sector | b | θr | Ecuación SINDy | Previsión con | Habilidad en prueba (24 h) | Umbral de residuo (10 min / 1 h) | Alarmas 10 min / avisos 1 h en la demo |",
          "|---|---|---|---|---|---|---|---|"]
    for n, c in conf.items():
        L.append(f"| S{n} | {c['fao']['b']:.4f} | {c['fao']['theta_r']:.1f} | `{c['sindy_ecuacion']}` | "
                 f"{c['modelo_prevision']} | {c['habilidad_prueba_24h']} | {c['umbral_residuo']} / {c['umbral_residuo_1h']} pp | "
                 f"{c['alarmas_demo']} / {c['avisos_1h_demo']} |")
    L += ["", "Habilidad = 1 − RMSE(modelo elegido)/RMSE(persistencia) a 24 h en el periodo de prueba: es el KPI 3",
          "(habilidad_7d) calculado fuera de línea. Por debajo de 0,1 el gemelo no aporta sobre «mañana igual que hoy»."]
    ruta.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
