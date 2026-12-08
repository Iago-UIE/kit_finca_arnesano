"""Pruebas del gemelo en Python (PRU-06, PRU-10, PRU-11, PRU-13 y PRU-20). Ejecutar: python -m pytest pruebas"""
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import fao56
from asistente import Registro
from gemelo import GemeloSector
from historial import Historial
from kpis import CalculadorKPI, EDAD_MAX_MIN

KIT = Path(__file__).resolve().parents[1]
INFO = json.loads((KIT / "python" / "modelos" / "gemelo.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ PRU-06
# FAO-56, ejemplo 19 (ET0 horaria, N'Diaye, Senegal, 1 de octubre): de día 0,63 mm/h, de noche ≈ 0.
# El ejemplo da el viento a 2 m (3,3 y 1,9 m/s), la radiación en MJ m⁻² h⁻¹ y Ra para su latitud; aquí se
# pasan a las unidades del CSV (km/h a 10 m, W/m², hPa) y se fija Ra para no depender de la latitud de Arnesano.
A_2M = 4.87 / math.log(67.8 * 10 - 5.42)      # factor del perfil logarítmico de viento (FAO-56, ec. 47)


def _viento_10m_kmh(u2):
    return u2 / A_2M * 3.6


def test_pru06_et0_ejemplo19_de_dia(monkeypatch):
    monkeypatch.setattr(fao56, "_ra", lambda j, t: [3.543])            # Ra del ejemplo a las 14-15 h
    et0 = fao56.ET0EnVivo()("2025-10-01 14:30:00", temp=38, hr=52, viento=_viento_10m_kmh(3.3),
                              radiacion=2.450 / 0.0036, presion=1012)
    assert et0 == pytest.approx(0.63, abs=0.02)


def test_pru06_et0_ejemplo19_de_noche(monkeypatch):
    monkeypatch.setattr(fao56, "_ra", lambda j, t: [0.0])
    calc = fao56.ET0EnVivo()
    calc.ratio = 0.8                                                     # Rs/Rso nocturno que usa el ejemplo
    et0 = calc("2025-10-01 02:30:00", temp=28, hr=90, viento=_viento_10m_kmh(1.9), radiacion=0, presion=1012)
    assert et0 == pytest.approx(0.0, abs=0.02)


def test_pru06_et0_nunca_negativa_y_crece_con_la_radiacion():
    calc = fao56.ET0EnVivo()
    valores = [calc("2025-07-15 13:00:00", temp=30, hr=40, viento=10, radiacion=r, presion=1013) for r in (0, 200, 500, 900)]
    assert all(v >= 0 for v in valores)
    assert valores == sorted(valores)


# ------------------------------------------------------------------------------------------------ PRU-10
def _historial_con(humedades_por_paso, sector=4, inicio=datetime(2025, 8, 1, 0, 0)):
    """Rellena un historial con una lectura cada 10 min (None = no llega) y meteo en cada paso."""
    h = Historial(sectores=(sector,))
    ts = inicio
    for valor in humedades_por_paso:
        h.meteo(ts, et0=0.2, lluvia=0.0)
        if valor is not None:
            h.suelo(sector, ts, valor)
        ts += timedelta(minutes=10)
    return h, ts


def test_pru10_estres_y_disponibilidad():
    h, _ = _historial_con([75.0] * (6 * 26))                             # 26 h por debajo del MADP de 80
    k = CalculadorKPI(h, {4: {"madp": 80}}).calcular(4)
    assert k["horas_estres_24h"] == 24 and k["estado"]["horas_estres_24h"] == "aviso"
    assert k["disponibilidad_24h"] == 100.0 and k["estado"]["disponibilidad_24h"] == "ok"
    assert k["habilidad_7d"] is None and k["habilidad_motivo"] == "sector sin gemelo"


def test_pru10_disponibilidad_por_debajo_del_90():
    pasos = []
    for _ in range(26):
        pasos += [85.0] * 5 + [None]                                     # 5 de 6 lecturas por hora: 83,3 %
    h, _ = _historial_con(pasos)
    k = CalculadorKPI(h, {4: {"madp": 80}}).calcular(4)
    assert k["horas_estres_24h"] == 0 and k["estado"]["horas_estres_24h"] == "ok"
    assert k["disponibilidad_24h"] == pytest.approx(83.3, abs=0.1)
    assert k["estado"]["disponibilidad_24h"] == "aviso"


def test_pru10_habilidad_sin_dato_si_el_sector_no_cambia():
    h, _ = _historial_con([60.0] * (6 * 24 * 3))                          # 3 días planos
    k = CalculadorKPI(h, {4: {"madp": 80}}, prevision={4: lambda th, e, q, p, b: 0.0}).calcular(4)
    assert k["habilidad_7d"] is None
    assert "solo" in k["habilidad_motivo"] or "apenas cambia" in k["habilidad_motivo"]


def test_pru10_edad_y_caducado():
    h, ts = _historial_con([70.0] * (6 * 25))
    for _ in range(4):                                                   # 40 min de meteo sin humedad
        h.meteo(ts, et0=0.2, lluvia=0.0)
        ts += timedelta(minutes=10)
    k = CalculadorKPI(h, {4: {"madp": 80}}).calcular(4)
    assert k["edad_max_min"] == EDAD_MAX_MIN == 30
    assert k["edad_dato_min"] > EDAD_MAX_MIN and k["caducado"] is True


# ------------------------------------------------------------------------------------------------ PRU-11
def _gemelo(sector, humedad=70.0):
    g = GemeloSector(sector, INFO["sectores"][str(sector)])
    ts = datetime(2025, 8, 10, 0, 0)
    for i in range(6 * 24):                                              # un día de ET0 con forma de campana
        hora = (i // 6) % 24
        g.meteo(ts, et0=max(0.0, 0.6 * math.sin(math.pi * (hora - 6) / 14)) if 6 <= hora <= 20 else 0.0)
        ts += timedelta(minutes=10)
    g.lectura(ts, humedad)
    return g


def _estado(g):
    return (g.theta, g.ts, g.rls.b, len(g.pasos), g.q, g.et0)


def test_pru11_un_escenario_no_cambia_el_estado_del_gemelo():
    g = _gemelo(5)
    antes = _estado(g)
    for tipo in ("sin_riego", "ola_calor", "riego_ahora"):
        g.escenario(tipo, horas=72, litros=40, factor_et0=1.5)
    assert _estado(g) == antes


def test_pru11_mas_et0_seca_antes():
    g = _gemelo(5, humedad=80.0)
    normal = g.escenario("sin_riego", horas=72)
    calor = g.escenario("ola_calor", horas=72, factor_et0=1.5)
    assert calor["humedad_24h"] <= normal["humedad_24h"]
    assert calor["humedad_final"] < normal["humedad_final"]


def test_pru11_mas_litros_retrasan_el_umbral_y_el_arandano_reconoce_que_no_sabe_regar():
    g4 = _gemelo(4, humedad=82.0)
    assert g4.sabe_regar()
    poco = g4.escenario("riego_ahora", horas=72, litros=10)
    mucho = g4.escenario("riego_ahora", horas=72, litros=80)
    assert mucho["humedad_24h"] >= poco["humedad_24h"]
    h_poco = poco["horas_hasta_umbral_riego"] if poco["horas_hasta_umbral_riego"] is not None else 999
    h_mucho = mucho["horas_hasta_umbral_riego"] if mucho["horas_hasta_umbral_riego"] is not None else 999
    assert h_mucho >= h_poco
    g5 = _gemelo(5)
    assert not g5.sabe_regar()
    assert g5.escenario("riego_ahora", litros=20)["limitacion"] == "no_conoce_el_riego"


# ------------------------------------------------------------------------------------------------ PRU-13
def test_pru13_el_registro_detecta_una_fila_alterada(tmp_path):
    ruta = tmp_path / "asistente.jsonl"
    reg = Registro(ruta)
    for i in range(5):
        reg.apuntar({"pregunta": f"¿humedad del sector {i}?", "respuesta": f"{60 + i} %"})
    ok, _ = Registro.verificar(ruta)
    assert ok
    filas = ruta.read_text(encoding="utf-8").splitlines()
    fila = json.loads(filas[2])
    fila["respuesta"] = "99 %"                                           # alguien cambia una cifra
    filas[2] = json.dumps(fila, ensure_ascii=False)
    ruta.write_text("\n".join(filas) + "\n", encoding="utf-8")
    ok, motivo = Registro.verificar(ruta)
    assert not ok and "fila 3" in motivo


def test_pru13_el_registro_continua_la_cadena_al_reabrirse(tmp_path):
    ruta = tmp_path / "asistente.jsonl"
    Registro(ruta).apuntar({"pregunta": "a"})
    Registro(ruta).apuntar({"pregunta": "b"})
    assert Registro.verificar(ruta)[0]


# ------------------------------------------------------------------------------------------------ PRU-20
def test_pru20_trazabilidad_completa_en_los_dos_sentidos():
    import trazabilidad
    t = trazabilidad.cargar()
    assert trazabilidad.comprobar(t) == []
    assert 20 <= len(t["requisitos"]) <= 40


def test_pru20_la_comprobacion_detecta_un_hueco():
    import trazabilidad
    t = trazabilidad.cargar()
    t["requisitos"][0]["pruebas"] = []
    t["componentes"]["COMP-99"] = {"nombre": "huérfano", "donde": "-"}
    mal = trazabilidad.comprobar(t)
    assert any("REQ-01: falta «pruebas»" in m for m in mal)
    assert any("COMP-99" in m for m in mal)
