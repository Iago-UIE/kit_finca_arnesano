#!/usr/bin/env python3
"""Finca simulada con riego automático: «¿y si se hubiera regado al entrar en estrés?».

NO son datos de la finca. Es un escenario ficticio, calculado, para enseñar el lazo cerrado que la finca
real no tiene: con el mismo tiempo de agosto de 2025 (temperatura, humedad del aire, viento, radiación y
lluvia del dataset), un suelo simulado y un controlador que abre la válvula de cada sector cuando la sonda
(simulada) entra en estrés y la cierra al llegar a la franja óptima.

Qué sale de dónde
  · El tiempo, los umbrales de cada cultivo y el caudal de cada válvula: del dataset (README, §3 y §5.1).
  · El coeficiente de cultivo Kc: FAO-56, tabla 12 (tomate 1,15 · calabacín 0,95 · bayas en arbusto 1,05).
  · El agua útil de la zona de raíces y la superficie regada: SUPUESTOS (ver PARAMETROS). La superficie se
    ha elegido para que el agua que gastan el calabacín y el arándano simulados sea del orden de la que
    gastaron de verdad en agosto según la telemetría en bruto (62 y 35 L/día).
  · La ecuación: el mismo balance hídrico del kit (modelos.py), con los coeficientes deducidos de lo anterior.
        dθ/dt = a·q·(1 − θ/100) − b·ET0·max(θ − θr, 0) − k·max(θ − CC, 0) + c·P        [pp/h]

El controlador («riego automático»)
  · Abre cuando la sonda lleva 3 lecturas seguidas (30 min) por debajo del umbral de riego: la misma
    condición con la que Node-RED recomienda «regar». Abre en la lectura siguiente a ese aviso.
  · Cierra al llegar al objetivo (tres cuartos de la franja óptima), y dosifica el último tramo con el
    modelo para no pasarse.
  · Enclavamientos: sin lectura válida no riega, y tiene un tope de minutos al día.
  · Se enciende a las 07:00 del primer día. Hasta entonces la finca simulada está como la real: en estrés y sin regar.

Uso
    python finca_simulada.py                 escribe datos/finca_simulada_riego_auto.csv,
                                             modelos/gemelo_simulada.json y resultados/simulacion_riego.{md,json}
    python finca_simulada.py --carpeta X     lo mismo, pero deja los cuatro ficheros en la carpeta X
    python finca_simulada.py --sensibilidad  no toca lo anterior: repite la simulación con otra agua útil y otra
                                             superficie y escribe resultados/simulacion_sensibilidad.{md,csv}

Es determinista: con la misma semilla sale el mismo fichero.
"""
import argparse
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from datos import SECTORES
from fao56 import ET0EnVivo
from version import VERSION

AQUI = Path(__file__).resolve().parent
KIT = AQUI.parent
CSV_REAL = KIT / "datos" / "finca_arnesano_10min.csv"
DESDE, HASTA = "2025-07-25 06:00:00", "2025-09-01 00:00:00"          # la ventana de «Demo: agosto», desde el amanecer
ENCENDIDO = "2025-07-25 07:00:00"                                     # hasta esa hora la finca está como en el registro: sin regar
SEMILLA = 20250725
PASO_H = 1.0 / 6.0                                                    # 10 minutos
ECUACION = "dθ/dt = a·q·(1-θ/100) - b·ET0·max(θ-θr,0) - k·max(θ-CC,0) + c·P   [pp/h; q en L/h, ET0 y P en mm/h]"

