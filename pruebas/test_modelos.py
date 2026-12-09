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


# ------------------------------------------------------------------------------------------------ PRU-09
def test_pru09_regla_de_residuo_una_vez_por_episodio_y_rearme_al_cambiar_de_signo():
    import detectores
    # tres seguidas fuera de la banda (±2) y con el mismo signo; no se repite; al volver a la banda se rearma
    assert detectores.umbral_confirmacion([5, 6, 7, 8, 0.5, 5, 5, 5], 2) == [(2, 1), (7, 1)]
    # cambio de signo sin pasar por la banda: episodio nuevo (el pulso del arándano justo después de una bajada)
    assert detectores.umbral_confirmacion([-8, -6, -3, 13.6, 14.5, 13.4], 2) == [(2, -1), (5, 1)]
    # los huecos (None, NaN) cuentan como dentro de la banda
    assert detectores.umbral_confirmacion([5, None, 5, 5, float("nan"), 5, 5, 5], 2) == [(7, 1)]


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


# ------------------------------------------------------------------------------------------------ PRU-29
def test_pru29_justo_en_el_umbral_todavia_no_toca_regar():
    """«Regar por debajo de» es estricto en todo el sistema: justo en el umbral, las horas hasta el riego no son 0."""
    assert GemeloSector.horas_hasta([82.0, 81.0, 80.0, 79.5], 80) == 3
    assert GemeloSector.horas_hasta([80.0, 80.0, 80.0], 80) is None
    assert GemeloSector.horas_hasta([79.9, 85.0], 80) == 0
    g = _gemelo(4, humedad=80.0)                                         # el calabacín, justo en su umbral (80 %)
    en_el_umbral = g.lectura(g.ts + timedelta(minutes=10), 80.0)
    assert en_el_umbral["umbral_riego"] == 80
    assert en_el_umbral["horas_hasta_riego"] != 0
    por_debajo = g.lectura(g.ts + timedelta(minutes=10), 79.0)
    assert por_debajo["pico"] is False
    assert por_debajo["horas_hasta_riego"] == 0
    assert "Umbral de riego ya" in g.escenario("sin_riego", horas=72)["resumen"]


# ------------------------------------------------------------------------------------------------ PRU-26
def test_pru26_lo_que_verificar_decide_por_su_cuenta():
    """Lo que verificar.py juzga sin preguntar a nadie: las filas incoherentes de la tabla «Qué hacer» que salieron en
    la primera comprobación con Docker (3-dic-2026), y las que valen; y, desde el 9-dic, que el reloj de la finca se
    mira en la reproducción que toca y no en una fila de la anterior."""
    import threading
    from verificar import Escucha, incoherencias, siguiente_hora
    assert incoherencias({"sector": "sector5", "estado": "2", "accion": "4", "edad": "10", "caducado": "0"})   # Óptimo y «regar ya»
    assert incoherencias({"sector": "sector1", "estado": "6", "accion": "3", "edad": "10", "caducado": "0"})   # «Sin datos» con dato de hace 10 min
    assert incoherencias({"sector": "sector3", "estado": "5", "accion": "4", "edad": "10", "caducado": "0"})   # sonda caída y «regar ya»
    assert incoherencias({"sector": "sector2", "estado": "1", "accion": "4", "edad": "50", "caducado": "1"})   # caducado y propone regar
    assert incoherencias({"sector": "sector4", "estado": "1", "accion": "4", "edad": "10", "caducado": "0"}) == []
    assert incoherencias({"sector": "sector2", "estado": "6", "accion": "3", "edad": "140", "caducado": "1"}) == []
    assert incoherencias({"sector": "sector3", "estado": "5", "accion": "3", "edad": "10", "caducado": "0"}) == []
    assert incoherencias({"sector": "sector1", "estado": "6", "accion": "3", "edad": "", "caducado": ""}) == []   # sin KPI todavía

    # El reloj: con --simulacion llegan primero filas de agosto. «06:00 → 00:00» (9-dic) era una de ellas
    E = Escucha.__new__(Escucha)                         # sin broker: solo la lista de lo recibido
    E.msgs, E.cv = [], threading.Condition()
    meteo = lambda ts: (0.0, "finca/meteo", {"ts": ts}, False, 0)
    E.msgs += [meteo("2025-07-25 00:00:00"), meteo("2025-07-25 00:10:00")]       # agosto, antes del cambio
    m = meteo("2025-07-25 06:00:00")                                              # primera fila de la simulación
    E.msgs.append(m)
    assert siguiente_hora(E, m, 0) is None               # las de agosto no cuentan
    E.msgs.append(meteo("2025-07-25 06:00:00"))
    assert siguiente_hora(E, m, 0) is None               # la misma hora tampoco
    m2 = meteo("2025-07-25 06:10:00")
    E.msgs.append(m2)
    assert siguiente_hora(E, m, 0) is m2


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
    assert any("REQ-0001: falta «pruebas»" in m for m in mal)
    assert any("COMP-99" in m for m in mal)


