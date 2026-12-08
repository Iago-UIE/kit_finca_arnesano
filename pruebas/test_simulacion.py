"""Pruebas de la finca simulada con riego automático (PRU-31) y de «cada finca con su gemelo» (PRU-32).
Ejecutar: python -m pytest pruebas"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import finca_simulada as fs
from asistente import Registro
from datos import SECTORES
from gemelo_servicio import Nucleo

KIT = Path(__file__).resolve().parents[1]
INFO = json.loads((KIT / "python" / "modelos" / "gemelo.json").read_text(encoding="utf-8"))
INFO_SIM = json.loads((KIT / "python" / "modelos" / "gemelo_simulada.json").read_text(encoding="utf-8"))
RESUMEN = json.loads((KIT / "python" / "resultados" / "simulacion_riego.json").read_text(encoding="utf-8"))
T = pd.Timestamp("2025-08-10 10:00:00")          # una hora cualquiera, con el riego automático ya encendido


@pytest.fixture(scope="module")
def real():
    return pd.read_csv(fs.CSV_REAL, parse_dates=["ts"]).set_index("ts").sort_index()


@pytest.fixture(scope="module")
def sim(real):
    return fs.simular(real)


# ------------------------------------------------------------------------------------------------ PRU-31
def test_pru31_la_simulacion_tiene_el_formato_del_csv_de_la_finca_y_es_determinista(real, sim):
    tabla, _ = sim
    assert list(tabla.columns) == list(real.columns)
    assert str(tabla.index[0]) == fs.DESDE and len(tabla) == RESUMEN["ventana"]["filas"] == 5436
    otra, _ = fs.simular(real)
    assert tabla.equals(otra), "con la misma semilla tiene que salir lo mismo"
    for n in range(1, 6):
        h, m = tabla[f"s{n}_humedad"], tabla[f"s{n}_riego_min"]
        assert h.notna().all() and h.between(0, 100).all()
        assert m.between(0, 10).all()
        assert np.allclose(tabla[f"s{n}_litros"], m * SECTORES[n]["caudal"], atol=0.006)


def test_pru31_el_tiempo_es_el_real_y_solo_se_simulan_la_humedad_y_el_riego(real, sim):
    tabla, _ = sim
    ventana = real.loc[tabla.index]
    for col in ("temp", "hr", "lluvia", "viento", "radiacion", "presion"):
        assert tabla[col].equals(ventana[col]), col
    assert (tabla["s1_riego_min"].sum() > 0) and (ventana["s1_riego_min"].sum() == 0)   # en el registro real el S1 no se riega


def test_pru31_el_fichero_del_kit_es_el_que_genera_el_simulador(sim, tmp_path):
    con = RESUMEN["generado_con"]
    if (con["numpy"], con["pandas"]) != (np.__version__, pd.__version__):
        pytest.skip(f"el fichero del kit se generó con numpy {con['numpy']} y pandas {con['pandas']}: aquí no tiene por qué salir idéntico")
    ruta = tmp_path / "simulada.csv"
    fs.escribir_csv(sim[0], ruta)
    assert ruta.read_text(encoding="utf-8") == (KIT / "datos" / "finca_simulada_riego_auto.csv").read_text(encoding="utf-8")


def test_pru31_abre_en_la_lectura_siguiente_a_la_tercera_bajo_el_umbral():
    c = fs.Controlador(1)                                    # tomate: riega por debajo del 40 %
    assert c.decidir(T, 41.0) == 0
    assert c.decidir(T, 39.5) == 0 and c.decidir(T, 39.4) == 0
    assert c.decidir(T, 39.3) == 10, "a la tercera lectura seguida bajo el umbral, 10 minutos en el tramo siguiente"
    c = fs.Controlador(1)
    for h in (39.0, 39.0, 40.2, 39.0, 39.0):                 # una lectura por encima corta la racha: no es ruido
        assert c.decidir(T, h) == 0


def test_pru31_cierra_al_llegar_al_objetivo_y_dosifica_el_ultimo_tramo():
    c = fs.Controlador(1)
    for h in (39, 39, 39):
        c.decidir(T, h)
    assert c.abierta
    assert c.decidir(T, 50.0) == 10                           # lejos del objetivo (55 %): sigue regando
    ultimo = c.decidir(T, 54.6)                               # faltan 0,4 puntos: menos de 10 minutos
    assert 1 <= ultimo < 10 and not c.abierta
    assert c.decidir(T, 55.2) == 0                            # ya en el objetivo: cerrada
    c = fs.Controlador(1)
    for h in (39, 39, 39):
        c.decidir(T, h)
    assert c.decidir(T, 55.0) == 0 and not c.abierta


def test_pru31_enclavamientos_sin_dato_valido_no_riega_y_hay_un_tope_diario():
    c = fs.Controlador(4)
    for h in (79, 79, 79):
        c.decidir(T, h)
    assert c.abierta
    assert c.decidir(T, None) == 0 and c.decidir(T, 104.0) == 0     # sin lectura, o una imposible: ese tramo no se riega
    assert c.abierta                                                 # dos lecturas malas: todavía no se da por terminado
    assert c.decidir(T, None) == 0 and not c.abierta                 # 30 min a ciegas: se cierra
    c = fs.Controlador(1)
    total = sum(c.decidir(T, 30.0) for _ in range(100))              # una sonda que no sube aunque se riegue
    assert total == fs.TOPE_MIN_DIA and c.topes == 1
    assert c.decidir(T + pd.Timedelta(days=1), 30.0) == 0            # al día siguiente vuelve a contar desde cero
    assert sum(c.decidir(T + pd.Timedelta(days=1), 30.0) for _ in range(3)) > 0


def test_pru31_antes_de_encenderse_mira_pero_no_riega(sim):
    c = fs.Controlador(1, encendido="2025-08-10 11:00:00")
    assert all(c.decidir(T, 30.0) == 0 for _ in range(5))
    assert c.decidir(pd.Timestamp("2025-08-10 11:00:00"), 30.0) == 10      # ya llevaba tres lecturas bajo el umbral
    tabla, _ = sim
    antes = tabla[tabla.index < fs.ENCENDIDO]
    assert sum(antes[f"s{n}_riego_min"].sum() for n in range(1, 6)) == 0


def test_pru31_con_riego_automatico_ningun_sector_pasa_mas_de_30_min_seguidos_en_estres(sim):
    tabla, detalle = sim
    for n in range(1, 6):
        u = fs.umbrales(n)
        luego = tabla[f"s{n}_humedad"].iloc[144:]             # después del primer día
        estres = (luego < u["madp"]).to_numpy()
        racha = mas_larga = 0
        for e in estres:
            racha = racha + 1 if e else 0
            mas_larga = max(mas_larga, racha)
        assert mas_larga <= 3, f"S{n}: {mas_larga * 10} min seguidos en estrés"
        assert estres.mean() < 0.05
        assert detalle[n]["topes"] == 0
        assert RESUMEN["sectores"][str(n)]["simulada"]["episodio_de_estres_mas_largo_min"] == mas_larga * 10


def test_pru31_los_coeficientes_salen_de_kc_agua_util_superficie_y_caudal():
    for n in range(1, 6):
        c, p, u = fs.coeficientes(n), fs.PARAMETROS[n], fs.umbrales(n)
        s = (u["cc"] - u["pmp"]) / p["agua_util_mm"]
        ref = (u["inicio"] + u["fin"]) / 2
        assert c["b"] * (ref - u["pmp"]) == pytest.approx(s * p["kc"])                       # ETc = Kc·ET0 en el centro de la franja
        assert c["a"] * (1 - ref / 100) == pytest.approx(s * fs.EFICIENCIA / p["area_m2"])   # mm de riego = litros / superficie
        assert u["inicio"] == SECTORES[n]["madp"] and u["madp"] < u["fin"] < u["cc"]
    # 1 mm de evapotranspiración baja la sonda del tomate 1 punto; sin agua (θ = PMP) no hay extracción
    assert fs.coeficientes(1)["pp_por_mm"] == pytest.approx(1.0)
    assert fs.tasa(fs.coeficientes(1), 20.0, 0.5, 0.0, 0.0) == pytest.approx(0.0)
    # regar sube la humedad y la evapotranspiración la baja
    assert fs.tasa(fs.coeficientes(1), 45.0, 0.0, 66.0, 0.0) > 0 > fs.tasa(fs.coeficientes(1), 45.0, 0.5, 0.0, 0.0)


def test_pru31_el_agua_simulada_es_del_orden_de_la_real_donde_hay_con_que_comparar():
    for n in ("4", "5"):                                      # calabacín y arándano: telemetría en bruto de agosto
        s = RESUMEN["sectores"][n]
        assert s["simulada"]["riego_l_dia"] == pytest.approx(s["real"]["riego_bruto_l_dia"], rel=0.15)


# ------------------------------------------------------------------------------------------------ PRU-32
def test_pru32_los_modelos_del_gemelo_simulado_son_los_del_simulador():
    assert INFO_SIM["origen"] == "simulacion" and "NO son datos de la finca" in INFO_SIM["aviso"]
    for n in range(1, 6):
        c, m = fs.coeficientes(n), INFO_SIM["sectores"][str(n)]
        assert m["fao"] == pytest.approx({k: c[k] for k in ("a", "b", "theta_r", "k", "c", "cc")})
        assert m["umbrales"] == fs.umbrales(n) and m["modelo_prevision"] == "fao_rls"


def test_pru32_cada_finca_con_su_gemelo_y_al_cambiar_se_vacia_la_memoria():
    nucleo = Nucleo(INFO, registro=Registro(None), info_simulada=INFO_SIM)
    assert nucleo.origen == "registro" and sorted(nucleo.gemelos) == [1, 2, 4, 5]
    nucleo.mensaje("finca/meteo", {"ts": "2025-08-01 10:00:00", "temp": 30, "hr": 40, "viento": 5, "radiacion": 600, "presion": 1010})
    nucleo.mensaje("finca/sector1/suelo", {"ts": "2025-08-01 10:00:00", "humedad": 21})
    assert nucleo.historial.reloj is not None
    assert nucleo.mensaje("finca/origen", {"origen": "registro"}) == []                 # el mismo origen: no cambia nada
    assert nucleo.historial.reloj is not None
    salida = nucleo.mensaje("finca/origen", {"origen": "simulacion"})
    assert [(t, q, r) for t, _p, q, r in salida] == [("finca/gemelo/estado", 1, True)]   # lo dice, retenido
    estado = salida[0][1]
    assert estado["origen"] == "simulacion" and estado["finca"] == "Finca simulada con riego automático"
    assert sorted(nucleo.gemelos) == [1, 2, 3, 4, 5] and nucleo.historial.reloj is None
    assert nucleo.gemelos[5].inicio == 70 and nucleo.gemelos[1].sabe_regar()             # el arándano simulado riega al 70 %
    assert nucleo.mensaje("finca/origen", {"origen": "otra_cosa"}) == [] and nucleo.origen == "simulacion"
    nucleo.mensaje("finca/origen", {"origen": "registro"})
    assert sorted(nucleo.gemelos) == [1, 2, 4, 5] and nucleo.estado()["origen"] == "registro"


def test_pru32_sin_modelos_de_la_simulacion_el_servicio_sigue_con_los_del_registro():
    nucleo = Nucleo(INFO, registro=Registro(None))
    assert nucleo.mensaje("finca/origen", {"origen": "simulacion"}) == []
    assert nucleo.origen == "registro" and sorted(nucleo.gemelos) == [1, 2, 4, 5]


# ---------------------------------------------------------------- PRU-31 · el resumen del gemelo en la finca simulada
def test_pru31_error_de_las_horas_hasta_el_umbral_con_un_caso_conocido():
    """La humedad baja 1 pp por hora desde 45 %: cruza el 40 % a las 5 h y 10 min (primera lectura por debajo).
    Si el gemelo dice siempre «lo que falta + 1 h», el error tiene que ser +1 h en todas las lecturas comparadas."""
    import evaluar_simulacion as ev
    from datetime import datetime, timedelta
    t0 = datetime(2025, 8, 1, 0, 0)
    G, cruce = [], t0 + timedelta(minutes=310)                 # 45 − 310/60 = 39,83 %: la primera por debajo de 40
    for i in range(40):
        t = t0 + timedelta(minutes=10 * i)
        medida = 45 - i / 6
        falta = (cruce - t).total_seconds() / 3600
        G.append({"ts": t.strftime(ev.FMT), "medida": medida, "umbral_riego": 40, "horas_hasta_riego": falta + 1 if medida >= 40 else 0})
    errores = ev.horas_hasta_el_umbral(G)
    assert len(errores) == 31                                   # las 31 lecturas con la humedad en el umbral o por encima
    assert all(abs(e - 1) < 1e-9 for e in errores)
    # sin ningún cruce posterior no hay nada que comparar, y las lecturas sin previsión no cuentan
    assert ev.horas_hasta_el_umbral(G[:10]) == []
    assert ev.horas_hasta_el_umbral([dict(g, horas_hasta_riego=None) for g in G]) == []


def test_pru31_resumen_del_gemelo_en_la_simulacion_guardado_en_el_kit():
    """El informe guardado dice que no son datos de la finca y trae los cinco sectores."""
    texto = (KIT / "python" / "resultados" / "gemelo_en_simulacion.md").read_text(encoding="utf-8")
    assert "No son datos de la finca" in texto and "no valida el gemelo contra la finca real" in texto
    assert all(f"| S{n} " in texto for n in range(1, 6))


def test_pru33_la_comprobacion_de_la_grabacion_simulada_detecta_lo_que_no_cuadra():
    """comprobar() acepta un resumen como el del kit y señala un aviso de más, un riego sin aviso o un residuo alto."""
    import copy
    import evaluar_simulacion as ev
    resumen = {"ventana": {"filas": 10}, "sectores": {str(n): {"simulada": {"riegos": 2}} for n in range(1, 6)}}
    sector = {"residuo_max_abs_pp": 0.9, "umbral_residuo_pp": 2, "residuo_1h_max_abs_pp": 1.0, "umbral_residuo_1h_pp": 3, "picos": 0,
              "horas_con_kpi_de_estres_en_aviso": 0, "disponibilidad_24h_min": 100}
    bien = {"filas": 10, "avisos": {"regar": 10}, "sectores": {n: dict(sector) for n in range(1, 6)}}
    assert ev.comprobar(bien, resumen) == []
    for cambio, texto in ((lambda r: r["avisos"].update(sonda_caida=1), "no son «regar»"),
                          (lambda r: r["avisos"].update(regar=9), "9 avisos «regar» para 10 riegos"),
                          (lambda r: r["sectores"][3].update(residuo_max_abs_pp=2.4), "S3: residuo máximo"),
                          (lambda r: r["sectores"][5].update(horas_con_kpi_de_estres_en_aviso=4), "S5: el KPI de horas de estrés"),
                          (lambda r: r["sectores"].pop(2), "sectores con gemelo"),
                          (lambda r: r.update(filas=9), "9 filas")):
        mal = copy.deepcopy(bien)
        cambio(mal)
        fallos = ev.comprobar(mal, resumen)
        assert len(fallos) == 1 and texto in fallos[0], (texto, fallos)


def test_pru31_la_sensibilidad_con_factor_uno_es_la_simulacion_del_kit_y_no_deja_rastro(real):
    """Con los dos factores a 1 sale la simulación del kit, y al terminar los parámetros siguen siendo los de siempre."""
    antes = {n: dict(p) for n, p in fs.PARAMETROS.items()}
    (fila,) = fs.sensibilidad(real, factores_agua=(1.0,), factores_superficie=(1.0,))
    s = [x["simulada"] for x in RESUMEN["sectores"].values()]
    assert fila["riegos"] == sum(x["riegos"] for x in s) == 128
    assert fila["optimo_min_pct"] == min(x["pct_optimo"] for x in s)
    assert fila["agua_l_dia"] == pytest.approx(sum(x["riego_l_dia"] for x in s), abs=0.05)
    assert fs.PARAMETROS == antes
    # con la mitad de agua útil el suelo se seca el doble de rápido: más riegos
    (mitad,) = fs.sensibilidad(real, factores_agua=(0.5,), factores_superficie=(1.0,))
    assert mitad["riegos"] > 1.8 * fila["riegos"] and fs.PARAMETROS == antes