# ----------------------------------------------------------------------------------------------------------
# Parámetros de cada sector simulado. «fuente» dice de dónde sale cada número.
#   kc             coeficiente de cultivo a media temporada (FAO-56, tabla 12)
#   agua_util_mm   agua útil de la zona de raíces mojada, TAW (FAO-56, ec. 82): SUPUESTO
#                  · suelo: 0,15 m³/m³ de agua útil (franco, FAO-56 tabla 19: 0,13-0,18) × 0,5 m de raíces
#                    con goteo × la mitad del suelo mojado ≈ 40 mm
#                  · maceta o sustrato: mucho menos volumen por planta (12 y 20 mm)
#   area_m2        superficie que riega la válvula: SUPUESTO, ajustado al agua real de agosto (S4 y S5)
#   lluvia         si le llega la lluvia. En los datos reales solo el arándano responde a la lluvia
#   humedad_inicial  None = la lectura real del 25-jul a las 00:00 (así arranca como la finca real)
# ----------------------------------------------------------------------------------------------------------
EFICIENCIA = 0.90          # goteo: fracción del agua que llega a la zona de raíces (SUPUESTO habitual)
DRENAJE_K = 0.5            # 1/h: por encima de capacidad de campo el exceso se va en un par de horas (SUPUESTO)
LLUVIA_EFECTIVA = 0.8      # fracción de la lluvia que entra en el suelo (SUPUESTO)
PARAMETROS = {
    1: dict(kc=1.15, agua_util_mm=40.0, area_m2=9.0, lluvia=False, humedad_inicial=None, fase=0.0),
    2: dict(kc=1.15, agua_util_mm=45.0, area_m2=8.0, lluvia=False, humedad_inicial=None, fase=1.3),
    3: dict(kc=1.15, agua_util_mm=12.0, area_m2=8.0, lluvia=False, humedad_inicial=52.0, fase=2.1),
    4: dict(kc=0.95, agua_util_mm=40.0, area_m2=12.0, lluvia=False, humedad_inicial=None, fase=3.4),
    5: dict(kc=1.05, agua_util_mm=20.0, area_m2=6.5, lluvia=True, humedad_inicial=None, fase=4.2),
}
# Umbrales de riego de la finca simulada: se riega al entrar en estrés (MADP) y se para a tres cuartos de la
# franja óptima. En el dataset el arándano tiene 50/60, por debajo de su MADP (70): con esos, pasaría el día
# en «Estrés» sin que nadie regara, que es justo lo que pasa en los datos reales.
FRACCION_OBJETIVO = 0.75
CONFIRMACION = 3           # lecturas seguidas por debajo del umbral antes de abrir (la regla «regar» de Node-RED)
TOPE_MIN_DIA = 480         # enclavamiento: como mucho 8 h de válvula abierta al día por sector
EDAD_MAX_LECTURAS = 3      # enclavamiento: sin lectura válida en 30 min no se riega (dato caducado)
RUIDO_SONDA = 0.15         # pp: desviación típica del ruido de la sonda simulada
RUIDO_SUELO = 0.03         # pp por paso: lo que el modelo no explica
VAIVEN_DEMANDA = 0.12      # la demanda real del cultivo sube y baja un 12 % (ciclo de 11 días)


def umbrales(n):
    """Umbrales del sector en la finca simulada (los del dataset, con el riego en MADP → objetivo)."""
    u = SECTORES[n]
    objetivo = u["madp"] + FRACCION_OBJETIVO * (u["cc"] - u["madp"])
    return {"pmp": u["pmp"], "madp": u["madp"], "cc": u["cc"], "sat": u["sat"], "inicio": u["madp"], "fin": objetivo}


def coeficientes(n):
    """Coeficientes de la ecuación del kit deducidos de Kc, agua útil, superficie y caudal.

    S  = (CC − PMP) / agua útil      puntos de sonda por cada mm de agua en la zona de raíces
    En el centro de la franja de trabajo (θref, entre el umbral de riego y el objetivo):
       b·ET0·(θref − PMP) = S·Kc·ET0            → la evapotranspiración del cultivo sin estrés (FAO-56, ETc = Kc·ET0)
       a·q·(1 − θref/100) = S·eficiencia·q/área → los mm que deja el riego (litros / superficie)
    """
    u, p = umbrales(n), PARAMETROS[n]
    s = (u["cc"] - u["pmp"]) / p["agua_util_mm"]
    ref = (u["inicio"] + u["fin"]) / 2
    return {
        "a": s * EFICIENCIA / p["area_m2"] / (1 - ref / 100),
        "b": s * p["kc"] / (ref - u["pmp"]),
        "theta_r": float(u["pmp"]),
        "k": DRENAJE_K,
        "c": s * LLUVIA_EFECTIVA if p["lluvia"] else 0.0,
        "cc": float(u["cc"]),
        "pp_por_mm": s, "theta_ref": ref,
    }


