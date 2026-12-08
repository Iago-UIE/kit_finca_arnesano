"""Evapotranspiración de referencia ET0 horaria por FAO-56 Penman-Monteith.

Allen, R. G., Pereira, L. S., Raes, D., Smith, M. (1998). Crop evapotranspiration.
FAO Irrigation and Drainage Paper 56, ecuaciones 53 (ET0 horaria) y 28-40 (radiación).

Entradas (las columnas meteorológicas del CSV de la finca, ERA5 vía Open-Meteo):
    temp       temperatura del aire a 2 m (°C)
    hr         humedad relativa (%)
    viento     velocidad del viento a 10 m (km/h, la unidad por defecto de Open-Meteo)
    radiacion  radiación solar de onda corta (W/m²)
    presion    presión atmosférica (hPa)
Salida: ET0 en mm/h.
"""
import numpy as np

# Arnesano (Lecce, Italia), según el README del dataset
LATITUD = 40.349306
LONGITUD = 18.081556          # grados al este de Greenwich
ALTITUD = 40.0                # m, aproximada
ZONA_HORARIA = "Europe/Rome"  # los ts del dataset son hora local sin zona

SIGMA_H = 2.043e-10           # Stefan-Boltzmann, MJ K⁻⁴ m⁻² h⁻¹
GSC = 0.0820                  # constante solar, MJ m⁻² min⁻¹


def radiacion_extraterrestre(ts_local):
    """Ra (MJ m⁻² h⁻¹) de la hora que empieza en cada ts (FAO-56, ec. 28-33)."""
    import pandas as pd
    ts = pd.DatetimeIndex(ts_local)
    utc = ts.tz_localize(ZONA_HORARIA, ambiguous="NaT", nonexistent="shift_forward").tz_convert("UTC")
    j = utc.dayofyear.values
    t = utc.hour.values + utc.minute.values / 60 + 0.5      # punto medio de la hora [ts, ts+1h)
    return _ra(j, t)


def _ra(j, t):
    j, t = np.asarray(j, dtype=float), np.asarray(t, dtype=float)
    phi = np.radians(LATITUD)
    dr = 1 + 0.033 * np.cos(2 * np.pi * j / 365)
    dec = 0.409 * np.sin(2 * np.pi * j / 365 - 1.39)
    b = 2 * np.pi * (j - 81) / 364
    sc = 0.1645 * np.sin(2 * b) - 0.1255 * np.cos(b) - 0.025 * np.sin(b)
    # hora solar: UTC + longitud/15 + ecuación del tiempo
    omega = np.pi / 12 * ((t + LONGITUD / 15 + sc) - 12)
    ws = np.arccos(-np.tan(phi) * np.tan(dec))
    w1 = np.clip(omega - np.pi / 24, -ws, ws)
    w2 = np.clip(omega + np.pi / 24, -ws, ws)
    ra = 12 * 60 / np.pi * GSC * dr * ((w2 - w1) * np.sin(phi) * np.sin(dec)
                                       + np.cos(phi) * np.cos(dec) * (np.sin(w2) - np.sin(w1)))
    return np.clip(ra, 0, None)


def et0_horaria(meteo):
    """ET0 FAO-56 (mm/h) para un DataFrame horario indexado por ts local."""
    import pandas as pd
    T = meteo["temp"].astype(float).values
    hr = meteo["hr"].clip(1, 100).astype(float).values
    u2 = meteo["viento"].astype(float).values / 3.6 * 4.87 / np.log(67.8 * 10 - 5.42)  # km/h a 10 m → m/s a 2 m
    rs = meteo["radiacion"].clip(lower=0).astype(float).values * 0.0036                # W/m² → MJ m⁻² h⁻¹
    p = meteo["presion"].astype(float).values / 10                                     # hPa → kPa

    es = 0.6108 * np.exp(17.27 * T / (T + 237.3))
    ea = es * hr / 100
    delta = 4098 * es / (T + 237.3) ** 2
    gamma = 0.000665 * p

    ra = radiacion_extraterrestre(meteo.index)
    rso = (0.75 + 2e-5 * ALTITUD) * ra
    # Rs/Rso de día; de noche se arrastra el último valor diurno (FAO-56, pág. 75)
    ratio = pd.Series(np.where(rso > 0.3, np.clip(rs / np.maximum(rso, 1e-6), 0.25, 1.0), np.nan),
                      index=meteo.index).ffill().fillna(0.7).values
    rnl = SIGMA_H * (T + 273.16) ** 4 * (0.34 - 0.14 * np.sqrt(ea)) * (1.35 * ratio - 0.35)
    rn = (1 - 0.23) * rs - rnl
    g = np.where(rs > 0, 0.1 * rn, 0.5 * rn)

    et0 = (0.408 * delta * (rn - g) + gamma * 37 / (T + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))
    return pd.Series(np.clip(et0, 0, None), index=meteo.index, name="et0")


class ET0EnVivo:
    """ET0 para una lectura suelta (el servicio del gemelo la recibe cada 10 minutos por MQTT).

    Usa las mismas ecuaciones que et0_horaria; de noche arrastra el último Rs/Rso diurno.
    """

    def __init__(self):
        self.ratio = 0.7

    def __call__(self, ts_local, temp, hr, viento, radiacion, presion):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        if isinstance(ts_local, str):
            ts_local = datetime.fromisoformat(ts_local.replace(" ", "T"))
        utc = ts_local.replace(tzinfo=ZoneInfo(ZONA_HORARIA)).astimezone(ZoneInfo("UTC"))
        j = utc.timetuple().tm_yday
        t = utc.hour + utc.minute / 60          # lectura instantánea: sin desplazar media hora
        ra = float(_ra([j], [t])[0])
        T, rh = float(temp), min(max(float(hr), 1.0), 100.0)
        u2 = float(viento) / 3.6 * 4.87 / np.log(67.8 * 10 - 5.42)
        rs = max(float(radiacion), 0.0) * 0.0036
        p = float(presion) / 10
        es = 0.6108 * np.exp(17.27 * T / (T + 237.3))
        ea = es * rh / 100
        delta = 4098 * es / (T + 237.3) ** 2
        gamma = 0.000665 * p
        rso = (0.75 + 2e-5 * ALTITUD) * ra
        if rso > 0.3:
            self.ratio = min(max(rs / rso, 0.25), 1.0)
        rnl = SIGMA_H * (T + 273.16) ** 4 * (0.34 - 0.14 * np.sqrt(ea)) * (1.35 * self.ratio - 0.35)
        rn = 0.77 * rs - rnl
        g = 0.1 * rn if rs > 0 else 0.5 * rn
        et0 = (0.408 * delta * (rn - g) + gamma * 37 / (T + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))
        return max(float(et0), 0.0)