def test_pru20_las_fichas_siguen_la_plantilla_de_la_guia():
    """Tabla 10.1 de la guía: identificador REQ-nnnn y un lugar de verificación para cada prueba."""
    import trazabilidad
    t = trazabilidad.cargar()
    t["requisitos"][1]["id"] = "REQ-2"
    t["pruebas"]["PRU-01"]["lugar"] = "en algún sitio"
    mal = trazabilidad.comprobar(t)
    assert any("REQ-2: el identificador no tiene la forma REQ-nnnn" in m for m in mal)
    assert any("PRU-01: lugar" in m for m in mal)
    ficha = trazabilidad.fichas(trazabilidad.cargar()).split("####")[1]
    campos = [fila.split("|")[1].strip() for fila in ficha.splitlines() if fila.startswith("| ") and "---" not in fila]
    assert campos[1:9] == ["Identificador", "Enunciado", "Prioridad", "Origen", "Método de verificación",
                           "Lugar de verificación", "Componente asignado", "Estado"]


# ------------------------------------------------------------------------------------------------ PRU-23
# QoS 1 es «al menos una vez»: lo que se publica con QoS 1 (avisos y órdenes) puede llegar repetido.
def test_pru23_un_aviso_repetido_no_se_cuenta_dos_veces():
    h = Historial(sectores=(4,))
    aviso = {"ts": "2025-08-13 07:10:00", "sector": "sector4", "tipo": "regar", "nivel": "decision", "mensaje": "Regar"}
    assert h.alerta(dict(aviso)) is True
    assert h.alerta(dict(aviso)) is False                                # el mismo, entregado otra vez
    assert h.alerta({**aviso, "tipo": "peligro"}) is True                # otro aviso a la misma hora sí cuenta
    assert h.alerta({**aviso, "ts": "2025-08-13 09:00:00"}) is True      # y el mismo tipo en otro momento, también
    assert len(h.alertas) == 3


def test_pru23_una_pregunta_repetida_no_se_apunta_dos_veces(tmp_path):
    from gemelo_servicio import Nucleo
    ruta = tmp_path / "asistente.jsonl"
    nucleo = Nucleo(INFO, registro=Registro(ruta))
    pregunta = {"id": "web-1", "pregunta": "Riega el sector 4"}
    r1 = nucleo.mensaje("finca/cmd/asistente", dict(pregunta))
    r2 = nucleo.mensaje("finca/cmd/asistente", dict(pregunta))          # el mismo mensaje, entregado otra vez
    assert r1[0][1]["registro_n"] == r2[0][1]["registro_n"] == 1
    assert len(ruta.read_text(encoding="utf-8").splitlines()) == 1
    r3 = nucleo.mensaje("finca/cmd/asistente", {"id": "web-2", "pregunta": "Riega el sector 4"})   # otra pregunta
    assert r3[0][1]["registro_n"] == 2
    assert all(m[1]["actua_sobre_la_finca"] is False and m[1]["filtros"]["accion"] is None for m in r1 + r2 + r3)
    assert Registro.verificar(ruta)[0]


