"""Construye el «Excel» del proyecto: un único CSV con una fila cada 10 minutos y todas las
lecturas de la finca de Arnesano (5 sectores + meteorología + sensores del invernadero).

Parte de la capa «merged» del dataset de Mendeley, que conserva los valores en bruto de las
sondas (con huecos, picos y códigos de error), justo lo que Node-RED tiene que validar.

Uso:  python construir_csv.py <carpeta merged> <csv de salida>
"""
import sys
import pandas as pd

merged, salida = sys.argv[1], sys.argv[2]

base = pd.read_csv(f"{merged}/dataset_zone_1.csv", parse_dates=["ts"])
tabla = pd.DataFrame({
    "ts": base["ts"].dt.strftime("%Y-%m-%d %H:%M:%S"),
    # meteorología ERA5 (Open-Meteo), la misma para los cinco sectores
    "temp": base["weather_temp"],
    "hr": base["weather_humidity"],
    "lluvia": base["weather_rain"],
    "viento": base["weather_wind_speed"],
    "radiacion": base["weather_radiation"],
    "presion": base["weather_pressure"],
    # sensores propios de la finca (solo desde finales de primavera/verano)
    "temp_int": base["inside_temperature"],
    "hr_int": base["inside_humidity"],
    "temp_ext": base["outside_temperature"],
    "hr_ext": base["outside_humidity"],
})

for n in range(1, 6):
    z = pd.read_csv(f"{merged}/dataset_zone_{n}.csv", parse_dates=["ts"])
    assert (z["ts"].values == base["ts"].values).all(), f"la rejilla temporal del sector {n} no coincide"
    # la meteorología es común: comprobación de que no hay sorpresas
    assert (z["weather_temp"] - base["weather_temp"]).abs().max() < 1e-9
    tabla[f"s{n}_humedad"] = z["soil_moisture"]          # en bruto: huecos, picos, sonda muerta...
    tabla[f"s{n}_ec"] = z["ec"]                          # con códigos de error del sensor
    tabla[f"s{n}_ph"] = z["ph"]
    tabla[f"s{n}_riego_min"] = z["irrigation_duration_minutes"]
    tabla[f"s{n}_litros"] = z["liters_total"]

tabla.round(2).to_csv(salida, index=False)
print(f"{salida}: {len(tabla)} filas x {tabla.shape[1]} columnas, de {tabla.ts.iloc[0]} a {tabla.ts.iloc[-1]}")
