"""Preparación de los datos del gemelo: del CSV de 10 minutos a series horarias por sector.

Pasos (los mismos que hace la sombra digital de Node-RED, más los que necesita el modelo):
1. Humedad válida: solo 0-100 % (fuera de rango = cuarentena).
2. Picos sueltos: mediana móvil de 3 lecturas (quita las caídas de una sola lectura de la sonda).
3. Agregado horario: media de la humedad, litros sumados, meteorología media y ET0 FAO-56.
4. Tramos continuos: el modelo solo se ajusta donde hay horas seguidas con dato.
"""
import numpy as np
import pandas as pd

from fao56 import et0_horaria

# Umbrales del README del dataset (escala 0-100 de la sonda) y caudal de cada sector
SECTORES = {
    1: dict(cultivo="tomate (suelo)", pmp=20, madp=40, cc=60, sat=80, inicio=40, fin=60, caudal=1.1),
    2: dict(cultivo="tomate (suelo)", pmp=20, madp=40, cc=60, sat=80, inicio=40, fin=60, caudal=1.1),
    3: dict(cultivo="tomate (maceta)", pmp=30, madp=60, cc=80, sat=90, inicio=60, fin=80, caudal=1.1),
    4: dict(cultivo="calabacín", pmp=40, madp=80, cc=90, sat=95, inicio=80, fin=90, caudal=1.1),
    5: dict(cultivo="arándano", pmp=35, madp=70, cc=90, sat=95, inicio=50, fin=60, caudal=0.4),
}


def leer_csv(ruta):
    return pd.read_csv(ruta, parse_dates=["ts"]).set_index("ts").sort_index()


def humedad_limpia(serie):
    """Humedad válida (0-100) sin picos de una sola lectura."""
    h = serie.where(serie.between(0, 100))
    return h.rolling(3, center=True, min_periods=2).median()


def meteo_horaria(df):
    met = df[["temp", "hr", "viento", "radiacion", "presion", "lluvia"]].resample("1h").mean()
    # 'lluvia' viene como intensidad horaria (mm/h) repetida en las filas de 10 min:
    # su media en la hora son los mm de esa hora.
    met["et0"] = et0_horaria(met)
    return met


def horario(df, n, met=None):
    """DataFrame horario de un sector: theta, litros, et0, lluvia (+ meteo)."""
    met = meteo_horaria(df) if met is None else met
    h = humedad_limpia(df[f"s{n}_humedad"])
    out = pd.DataFrame({
        "theta": h.resample("1h").mean(),
        "lecturas": h.resample("1h").count(),
        "litros": df[f"s{n}_litros"].resample("1h").sum(),
        "minutos": df[f"s{n}_riego_min"].resample("1h").sum(),
    })
    out = out.join(met)
    # una hora con menos de 3 lecturas válidas no es fiable
    out.loc[out["lecturas"] < 3, "theta"] = np.nan
    return out


def tramos(h, desde=None, hasta=None, min_horas=12):
    """Lista de tramos continuos (sin huecos de humedad) entre dos fechas."""
    h = h.loc[desde:hasta]
    ok = h["theta"].notna()
    grupo = (ok != ok.shift()).cumsum()
    lista = [g for _, g in h[ok].groupby(grupo[ok]) if len(g) >= min_horas]
    return lista