def test_pru23_un_escenario_repetido_da_lo_mismo_y_no_cambia_el_gemelo():
    from gemelo_servicio import Nucleo
    nucleo = Nucleo(INFO)
    ts = datetime(2025, 8, 12, 0, 0)
    for i in range(36):                                                  # 6 h de datos para que el gemelo tenga estado
        t = (ts + timedelta(minutes=10 * i)).strftime("%Y-%m-%d %H:%M:%S")
        nucleo.mensaje("finca/meteo", {"ts": t, "temp": 26, "hr": 55, "viento": 8, "radiacion": 0, "presion": 1012, "lluvia": 0})
        nucleo.mensaje("finca/sector4/riego", {"ts": t, "minutos": 0, "litros": 0, "valvula": 0})
        nucleo.mensaje("finca/sector4/suelo", {"ts": t, "humedad": 84 - i // 12})
    orden = {"sector": 4, "escenario": "sin_riego", "horas": 72}
    antes = nucleo.gemelos[4].theta
    a = nucleo.mensaje("finca/cmd/gemelo", dict(orden))
    b = nucleo.mensaje("finca/cmd/gemelo", dict(orden))
    assert a[0][1] == b[0][1] and nucleo.gemelos[4].theta == antes


# ------------------------------------------------------------------------------------------------ PRU-24
# Qué sale del sistema hacia el modelo de lenguaje: el esquema (texto fijo), la fecha y la pregunta. Ningún dato
# de la finca. Y si el proveedor no contesta, responden las reglas y la respuesta lo dice (origen).
def test_pru24_al_modelo_de_lenguaje_solo_le_llegan_el_esquema_la_fecha_y_la_pregunta(monkeypatch, tmp_path):
    import asistente
    from gemelo_servicio import Nucleo
    enviados = []

    class Respuesta:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self):
            return json.dumps({"choices": [{"message": {"content": '{"accion": "consultar", "metrica": "humedad", "sector": "S4", "periodo": "ahora"}'}}]}).encode()

    def falso_urlopen(req, timeout=None):
        enviados.append((req.full_url, json.loads(req.data.decode("utf-8"))))
        return Respuesta()

    monkeypatch.setattr(asistente.urllib.request, "urlopen", falso_urlopen)
    llm = asistente.TraductorLLM("http://llm.local:11434/v1", "modelo-de-prueba")
    nucleo = Nucleo(INFO, registro=Registro(tmp_path / "r.jsonl"), llm=llm)
    for i in range(12):                                                  # la finca tiene datos: humedad 77,7 % en S4
        t = (datetime(2025, 8, 13, 6, 0) + timedelta(minutes=10 * i)).strftime("%Y-%m-%d %H:%M:%S")
        nucleo.mensaje("finca/meteo", {"ts": t, "temp": 24, "hr": 60, "viento": 5, "radiacion": 300, "presion": 1010, "lluvia": 0})
        nucleo.mensaje("finca/sector4/suelo", {"ts": t, "humedad": 77.7})
    pregunta = "¿Qué humedad tiene el calabacín?"
    r = nucleo.mensaje("finca/cmd/asistente", {"id": "p1", "pregunta": pregunta})[0][1]
    assert r["origen"] == "ia" and len(enviados) == 1
    url, cuerpo = enviados[0]
    assert url == "http://llm.local:11434/v1/chat/completions"
    assert [m["role"] for m in cuerpo["messages"]] == ["system", "user"]
    assert cuerpo["messages"][0]["content"] == llm.prompt                # texto fijo: el esquema y sus listas
    assert cuerpo["messages"][1]["content"] == f"Fecha de hoy (hora de la finca): 2025-08-13\n<pregunta_usuario>{pregunta}</pregunta_usuario>"
    assert "77.7" not in json.dumps(cuerpo) and "77,7" not in json.dumps(cuerpo)   # ni una lectura de la finca
    assert set(cuerpo) == {"model", "temperature", "messages"}


def test_pru24_si_el_proveedor_no_contesta_responden_las_reglas(monkeypatch, tmp_path):
    import asistente
    from gemelo_servicio import Nucleo

    def caido(req, timeout=None):
        raise asistente.urllib.error.URLError("proveedor caído")

    monkeypatch.setattr(asistente.urllib.request, "urlopen", caido)
    nucleo = Nucleo(INFO, registro=Registro(tmp_path / "r.jsonl"),
                    llm=asistente.TraductorLLM("http://llm.local:11434/v1", "modelo-de-prueba"))
    r = nucleo.mensaje("finca/cmd/asistente", {"id": "p1", "pregunta": "Riega el sector 4"})[0][1]
    assert r["origen"] == "reglas" and r["actua_sobre_la_finca"] is False and r["filtros"]["accion"] is None


def test_asistente_espera_al_modelo_menos_que_la_pagina():
    """PRU-24 · con un modelo de lenguaje lento, contestan las reglas antes de que la página deje de esperar."""
    import re
    import asistente
    flujo = json.loads((KIT / "node-red" / "flujo_finca_arnesano.json").read_text(encoding="utf-8"))
    web = next(n for n in flujo if n.get("type") == "function" and n.get("name") == "Asistente (web ↔ MQTT)")
    espera_pagina = int(re.search(r"ESPERA_MS\s*=\s*(\d+)", web["func"]).group(1)) / 1000
    base = {"ASISTENTE_LLM_URL": "http://llm.local:11434/v1", "ASISTENTE_LLM_MODELO": "m"}
    assert asistente.TraductorLLM.desde_entorno({}) is None
    assert asistente.TraductorLLM.desde_entorno({"ASISTENTE_LLM_URL": "http://llm.local:11434/v1"}) is None
    llm = asistente.TraductorLLM.desde_entorno(base)
    assert llm.timeout == asistente.ESPERA_LLM and llm.timeout <= espera_pagina - 1
    assert asistente.TraductorLLM.desde_entorno({**base, "ASISTENTE_LLM_ESPERA": "5"}).timeout == 5
    for malo in ("x", "0", "-3"):
        assert asistente.TraductorLLM.desde_entorno({**base, "ASISTENTE_LLM_ESPERA": malo}).timeout == asistente.ESPERA_LLM