def tasa(c, theta, et0, q, lluvia, b=None):
    """dθ/dt en pp/h con la ecuación del kit (q en L/h, ET0 y lluvia en mm/h)."""
    b = c["b"] if b is None else b
    return (c["a"] * q * (1 - theta / 100) - b * et0 * max(theta - c["theta_r"], 0.0)
            - c["k"] * max(theta - c["cc"], 0.0) + c["c"] * lluvia)


class Controlador:
    """Riego automático de un sector: decide los minutos de válvula del tramo siguiente con la última lectura."""

    def __init__(self, n, encendido=None):
        self.n = n
        self.encendido = None if encendido is None else str(encendido)     # antes de esa hora mira, pero no riega
        self.u, self.c = umbrales(n), coeficientes(n)
        self.caudal = SECTORES[n]["caudal"]                # L/min
        self.abierta = False
        self.debajo = 0                                    # lecturas seguidas por debajo del umbral
        self.sin_lectura = 0
        self.dia, self.min_hoy = None, 0
        self.topes, self.dia_del_tope = 0, None             # días en los que ha saltado el tope

    def decidir(self, ts, lectura):
        """Minutos (0-10) que estará abierta la válvula en los 10 minutos siguientes."""
        dia = str(ts)[:10]
        if dia != self.dia:
            self.dia, self.min_hoy = dia, 0
        if lectura is None or not 0 <= lectura <= 100:      # enclavamiento: sin dato válido no se riega
            self.sin_lectura += 1
            if self.sin_lectura >= EDAD_MAX_LECTURAS:       # 30 min a ciegas: se da el riego por terminado
                self.abierta, self.debajo = False, 0
            return 0
        self.sin_lectura = 0
        if not self.abierta:
            self.debajo = self.debajo + 1 if lectura < self.u["inicio"] else 0
            if self.encendido is not None and str(ts) < self.encendido:
                return 0                                   # el riego automático aún no está encendido
            if self.debajo >= CONFIRMACION:
                self.abierta, self.debajo = True, 0
        if not self.abierta:
            return 0
        falta = self.u["fin"] - lectura
        if falta <= 0:
            self.abierta = False
            return 0
        # dosis: los minutos que hacen falta para llegar al objetivo, según el modelo
        sube_por_min = self.c["a"] * self.caudal * (1 - lectura / 100)       # pp por minuto de válvula
        minutos = min(10, max(1, math.ceil(falta / sube_por_min)))
        if minutos < 10:
            self.abierta = False                           # con esta dosis llega: es el último tramo
        return self._minutos(minutos)

    def _minutos(self, m):
        queda = max(TOPE_MIN_DIA - self.min_hoy, 0)         # enclavamiento: tope de minutos al día
        if m > queda:
            if self.dia_del_tope != self.dia:               # se cuenta una vez por día
                self.dia_del_tope, self.topes = self.dia, self.topes + 1
            m, self.abierta = queda, False
        self.min_hoy += m
        return m


def simular(real, desde=DESDE, hasta=HASTA, semilla=SEMILLA, encendido=ENCENDIDO):
    """Devuelve (tabla con las mismas columnas que el CSV de la finca, detalle por paso)."""
    v = real.loc[(real.index >= desde) & (real.index < hasta)].copy()
    rng = np.random.default_rng(semilla)
    et0_vivo = ET0EnVivo()
    et0 = np.array([et0_vivo(ts.to_pydatetime(), f.temp, f.hr, f.viento, f.radiacion, f.presion)
                    for ts, f in v[["temp", "hr", "viento", "radiacion", "presion"]].iterrows()])
    lluvia = v["lluvia"].fillna(0.0).to_numpy()
    dias = (v.index - v.index[0]).total_seconds().to_numpy() / 86400.0
    sim = v.copy()
    detalle = {"et0": et0}
    for n in range(1, 6):
        c, p, u = coeficientes(n), PARAMETROS[n], umbrales(n)
        caudal = SECTORES[n]["caudal"]
        h_real = v[f"s{n}_humedad"]
        validas = h_real[h_real.between(0.0001, 100)]
        theta = p["humedad_inicial"] if p["humedad_inicial"] is not None else float(validas.iloc[0])
        ctl = Controlador(n, encendido)
        lecturas, minutos, verdad = np.empty(len(v)), np.zeros(len(v), dtype=int), np.empty(len(v))
        proximo = 0                                        # minutos de válvula del tramo que acaba en esta fila
        for i, ts in enumerate(v.index):
            m = proximo
            q = m * caudal * 6.0                           # L/h medios del tramo (como lo ve el gemelo: litros × 6)
            b = c["b"] * (1 + VAIVEN_DEMANDA * math.sin(2 * math.pi * dias[i] / 11.0 + p["fase"]))
            if i > 0:                                      # la primera fila es el estado inicial
                theta += PASO_H * tasa(c, theta, et0[i], q, lluvia[i], b) + rng.normal(0, RUIDO_SUELO)
                theta = min(max(theta, 0.0), 100.0)
            else:
                m = 0
            lectura = round(min(max(theta + rng.normal(0, RUIDO_SONDA), 0.0), 100.0), 1)
            verdad[i], lecturas[i], minutos[i] = theta, lectura, m
            proximo = ctl.decidir(ts, lectura)
        sim[f"s{n}_humedad"] = lecturas
        sim[f"s{n}_riego_min"] = minutos
        sim[f"s{n}_litros"] = np.round(minutos * caudal, 2)
        if n == 3:                                         # la sonda real del S3 está muerta: sin EC ni pH que copiar
            sim[["s3_ec", "s3_ph"]] = np.nan
        detalle[n] = {"verdad": verdad, "topes": ctl.topes, "inicial": lecturas[0]}
    return sim, detalle


