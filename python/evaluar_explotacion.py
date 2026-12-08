"""Evalúa la explotación del gemelo (S09-S12): detectores de residuo, KPI y causas de las alarmas.

Uso (desde python/, después de entrenar_gemelo.py):
    python evaluar_explotacion.py

Deja en resultados/:
    detectores.csv / detectores.png   umbral + confirmación (el de Node-RED) frente a EWMA, CUSUM e
                                      Isolation Forest, con el mismo protocolo y en datos no vistos
    causas_alarmas_s4.csv             las alarmas de la demo de S4 y el riego que las precede
    patron_s5.png                     los pulsos de riego del arándano que el registro no apunta (10-16 ago)
    kpis_demo.csv / kpis_demo.png     los 3 KPI hora a hora en la demo de agosto (lo que verá Grafana)
    datos_horarios_sN.csv             las series horarias limpias con las que se calibra (para Excel/Grafana)
    explotacion.md                    tablas y conclusiones para la memoria y la presentación

Protocolo de los detectores (como el laboratorio de anomalías de la S09):
    S4 calabacín  modelo y σ con 20-jul → 10-ago; se evalúa del 11-ago al 27-sep
    S5 arándano   modelo y σ con 1-sep → 27-sep (el desplegado); se evalúa del 25-jul al 31-ago
    Eventos = «agua que nadie ha puesto»: la humedad horaria sube > 1,5 pp sin riego registrado ni
    lluvia (detectores.eventos_agua). Es una etiqueta por regla física, una hipótesis declarada.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import detectores as D
from datos import SECTORES, horario, leer_csv, meteo_horaria, tramos
from entrenar_gemelo import COLOR, TINTA2, _estilo, repetir_gemelo
from gemelo_servicio import Nucleo
from asistente import Registro
from modelos import BalanceFAO

warnings.filterwarnings("ignore")
AQUI = Path(__file__).resolve().parent
DEMO = ("2025-07-25", "2025-08-31 23:50")
PROTOCOLO = {
    4: {"entreno": ("2025-07-20", "2025-08-10 23:59"), "prueba": ("2025-08-11", "2025-09-27 23:59"), "refit": True},
    5: {"entreno": ("2025-09-01", "2025-09-27 23:59"), "prueba": ("2025-07-25", "2025-08-31 23:59"), "refit": False},
}
DETECTORES = ["umbral + confirmación (10 min)", "umbral + confirmación (1 h)", "EWMA", "CUSUM", "Isolation Forest"]


# ============================================================================ el servicio, fuera de línea
class ReglaResiduo:
    """La misma regla que el nodo «Alarma de residuo» de Node-RED (pestaña 4)."""

    def __init__(self, persistencia=3):
        self.p, self.st = persistencia, {}

    def __call__(self, p):
        if p.get("pico"):
            return None
        s = self.st.setdefault(p["sector"], {"racha": 0, "signo": 0, "activa": False})
        u = p.get("umbral_residuo") or 2
        sg = 1 if p["residuo"] > u else (-1 if p["residuo"] < -u else 0)
        if sg != 0 and sg == s["signo"]:
            s["racha"] += 1
        else:
            s["racha"], s["signo"] = (1 if sg else 0), sg
            s["activa"] = False                 # vuelta a la banda o cambio de signo: episodio nuevo
        alerta = None
        if s["racha"] >= self.p and not s["activa"]:
            s["activa"] = True
            sube = sg > 0
            alerta = {"ts": p["ts"], "sector": p["sector"], "humedad": p["medida"],
                      "tipo": "gemelo_sube" if sube else "gemelo_baja", "nivel": "aviso" if sube else "alarma",
                      "mensaje": (f"La humedad {'sube' if sube else 'baja'} más de lo que "
                                  f"{'explica' if sube else 'prevé'} el gemelo ({self.p} lecturas, residuo {p['residuo']:+} pp).")}
        return alerta


def reproducir(df, info, desde, hasta, registro=None, hasta_ts=None):
    """Pasa el CSV por el Núcleo del servicio en el mismo orden que el reproductor de Node-RED
    (meteo; y por sector, riego y después humedad). Devuelve (núcleo, KPI, salidas del gemelo)."""
    nucleo = Nucleo(info, registro=Registro(registro))
    regla = ReglaResiduo()
    kpis, salidas = [], []
    v = df.loc[desde:hasta]
    for ts, r in zip(v.index, v.itertuples(index=False)):
        if hasta_ts is not None and ts > hasta_ts:
            break
        st = ts.strftime("%Y-%m-%d %H:%M:%S")
        rr = r._asdict()
        met = {k: (None if pd.isna(rr[k]) else float(rr[k])) for k in ("temp", "hr", "lluvia", "viento", "radiacion", "presion")}
        for _, p, *_ in nucleo.meteo({"ts": st, **met}):
            kpis.append(p)
        for n in range(1, 6):
            litros = rr[f"s{n}_litros"]
            nucleo.riego(n, {"ts": st, "litros": 0.0 if pd.isna(litros) else float(litros)})
            h = rr[f"s{n}_humedad"]
            if pd.isna(h):
                continue
            for _, p, *_ in nucleo.suelo(n, {"ts": st, "humedad": float(h)}):
                salidas.append(p)
                a = regla(p)
                if a:
                    nucleo.alerta(a)
    return nucleo, pd.DataFrame(kpis), pd.DataFrame(salidas)


# ============================================================================ detectores
def residuos(df, n, conf, desde, hasta):
    res = repetir_gemelo(df, n, conf, desde, hasta)
    res["ts"] = pd.to_datetime(res["ts"])
    res = res[~res["pico"]].reset_index(drop=True)
    q = df[f"s{n}_litros"].reindex(res["ts"]).fillna(0).to_numpy()
    res["litros"] = q
    return res


def experimento_detectores(df, hor, info):
    filas, alarmas_todas = [], {}
    for n, pr in PROTOCOLO.items():
        conf = json.loads(json.dumps(info["sectores"][str(n)]))
        if pr["refit"]:
            fao = BalanceFAO(SECTORES[n]["cc"]).ajustar(tramos(hor[n], *pr["entreno"]))
            conf["fao"] = fao.parametros()
        conf["modelo_prevision"] = "fao_rls"
        tr = residuos(df, n, conf, *pr["entreno"])
        te = residuos(df, n, conf, *pr["prueba"])
        sigma = D.sigma_robusta(tr["residuo"])
        r = te["residuo"].to_numpy(float)
        r1_tr, r1 = (x["residuo_1h"].astype(float).to_numpy() for x in (tr, te))
        dias_tr = (tr["ts"].iloc[-1] - tr["ts"].iloc[0]).total_seconds() / 86400
        u10 = D.umbral_residuo(tr["residuo"])
        u1h, _ = D.umbral_por_presupuesto(r1_tr, dias_tr)            # ≤ 1 aviso al día en entrenamiento
        z_tr, z_te = D.ewma_score(tr["residuo"].to_numpy(float)), D.ewma_score(r)
        k = 0.5 * sigma
        h_cusum = D.p99(D.cusum_score(tr["residuo"].to_numpy(float), k).max(axis=1))
        al_if, u_if = D.isolation_forest(D.rasgos_if(tr), D.rasgos_if(te), r)
        dets = {
            "umbral + confirmación (10 min)": (D.umbral_confirmacion(r, u10), f"±{u10:.2f} pp, 3 lecturas"),
            "umbral + confirmación (1 h)": (D.umbral_confirmacion(r1, u1h), f"±{u1h:.1f} pp, 3 lecturas (≤ 1/día en entreno)"),
            "EWMA": (D.alarmas_por_score(np.abs(z_te), D.p99(np.abs(z_tr)), np.sign(z_te)),
                     f"|z| > {D.p99(np.abs(z_tr)):.2f} pp (p99)"),
            "CUSUM": (D.cusum(r, k, h_cusum), f"k = {k:.2f}, h = {h_cusum:.2f} pp (p99)"),
            "Isolation Forest": (al_if, f"score > {u_if:.3f} (p99)"),
        }
        h = hor[n].loc[pr["prueba"][0]:pr["prueba"][1]]
        eventos = D.eventos_agua(h)
        semanas = (pd.Timestamp(pr["prueba"][1]) - pd.Timestamp(pr["prueba"][0])).days / 7
        for nombre, (al, umbral) in dets.items():
            ats = [(te["ts"].iloc[i], sg) for i, sg in al]
            m = D.emparejar(ats, eventos)
            causas = {}
            for t, sg in ats:
                hh = t.floor("h")
                ventana = hor[n].loc[hh - pd.Timedelta(hours=2):hh]
                c = D.causa_probable(sg, ventana["litros"].tolist(), ventana["lluvia"].fillna(0).tolist())
                causas[c] = causas.get(c, 0) + 1
            filas.append({"sector": n, "detector": nombre, "umbral": umbral, "sigma_pp": round(sigma, 3), **m,
                          "recobrado_%": round(100 * m["detectados"] / m["eventos"]) if m["eventos"] else None,
                          "alarmas_por_semana": round(m["alarmas"] / semanas, 1),
                          "causas": "; ".join(f"{k} {v}" for k, v in sorted(causas.items(), key=lambda x: -x[1]))})
            alarmas_todas[(n, nombre)] = ats
        alarmas_todas[(n, "_eventos")] = eventos
        alarmas_todas[(n, "_serie")] = te
        curva = []                                    # curva de operación de la regla de 1 h (en la prueba)
        for u in np.arange(2.0, 15.01, 0.5):
            m = D.emparejar([(te["ts"].iloc[i], sg) for i, sg in D.umbral_confirmacion(r1, u)], eventos)
            curva.append({"sector": n, "umbral": u, "recobrado": m["detectados"] / m["eventos"] if m["eventos"] else np.nan,
                          "avisos_dia": m["alarmas"] / (semanas * 7)})
        alarmas_todas[(n, "_curva")] = (pd.DataFrame(curva), u1h)
    return pd.DataFrame(filas), alarmas_todas


def figura_detectores(al, n, desde, hasta, ruta):
    import matplotlib.pyplot as plt
    te = al[(n, "_serie")]
    te = te[(te.ts >= desde) & (te.ts <= hasta)]
    ev = [e for e in al[(n, "_eventos")] if desde <= e <= hasta]
    fig, axs = plt.subplots(2, 1, figsize=(11, 5.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.6]},
                            facecolor="#fcfcfb")
    ax = axs[0]
    _estilo(ax)
    for e in ev:
        for a in axs:
            a.axvspan(e, e + pd.Timedelta(hours=1), color="#eda100", alpha=0.25, lw=0)
    ax.plot(te.ts, te.medida, color=COLOR["medido"], lw=1.2, label="humedad medida")
    ax.set_ylabel("humedad (%)", fontsize=9, color=TINTA2)
    ax.set_title(f"S{n} {SECTORES[n]['cultivo']}: bandas = «agua sin registrar» (sube > 1,5 pp/h sin riego ni lluvia)",
                 fontsize=10, loc="left", color="#0b0b0b")
    ax = axs[1]
    _estilo(ax)
    ax.grid(False)
    for k, nombre in enumerate(DETECTORES):
        y = len(DETECTORES) - k
        pts = [(t, sg) for t, sg in al[(n, nombre)] if desde <= t <= hasta]
        for t, sg in pts:
            ax.plot([t], [y], marker="^" if sg > 0 else "v", ms=8, color=COLOR["medido"] if sg > 0 else "#8a8984",
                    mec="#fcfcfb", mew=1.5, ls="none")
    ax.set_ylim(0.4, len(DETECTORES) + 0.6)
    ax.set_yticks([len(DETECTORES) - k for k in range(len(DETECTORES))])
    ax.set_yticklabels([f"{nm} ({sum(1 for t, _ in al[(n, nm)] if desde <= t <= hasta)})" for nm in DETECTORES],
                       fontsize=8.5, color=TINTA2)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("▲ alarma de subida · ▼ alarma de bajada", fontsize=9, color=TINTA2)
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def figura_curva(al, ruta):
    """Curva de operación de la regla de 1 h en la prueba: cuántos eventos caza frente a cuántos avisos da."""
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), facecolor="#fcfcfb")
    for ax, n in zip(axs, (4, 5)):
        _estilo(ax)
        ax.grid(axis="x", color="#ebeae6", lw=0.8)
        c, u = al[(n, "_curva")]
        ax.plot(c.avisos_dia, 100 * c.recobrado, color=COLOR["medido"], lw=1.4, marker="o", ms=4.5, mec="#fcfcfb")
        e = c.iloc[(c.umbral - u).abs().argmin()]
        ax.plot([e.avisos_dia], [100 * e.recobrado], marker="o", ms=11, mfc="none", mec=COLOR["medido"], mew=2)
        # la etiqueta va abajo a la derecha, donde no pasa la curva, unida al punto por una línea fina
        ax.annotate(f"umbral elegido ±{u:.1f} pp\n{100 * e.recobrado:.0f} % de eventos, {e.avisos_dia:.1f} avisos/día",
                    (e.avisos_dia, 100 * e.recobrado), xytext=(0.97, 0.14), textcoords="axes fraction", ha="right",
                    fontsize=8.5, color=TINTA2, arrowprops=dict(arrowstyle="-", color="#8a8984", lw=0.8, shrinkB=8))
        for _, f in c[c.umbral.isin([2.0, 4.0, 8.0, 12.0])].iterrows():
            ax.annotate(f"±{f.umbral:g}", (f.avisos_dia, 100 * f.recobrado), xytext=(4, 5), textcoords="offset points",
                        fontsize=7.5, color=TINTA2)
        ax.axvline(1.0, color="#8a8984", lw=1, ls="--")
        ax.set_xlabel("avisos por día en la prueba", fontsize=9, color=TINTA2)
        ax.set_ylabel("eventos de agua sin registrar detectados (%)", fontsize=9, color=TINTA2)
        ax.set_ylim(0, 105)
        ax.set_title(f"S{n} · {SECTORES[n]['cultivo']}", fontsize=10, loc="left", color="#0b0b0b")
    fig.suptitle("Regla de 1 h: más sensible = más avisos (línea discontinua: presupuesto de 1 aviso al día)",
                 fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


def figura_patron_s5(df, hor, ruta, desde="2025-08-10", hasta="2025-08-16 23:50"):
    """La evidencia del arándano: cada mañana la humedad sube sin que el registro diga que se ha regado."""
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    v = df.loc[desde:hasta]
    h = v["s5_humedad"].where(v["s5_humedad"].between(0, 100))
    ev = [e for e in D.eventos_agua(hor[5].loc[desde:hasta])]
    fig, axs = plt.subplots(2, 1, figsize=(11, 4.6), sharex=True, gridspec_kw={"height_ratios": [3, 1]},
                            facecolor="#fcfcfb")
    for e in ev:
        for a in axs:
            a.axvspan(e, e + pd.Timedelta(hours=1), color="#eda100", alpha=0.3, lw=0)
    ax = axs[0]
    _estilo(ax)
    ax.plot(h.index, h, color=COLOR["medido"], lw=1.0)
    ax.set_ylabel("humedad (%)", fontsize=9, color=TINTA2)
    ax.set_title("S5 arándano, 10-16 ago: bandas = la humedad sube > 1,5 pp/h sin riego registrado ni lluvia",
                 fontsize=10, loc="left", color="#0b0b0b")
    ax = axs[1]
    _estilo(ax)
    ax.bar(v.index, v["s5_litros"].fillna(0), width=0.006, color=COLOR["medido"])
    ax.set_ylabel("litros\nregistrados", fontsize=9, color=TINTA2)
    ax.xaxis.set_major_locator(mdates.DayLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d-ago"))
    fig.tight_layout()
    fig.savefig(ruta, dpi=130)
    plt.close(fig)


# ============================================================================ causas de las alarmas de S4
def causas_s4(df, info):
    filas = []
    q = df["s4_riego_min"].fillna(0)
    for txt in info["sectores"]["4"]["alarmas_demo_detalle"]:
        ts = pd.Timestamp(txt[:19])
        previo = q.loc[ts - pd.Timedelta(hours=6):ts]
        regando = previo[previo > 0]
        if len(regando):
            fin = regando.index[-1] + pd.Timedelta(minutes=10)
            # duración del último riego seguido
            bloque, t = 0, regando.index[-1]
            while t in q.index and q.loc[t] > 0:
                bloque += q.loc[t]
                t -= pd.Timedelta(minutes=10)
            litros = df["s4_litros"].loc[t + pd.Timedelta(minutes=10):regando.index[-1]].sum()
            filas.append({"alarma": str(ts), "signo": txt[20:], "fin_ultimo_riego": str(fin),
                          "min_desde_fin_riego": int((ts - fin).total_seconds() / 60),
                          "duracion_riego_min": int(bloque), "litros_riego": round(float(litros), 1)})
        else:
            filas.append({"alarma": str(ts), "signo": txt[20:], "fin_ultimo_riego": None,
                          "min_desde_fin_riego": None, "duracion_riego_min": 0, "litros_riego": 0.0})
    # referencia: duración típica de los riegos de S4 en la demo
    v = q.loc[DEMO[0]:DEMO[1]]
    bloques, actual = [], 0
    for x in v:
        if x > 0:
            actual += x
        elif actual:
            bloques.append(actual)
            actual = 0
    return pd.DataFrame(filas), float(np.median(bloques)) if bloques else None, len(bloques)


# ============================================================================ KPI
def figura_kpis(k, ruta):
    import matplotlib.pyplot as plt
    k = k.copy()
    k["t"] = pd.to_datetime(k["ts"])
    filas = [("horas_estres_24h", "horas en estrés (24 h)", 6, "aviso ≥ 6 h"),
             ("disponibilidad_24h", "disponibilidad (%)", 90, "aviso < 90 %"),
             ("habilidad_7d", "habilidad del gemelo (7 d)", 0.1, "aviso < 0,1")]
    sectores = [1, 2, 3, 4, 5]
    fig, axs = plt.subplots(3, 5, figsize=(14, 7), sharex=True, facecolor="#fcfcfb")
    for i, (col, etiqueta, umbral, txt) in enumerate(filas):
        for j, n in enumerate(sectores):
            ax = axs[i, j]
            _estilo(ax)
            d = k[k.sector == f"sector{n}"]
            y = d[col].astype(float)
            if col == "habilidad_7d":
                if (y < -2).any():
                    ax.text(0.03, 0.06, f"recortado en −2 (mín. {y.min():.1f}, media {y.mean():.1f})",
                            transform=ax.transAxes, fontsize=7.5, color=TINTA2)
                y = y.clip(lower=-2)
            ax.plot(d.t, y, color=COLOR["medido"], lw=1.1)
            ax.axhline(umbral, color="#8a8984", lw=1, ls="--")
            if i == 0:
                ax.set_title(f"S{n} · {SECTORES[n]['cultivo']}", fontsize=10, color="#0b0b0b")
                ax.set_ylim(-1, 25)
            if i == 1:
                ax.set_ylim(-5, 105)
            if i == 2:
                ax.set_ylim(-2.1, 1.0)
                if d[col].notna().sum() == 0:
                    ax.text(0.5, 0.5, "no se calcula\n(sector sin gemelo\no casi estático)", transform=ax.transAxes,
                            ha="center", va="center", fontsize=8.5, color=TINTA2)
            if j == 0:
                ax.set_ylabel(f"{etiqueta}\n({txt})", fontsize=8.5, color=TINTA2)
            ax.tick_params(axis="x", labelsize=7.5, rotation=30)
    fig.suptitle("Los tres KPI, hora a hora, en la demo de agosto (lo que pinta el panel)", fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    out = AQUI / "resultados"
    out.mkdir(exist_ok=True)
    info = json.loads((AQUI / "modelos" / "gemelo.json").read_text(encoding="utf-8"))
    print("Leyendo datos…")
    df = leer_csv(AQUI.parent / "datos" / "finca_arnesano_10min.csv")
    met = meteo_horaria(df)
    hor = {n: horario(df, n, met) for n in SECTORES}

    print("Exportando las series horarias limpias…")
    for n, h in hor.items():
        h.round(3).to_csv(out / f"datos_horarios_s{n}.csv", index_label="hora")

    print("Detectores de residuo (mismo protocolo, datos no vistos)…")
    det, al = experimento_detectores(df, hor, info)
    det.to_csv(out / "detectores.csv", index=False)
    print(det[["sector", "detector", "eventos", "detectados", "alarmas", "alarmas_con_evento",
               "alarmas_sin_evento", "retardo_mediano_min"]].to_string(index=False))
    figura_detectores(al, 5, pd.Timestamp("2025-08-10"), pd.Timestamp("2025-08-24"), out / "detectores.png")
    figura_curva(al, out / "curva_avisos_1h.png")
    figura_patron_s5(df, hor, out / "patron_s5.png")

    print("Causas de las alarmas de S4 en la demo…")
    cs4, dur_med, n_riegos = causas_s4(df, info)
    cs4.to_csv(out / "causas_alarmas_s4.csv", index=False)
    print(cs4.to_string(index=False), f"\n  riegos de S4 en la demo: {n_riegos}, duración mediana {dur_med} min")

    print("KPI hora a hora en la demo (el servicio, fuera de línea)…")
    nucleo, kpis, salidas = reproducir(df, info, *DEMO)
    kpis.drop(columns=["estado"]).to_csv(out / "kpis_demo.csv", index=False)
    figura_kpis(kpis, out / "kpis_demo.png")
    ultimos = kpis.groupby("sector").tail(1).set_index("sector")
    print(ultimos[["ts", "horas_estres_24h", "disponibilidad_24h", "habilidad_7d", "habilidad_motivo",
                   "pares_7d", "edad_dato_min", "caducado"]].to_string())
    avisos = kpis.assign(**{c: kpis["estado"].map(lambda e, c=c: e[c]) for c in ("horas_estres_24h", "disponibilidad_24h", "habilidad_7d")})
    resumen_kpi = []
    for s, d in avisos.groupby("sector"):
        resumen_kpi.append({"sector": s, "horas": len(d),
                            **{f"% horas en aviso · {c}": round(100 * (d[c] == "aviso").mean())
                               for c in ("horas_estres_24h", "disponibilidad_24h", "habilidad_7d")},
                            "habilidad media": None if d["habilidad_7d"].isna().all() else round(float(kpis.loc[d.index, "habilidad_7d"].mean()), 2),
                            "alertas del gemelo": sum(1 for a in nucleo.historial.alertas if a["sector"] == s)})
    resumen_kpi = pd.DataFrame(resumen_kpi)
    print(resumen_kpi.to_string(index=False))

    L = ["# Explotación del gemelo: detectores, causas de las alarmas y KPI", "",
         "## Detectores de residuo (S09-S10), mismo protocolo y datos no vistos", "",
         "S4: modelo y σ con 20-jul → 10-ago, prueba 11-ago → 27-sep. S5: modelo y σ con septiembre (el desplegado),",
         "prueba 25-jul → 31-ago. Evento = la humedad horaria sube > 1,5 pp sin riego registrado ni lluvia",
         "(etiqueta por regla física: hipótesis declarada). Acierto = alarma de subida entre 1 h antes y 3 h después.", "",
         "| Sector | Detector | Umbral | Eventos | Detectados | Recobrado | Alarmas | Con evento | Sin evento | Alarmas/semana | Retardo mediano | Causas probables de las alarmas |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in det.iterrows():
        L.append(f"| S{r.sector} | {r.detector} | {r.umbral} | {r.eventos} | {r.detectados} | {r['recobrado_%']} % | {r.alarmas} | "
                 f"{r.alarmas_con_evento} | {r.alarmas_sin_evento} | {r.alarmas_por_semana} | "
                 f"{'—' if pd.isna(r.retardo_mediano_min) else str(int(r.retardo_mediano_min)) + ' min'} | {r.causas} |")
    L += ["", "## Alarmas de S4 en la demo y el riego que las precede", "",
          "| Alarma | Signo | Fin del último riego | Minutos desde el fin | Duración del riego | Litros |", "|---|---|---|---|---|---|"]
    for _, r in cs4.iterrows():
        L.append(f"| {r.alarma} | {r.signo} | {r.fin_ultimo_riego or '—'} | {'—' if pd.isna(r.min_desde_fin_riego) else int(r.min_desde_fin_riego)} | "
                 f"{r.duracion_riego_min} min | {r.litros_riego} |")
    L += ["", f"Riegos de S4 en la demo: {n_riegos}, duración mediana {dur_med:g} min.", "",
          "## KPI en la demo de agosto (servicio fuera de línea)", "",
          "| Sector | Horas | % horas en aviso: estrés | % aviso: disponibilidad | % aviso: habilidad | Habilidad media | Alertas del gemelo |",
          "|---|---|---|---|---|---|---|"]
    for _, r in resumen_kpi.iterrows():
        v = r.to_dict()
        L.append(f"| {v['sector']} | {v['horas']} | {v['% horas en aviso · horas_estres_24h']} % | "
                 f"{v['% horas en aviso · disponibilidad_24h']} % | {v['% horas en aviso · habilidad_7d']} % | "
                 f"{v['habilidad media'] if v['habilidad media'] is not None else '—'} | {v['alertas del gemelo']} |")
    L += ["", "Último valor de cada sector:", "", "```", ultimos[["ts", "horas_estres_24h", "disponibilidad_24h",
                                                                 "habilidad_7d", "habilidad_motivo", "edad_dato_min",
                                                                 "caducado"]].to_string(), "```"]
    (out / "explotacion.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Listo: {out / 'explotacion.md'}")


if __name__ == "__main__":
    main()