# ------------------------------------------------------------------------------------------ resumen
def clases(h, u):
    """Clase agronómica de cada lectura, como el nodo «Estado agronómico» de Node-RED."""
    return np.select([h < u["pmp"], h < u["madp"], h < u["cc"], h < u["sat"]], [0, 1, 2, 3], default=4)


def rachas(minutos):
    """Riegos: tramos seguidos con la válvula abierta. Devuelve la lista de minutos de cada uno."""
    lista, actual = [], 0
    for m in minutos:
        if m > 0:
            actual += int(m)
        elif actual:
            lista.append(actual)
            actual = 0
    if actual:
        lista.append(actual)
    return lista


def resumir(real, sim, detalle, desde=DESDE, hasta=HASTA, encendido=ENCENDIDO):
    """Compara la finca simulada con el registro real en la misma ventana."""
    v = real.loc[(real.index >= desde) & (real.index < hasta)]
    dias = len(v) / 144.0
    bruto = None
    ruta = AQUI / "resultados" / "riego_bruto_10min.csv"
    if ruta.exists():
        bruto = pd.read_csv(ruta, parse_dates=["ts"]).set_index("ts").reindex(v.index).fillna(0)
    nombres = ["peligro", "estres", "optimo", "exceso", "saturacion"]
    res = {"generado_con": {"numpy": np.__version__, "pandas": pd.__version__, "semilla": SEMILLA},
           "ventana": {"desde": desde, "hasta": hasta, "dias": round(dias, 1), "filas": int(len(v)), "riego_automatico_desde": encendido},
           "et0_mm_dia": round(float(detalle["et0"].sum() / 6 / dias), 2), "sectores": {}}
    for n in range(1, 6):
        u_real, u_sim = SECTORES[n], umbrales(n)
        hr = v[f"s{n}_humedad"]
        hr = hr[hr.between(0, 100)]
        hs = sim[f"s{n}_humedad"]
        cr, cs = clases(hr.to_numpy(), u_real), clases(hs.to_numpy(), u_sim)
        r = rachas(sim[f"s{n}_riego_min"].to_numpy())
        desde_encendido = hs[hs.index >= encendido].iloc[:144]
        fuera = np.flatnonzero(clases(desde_encendido.to_numpy(), u_sim) >= 2)
        estres_luego = (cs[144:] <= 1)
        # el episodio de estrés más largo después del primer día (en minutos)
        mas_largo, actual = 0, 0
        for e in estres_luego:
            actual = actual + 1 if e else 0
            mas_largo = max(mas_largo, actual)
        c = coeficientes(n)
        res["sectores"][str(n)] = {
            "cultivo": u_real["cultivo"],
            "real": {
                "lecturas_validas_pct": round(100 * len(hr) / len(v), 1),
                **{f"pct_{k}": round(100 * float((cr == i).mean()), 1) if len(cr) else None for i, k in enumerate(nombres)},
                "riego_registrado_min": int(v[f"s{n}_riego_min"].sum()),
                "riego_registrado_l": round(float(v[f"s{n}_litros"].sum()), 0),
                "riego_bruto_min": None if bruto is None else int(bruto[f"s{n}_bruto_min"].sum()),
                "riego_bruto_l_dia": None if bruto is None else round(float(bruto[f"s{n}_bruto_min"].sum()) * u_real["caudal"] / dias, 1),
            },
            "simulada": {
                "humedad_inicial": float(detalle[n]["inicial"]),
                **{f"pct_{k}": round(100 * float((cs == i).mean()), 1) for i, k in enumerate(nombres)},
                "pct_estres_o_peligro_tras_el_primer_dia": round(100 * float(estres_luego.mean()), 2),
                "horas_hasta_optimo_desde_el_encendido": None if not len(fuera) else round(float(fuera[0]) / 6, 1),
                "episodio_de_estres_mas_largo_min": int(mas_largo * 10),
                "riegos": len(r),
                "riegos_por_dia": round(len(r) / dias, 2),
                "duracion_mediana_min": float(np.median(r)) if r else 0.0,
                "riego_min": int(sim[f"s{n}_riego_min"].sum()),
                "riego_l": round(float(sim[f"s{n}_litros"].sum()), 0),
                "riego_l_dia": round(float(sim[f"s{n}_litros"].sum()) / dias, 1),
                "humedad_min": float(hs.min()), "humedad_max": float(hs.max()),
                "veces_que_salta_el_tope_diario": int(detalle[n]["topes"]),
            },
            "parametros": {**{k: PARAMETROS[n][k] for k in ("kc", "agua_util_mm", "area_m2", "lluvia")},
                           "caudal_l_min": u_real["caudal"], "umbral_riego": u_sim["inicio"], "objetivo": u_sim["fin"],
                           "pp_por_mm": round(c["pp_por_mm"], 3),
                           "sube_pp_h_regando": round(c["a"] * u_real["caudal"] * 60 * (1 - c["theta_ref"] / 100), 2),
                           "baja_pp_dia_sin_regar": round(c["b"] * res["et0_mm_dia"] * (c["theta_ref"] - c["theta_r"]), 2)},
        }
    return res


def configuracion_gemelo(resumen):
    """El gemelo de la finca simulada: la misma ecuación con los coeficientes con los que se generó.

    Es el caso ideal (el gemelo conoce la ecuación de su finca). Lo que no conoce es el vaivén de la
    demanda ni el ruido: eso lo corrige en línea con el RLS, igual que en la finca real."""
    sectores = {}
    for n in range(1, 6):
        c = coeficientes(n)
        sectores[str(n)] = {
            "cultivo": SECTORES[n]["cultivo"],
            "umbrales": umbrales(n),
            "fao": {k: c[k] for k in ("a", "b", "theta_r", "k", "c", "cc")},
            "sindy": {},
            "sindy_ecuacion": "no se usa: en la finca simulada el gemelo prevé con el balance FAO-56 + RLS",
            "umbral_residuo": 2.0, "umbral_residuo_1h": 3.0,
            "rls_lambda": 0.98,
            "modelo_prevision": "fao_rls",
            "parametros_simulacion": resumen["sectores"][str(n)]["parametros"],
        }
    return {
        "creado": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "origen": "simulacion",
        "nombre": "Finca simulada con riego automático",
        "aviso": "NO son datos de la finca: escenario ficticio generado por python/finca_simulada.py",
        "version_kit": VERSION,
        "datos": "finca_simulada_riego_auto.csv",
        "ecuacion_fao": ECUACION,
        "umbrales": {str(n): umbrales(n) for n in range(1, 6)},
        "sectores": sectores,
    }


def informe(res):
    """Resumen en Markdown (resultados/simulacion_riego.md)."""
    def f(x, d=1):
        return "—" if x is None else f"{x:.{d}f}".replace(".", ",")
    L = ["# Finca simulada con riego automático: resumen", "",
         "> **No son datos de la finca.** Es un escenario ficticio calculado por `python/finca_simulada.py`: el mismo",
         "> tiempo de agosto de 2025, un suelo simulado y un controlador que riega al entrar en estrés.", "",
         f"Ventana: {res['ventana']['desde'][:16]} → {res['ventana']['hasta'][:10]} ({f(res['ventana']['dias'], 1)} días, "
         f"{res['ventana']['filas']} lecturas por sector). El riego automático se enciende el {res['ventana']['riego_automatico_desde'][:16]}. "
         f"ET0 media: {f(res['et0_mm_dia'], 2)} mm/día.", "",
         "## Tiempo en cada estado: registro real y finca simulada", "",
         "| Sector | Cultivo | | Peligro | Estrés | Óptimo | Exceso | Saturación |", "|---|---|---|---|---|---|---|---|"]
    for n, s in res["sectores"].items():
        r, m = s["real"], s["simulada"]
        L.append(f"| S{n} | {s['cultivo']} | real | {f(r['pct_peligro'])} % | {f(r['pct_estres'])} % | {f(r['pct_optimo'])} % | "
                 f"{f(r['pct_exceso'])} % | {f(r['pct_saturacion'])} % |")
        L.append(f"| | | simulada | {f(m['pct_peligro'])} % | {f(m['pct_estres'])} % | {f(m['pct_optimo'])} % | "
                 f"{f(m['pct_exceso'])} % | {f(m['pct_saturacion'])} % |")
    L += ["", "En el registro real, el S3 es la sonda rota (marca 0 %): su «Peligro» es del aparato, no del cultivo.", "",
          "## El riego automático", "",
          "| Sector | Parte de | Horas hasta «Óptimo» desde el encendido | Estrés después del primer día | Episodio más largo | Riegos | Duración mediana | Agua simulada | Agua real (bruto) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for n, s in res["sectores"].items():
        r, m = s["real"], s["simulada"]
        L.append(f"| S{n} | {f(m['humedad_inicial'], 0)} % | {f(m['horas_hasta_optimo_desde_el_encendido'])} h | "
                 f"{f(m['pct_estres_o_peligro_tras_el_primer_dia'], 2)} % | {m['episodio_de_estres_mas_largo_min']} min | "
                 f"{m['riegos']} ({f(m['riegos_por_dia'], 2)} al día) | {f(m['duracion_mediana_min'], 0)} min | "
                 f"{f(m['riego_l_dia'])} L/día | {f(r['riego_bruto_l_dia'])} L/día |")
    L += ["", "## Parámetros de cada sector simulado", "",
          "| Sector | Kc (FAO-56) | Agua útil (supuesto) | Superficie (supuesto) | Caudal (dataset) | Riega por debajo de | Para en | Sube regando | Baja sin regar |",
          "|---|---|---|---|---|---|---|---|---|"]
    for n, s in res["sectores"].items():
        p = s["parametros"]
        L.append(f"| S{n} | {f(p['kc'], 2)} | {f(p['agua_util_mm'], 0)} mm | {f(p['area_m2'])} m² | {f(p['caudal_l_min'])} L/min | "
                 f"{f(p['umbral_riego'], 0)} % | {f(p['objetivo'])} % | {f(p['sube_pp_h_regando'])} pp/h | {f(p['baja_pp_dia_sin_regar'])} pp/día |")
    L += ["", f"Ecuación: `{ECUACION}`", "",
          "Límites: no está validada contra la finca (no hay con qué: en agosto no se regó el tomate y al registro del",
          "arándano le falta el 89 % del riego). El lazo se cierra dentro del simulador; la cadena en vivo lo reproduce.", ""]
    return "\n".join(L)


def sensibilidad(real, factores_agua=(0.5, 1.0, 2.0), factores_superficie=(0.7, 1.0, 1.3)):
    """Qué cambia si los dos supuestos fueran otros: el agua útil y la superficie de los cinco sectores se
    multiplican a la vez por cada pareja de factores y se repite la simulación entera (misma semilla).
    Devuelve una fila por pareja; la de (1, 1) es la simulación del kit."""
    global PARAMETROS
    base = {n: dict(p) for n, p in PARAMETROS.items()}
    filas = []
    try:
        for fa in factores_agua:
            for fs in factores_superficie:
                PARAMETROS = {n: dict(p, agua_util_mm=p["agua_util_mm"] * fa, area_m2=p["area_m2"] * fs) for n, p in base.items()}
                sim, detalle = simular(real)
                s = [x["simulada"] for x in resumir(real, sim, detalle)["sectores"].values()]
                hasta = [x["horas_hasta_optimo_desde_el_encendido"] for x in s]
                filas.append({
                    "agua_util_x": fa, "superficie_x": fs,
                    "optimo_min_pct": min(x["pct_optimo"] for x in s),
                    "estres_tras_el_primer_dia_max_pct": max(x["pct_estres_o_peligro_tras_el_primer_dia"] for x in s),
                    "episodio_de_estres_mas_largo_min": max(x["episodio_de_estres_mas_largo_min"] for x in s),
                    "horas_hasta_optimo_max": None if any(h is None for h in hasta) else max(hasta),
                    "riegos": sum(x["riegos"] for x in s),
                    "agua_l_dia": round(sum(x["riego_l_dia"] for x in s), 1),
                    "veces_que_salta_el_tope_diario": sum(x["veces_que_salta_el_tope_diario"] for x in s),
                })
    finally:
        PARAMETROS = base
    return filas


def informe_sensibilidad(filas):
    f = lambda x, d=1: "—" if x is None else f"{x:.{d}f}".replace(".", ",")
    L = ["# Finca simulada: qué cambia si los supuestos fueran otros", "",
         "> **No son datos de la finca.** El agua útil y la superficie regada de los cinco sectores se multiplican a la vez",
         "> por cada pareja de factores y se repite la simulación entera, con la misma semilla. La fila ×1 y ×1 es la del kit.", "",
         "| Agua útil | Superficie | En «Óptimo»: el sector que menos | En «Estrés» tras el primer día: el que más | Episodio de estrés más largo | Hasta «Óptimo» desde el encendido: el que más tarda | Riegos (los cinco) | Agua (los cinco) | Veces que salta el tope diario |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in filas:
        L.append(f"| ×{f(r['agua_util_x'])} | ×{f(r['superficie_x'])} | {f(r['optimo_min_pct'])} % | {f(r['estres_tras_el_primer_dia_max_pct'], 2)} % | "
                 f"{r['episodio_de_estres_mas_largo_min']} min | {f(r['horas_hasta_optimo_max'])} h | {r['riegos']} | {f(r['agua_l_dia'])} L/día | {r['veces_que_salta_el_tope_diario']} |")
    return "\n".join(L) + "\n"


def escribir_sensibilidad(filas, carpeta):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "simulacion_sensibilidad.md").write_text(informe_sensibilidad(filas), encoding="utf-8")
    pd.DataFrame(filas).to_csv(carpeta / "simulacion_sensibilidad.csv", index=False, lineterminator="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--carpeta", help="deja los ficheros en esta carpeta en vez de en datos/, modelos/ y resultados/")
    ap.add_argument("--semilla", type=int, default=SEMILLA)
    ap.add_argument("--sensibilidad", action="store_true", help="solo el análisis de sensibilidad a los dos supuestos")
    a = ap.parse_args()
    real = pd.read_csv(CSV_REAL, parse_dates=["ts"]).set_index("ts").sort_index()
    if a.sensibilidad:
        filas = sensibilidad(real)
        escribir_sensibilidad(filas, a.carpeta or AQUI / "resultados")
        print(informe_sensibilidad(filas))
        return filas
    sim, detalle = simular(real, semilla=a.semilla)
    res = resumir(real, sim, detalle)
    destino = {k: (Path(a.carpeta) if a.carpeta else d) for k, d in
               (("csv", KIT / "datos"), ("modelo", AQUI / "modelos"), ("res", AQUI / "resultados"))}
    for d in destino.values():
        d.mkdir(parents=True, exist_ok=True)
    escribir_csv(sim, destino["csv"] / "finca_simulada_riego_auto.csv")
    (destino["modelo"] / "gemelo_simulada.json").write_text(
        json.dumps(configuracion_gemelo(res), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (destino["res"] / "simulacion_riego.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (destino["res"] / "simulacion_riego.md").write_text(informe(res), encoding="utf-8")
    print(informe(res))
    return res


def escribir_csv(sim, ruta):
    """El mismo formato que datos/finca_arnesano_10min.csv: lo lee el mismo nodo de Node-RED."""
    out = sim.copy()
    for n in range(1, 6):
        out[f"s{n}_riego_min"] = out[f"s{n}_riego_min"].astype(int)
    out.index = out.index.strftime("%Y-%m-%d %H:%M:%S")
    out.index.name = "ts"
    out.to_csv(ruta, lineterminator="\n")


if __name__ == "__main__":
    main()
