#!/usr/bin/env python3
"""Genera el panel de Grafana «vista para quien decide» (grafana/dashboards/vista_decision.json).

Una fila por sector con lo que hace falta para decidir: estado, qué hacer, cuándo regar, si el dato está al día
y si el gemelo merece confianza. Sigue las reglas de diseño de la S12 (§A8.2): poco, lo importante grande y arriba,
color solo cuando algo pide atención, unidades siempre y la edad del dato junto al valor (R1-R4 del panel técnico).

Uso: python grafana/generar_vista_decision.py   (Grafana lo recarga solo en 30 s; no hace falta reiniciar)
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TECNICO = AQUI / "dashboards" / "gemelo_finca.json"
SALIDA = AQUI / "dashboards" / "vista_decision.json"
DS = {"type": "influxdb", "uid": "finca-influx"}

NOMBRE = {"sector1": "S1 · Tomate", "sector2": "S2 · Tomate", "sector3": "S3 · Tomate en maceta",
          "sector4": "S4 · Calabacín", "sector5": "S5 · Arándano", "todos": "Toda la finca"}
ESTADOS = [("Peligro", "#A4501B"), ("Estrés", "#D9925F"), ("Óptimo", "#5E9E6E"), ("Exceso", "#8DB6E6"),
           ("Saturación", "#2B6CB0"), ("Sonda caída", "#5E6660"), ("Sin datos", "#5E6660")]
ACCIONES = [("Nada que hacer", "transparent"), ("Regar en las próximas 6 h", "#2B6CB0"),
            ("No regar: sobra agua", "#8DB6E6"), ("Revisar la sonda: no decidir con este dato", "#5E6660"),
            ("Regar ya", "#C2410C")]
TIPOS = {
    "regar": "Regar", "peligro": "Bajo el punto de marchitez", "riego_sin_efecto": "Riego sin efecto",
    "sonda_caida": "Sonda caída", "sonda_recuperada": "La sonda vuelve a medir", "sonda_congelada": "Sonda congelada",
    "sin_datos": "Sin datos", "datos_recuperados": "Vuelven los datos", "red_caida": "Red caída",
    "red_recuperada": "Vuelve la red", "gemelo_sube": "Sube más de lo esperado", "gemelo_baja": "Baja más de lo esperado",
    "gemelo_sube_1h": "Subida brusca en 1 h", "gemelo_baja_1h": "Bajada brusca en 1 h",
}

# ------------------------------------------------------------------------------------------------ consultas Flux
FLUX_NOMBRE = ('nombre = (s) => if s == "sector1" then "S1 · Tomate" else if s == "sector2" then "S2 · Tomate"\n'
               '    else if s == "sector3" then "S3 · Tomate en maceta" else if s == "sector4" then "S4 · Calabacín"\n'
               '    else if s == "sector5" then "S5 · Arándano" else s\n')

# Última lectura de cada campo por sector, en formato largo (sector, _field, _value) para juntarlo todo después.
# Las filas «zz» garantizan que existen todas las columnas aunque falte algún dato (se quitan al final).
FLUX_BASE = '''import "array"

desde = v.timeRangeStart
hasta = v.timeRangeStop
ultimo = (tables=<-, campo) => tables
    |> group(columns: ["sector"])
    |> sort(columns: ["_time"])
    |> last()
    |> map(fn: (r) => ({sector: r.sector, _field: campo, _value: float(v: r._value)}))
// Lo mismo, pero se queda con la hora del último punto (en nanosegundos) en vez de con su valor
cuando = (tables=<-, campo) => tables
    |> group(columns: ["sector"])
    |> sort(columns: ["_time"])
    |> last()
    |> map(fn: (r) => ({sector: r.sector, _field: campo, _value: float(v: int(v: r._time))}))
leer = (m, f) => from(bucket: "finca")
    |> range(start: desde, stop: hasta)
    |> filter(fn: (r) => r._measurement == m and r._field == f)

humedad = leer(m: "suelo", f: "humedad") |> ultimo(campo: "humedad")
t_hum = leer(m: "suelo", f: "humedad") |> cuando(campo: "t_hum")
clase = leer(m: "suelo", f: "clase") |> ultimo(campo: "clase")
estres = leer(m: "kpi", f: "horas_estres_24h") |> ultimo(campo: "estres")
disp = leer(m: "kpi", f: "disponibilidad_24h") |> ultimo(campo: "disp")
hab = leer(m: "kpi", f: "habilidad_7d") |> ultimo(campo: "hab")
caducado = leer(m: "kpi", f: "caducado") |> ultimo(campo: "caducado")
edad = leer(m: "kpi", f: "edad_dato_min") |> ultimo(campo: "edad")

// Fallos del aparato. El aviso dice cuándo empezó el fallo; que siga en pie lo deciden los datos (más abajo):
// la vuelta de una sonda no siempre trae su propio aviso (puede venir dentro de «vuelven a llegar datos de 5
// sectores») y un aviso de una sesión anterior no debe mandar sobre lo que llega ahora.
// Se buscan desde el principio porque el de la sonda del S3 sale una sola vez.
alertas = from(bucket: "finca")
    |> range(start: 0, stop: hasta)
    |> filter(fn: (r) => r._measurement == "alerta" and r._field == "mensaje")
sonda = alertas
    |> filter(fn: (r) => r.tipo == "sonda_caida" or r.tipo == "sonda_recuperada")
    |> group(columns: ["sector"])
    |> sort(columns: ["_time"])
    |> last()
    |> map(fn: (r) => ({sector: r.sector, _field: "sonda", _value: if r.tipo == "sonda_caida" then 1.0 else 0.0}))
t_sin = alertas
    |> filter(fn: (r) => r.tipo == "sin_datos")
    |> cuando(campo: "t_sin")

// Gemelo: si no hay horas_hasta_riego en su último punto es que faltan más de 72 h (no se guarda el nulo)
gem = from(bucket: "finca")
    |> range(start: desde, stop: hasta)
    |> filter(fn: (r) => r._measurement == "gemelo")
    |> filter(fn: (r) => r._field == "medida" or r._field == "horas_hasta_riego" or r._field == "prevision_24h")
    |> group(columns: ["sector"])
    |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
    |> sort(columns: ["_time"])
    |> last(column: "medida")
regar = gem |> map(fn: (r) => ({sector: r.sector, _field: "regar", _value: if exists r.horas_hasta_riego then float(v: r.horas_hasta_riego) else 999.0}))
en24 = gem |> filter(fn: (r) => exists r.prevision_24h) |> map(fn: (r) => ({sector: r.sector, _field: "en24", _value: float(v: r.prevision_24h)}))
// pico = 1: la última lectura es un salto que el gemelo aún no ha dado por bueno (espera a la siguiente)
pico = leer(m: "gemelo", f: "pico") |> ultimo(campo: "pico")

relleno = array.from(rows: [
    {sector: "zz", _field: "humedad", _value: 0.0}, {sector: "zz", _field: "clase", _value: 0.0},
    {sector: "zz", _field: "estres", _value: 0.0}, {sector: "zz", _field: "disp", _value: 0.0},
    {sector: "zz", _field: "hab", _value: 0.0}, {sector: "zz", _field: "caducado", _value: 0.0},
    {sector: "zz", _field: "edad", _value: 0.0}, {sector: "zz", _field: "sonda", _value: 0.0},
    {sector: "zz", _field: "t_sin", _value: 0.0}, {sector: "zz", _field: "t_hum", _value: 0.0},
    {sector: "zz", _field: "pico", _value: 0.0},
    {sector: "zz", _field: "regar", _value: 0.0}, {sector: "zz", _field: "en24", _value: 0.0},
]) |> group(columns: ["sector"])

tabla = union(tables: [relleno, humedad, t_hum, clase, estres, disp, hab, caducado, edad, sonda, t_sin, pico, regar, en24])
    |> group()
    |> pivot(rowKey: ["sector"], columnKey: ["_field"], valueColumn: "_value")
    |> filter(fn: (r) => r.sector != "zz" and r.sector != "todos")
    |> map(fn: (r) => {
        cad = if exists r.caducado then r.caducado else 0.0
        hum = if exists r.humedad then r.humedad else -1.0
        llego = if exists r.t_hum then r.t_hum else 0.0
        aviso = if exists r.t_sin then r.t_sin else 0.0
        // «Sin datos»: hubo aviso y no ha llegado ninguna lectura después
        callada = aviso > 0.0 and aviso >= llego
        // «Sonda caída»: hubo aviso y la sonda sigue marcando 0 %
        caida = (if exists r.sonda then r.sonda else 0.0) == 1.0 and hum == 0.0
        estado = if callada then 6.0 else if caida then 5.0 else if exists r.clase then r.clase else 6.0
        // Salto sin confirmar: la previsión del gemelo es todavía la de antes del salto y no cuenta
        salto = (if exists r.pico then r.pico else 0.0) == 1.0
        horas = if salto then 999.0 else if exists r.regar then r.regar else 999.0
        accion = if callada or caida or cad == 1.0 or estado == 6.0 then 3.0
            else if estado == 0.0 or horas == 0.0 then 4.0
            else if horas <= 6.0 then 1.0
            else if estado == 3.0 or estado == 4.0 then 2.0
            else 0.0
        return {r with estado: estado, accion: accion, regar: if salto then -1.0 else r.regar, en24: if salto then -1.0 else r.en24}
    })
'''

Q_TABLA = FLUX_BASE + '''
tabla
    |> keep(columns: ["sector", "estado", "accion", "humedad", "regar", "en24", "estres", "disp", "hab", "edad", "caducado"])
    |> sort(columns: ["sector"])
'''

Q_ULTIMA = '''from(bucket: "finca")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "kpi" and r._field == "ultima_lectura")
    |> group(columns: ["sector"])
    |> sort(columns: ["_time"])
    |> last()
    |> group()
    |> keep(columns: ["sector", "_value"])
    |> rename(columns: {_value: "ultima_lectura"})
    |> sort(columns: ["sector"])
'''

Q_ESTADO = FLUX_BASE + FLUX_NOMBRE + '''
tabla
    |> map(fn: (r) => ({nombre: nombre(s: r.sector), _time: hasta, _value: r.estado}))
    |> group(columns: ["nombre"])
'''

Q_AVISOS = '''from(bucket: "finca")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "alerta" and r._field == "mensaje")
    |> filter(fn: (r) => r.nivel == "alarma" or r.nivel == "decision")
    |> group()
    |> sort(columns: ["_time"], desc: true)
    |> limit(n: 25)
    |> keep(columns: ["_time", "sector", "tipo", "nivel", "_value"])
    |> rename(columns: {_value: "mensaje"})
'''

Q_LITROS = FLUX_NOMBRE + '''
from(bucket: "finca")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "riego" and r._field == "litros")
    |> group(columns: ["sector"])
    |> sum()
    |> map(fn: (r) => ({nombre: nombre(s: r.sector), _value: float(v: r._value)}))
    |> group(columns: ["nombre"])
'''


# ------------------------------------------------------------------------------------------------ ayudas
def objetivo(ref, consulta):
    return {"refId": ref, "datasource": DS, "query": consulta}


# De dónde salen los datos: el reproductor lo dice por finca/origen y Node-RED lo guarda (measurement «origen»).
# 0 = registro real de la finca · 1 = simulación (finca simulada con riego automático, python/finca_simulada.py)
TITULO_ORIGEN = "De dónde salen los datos que se ven"
Q_ORIGEN = '''from(bucket: "finca")
    |> range(start: -30d)
    |> filter(fn: (r) => r._measurement == "origen" and r._field == "simulacion")
    |> group()
    |> sort(columns: ["_time"])
    |> last()
    |> keep(columns: ["_time", "_value"])'''


def panel_origen():
    """Franja de arriba de los dos tableros: lo simulado no se enseña nunca sin decir que lo es."""
    return {
        "type": "stat", "title": TITULO_ORIGEN, "datasource": DS,
        "gridPos": {"x": 0, "y": 0, "w": 24, "h": 2},
        "description": "El botón que arranca la reproducción en Node-RED dice de dónde salen los datos: el registro real "
                       "de la finca o la finca simulada con riego automático (un escenario ficticio, no datos de la finca).",
        "targets": [objetivo("A", Q_ORIGEN)],
        "fieldConfig": {"defaults": {
            "noValue": "Sin dato: arranca una reproducción en Node-RED", "color": {"mode": "thresholds"},
            "thresholds": {"mode": "absolute", "steps": [{"color": "#5E6660", "value": None}, {"color": "#B7791F", "value": 1}]},
            "mappings": [{"type": "value", "options": {
                "0": {"text": "Registro real de la finca", "color": "#5E6660", "index": 0},
                "1": {"text": "SIMULACIÓN · riego automático ficticio · no son datos de la finca", "color": "#B7791F", "index": 1}}}]},
            "overrides": []},
        "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                    "colorMode": "background", "graphMode": "none", "textMode": "value", "justifyMode": "center",
                    "orientation": "auto", "wideLayout": True, "text": {"valueSize": 22}},
    }


def mapa_valores(pares, colores=True):
    """[(texto, color), …] indexado por 0, 1, 2… → mapeo de valores de Grafana."""
    opciones = {}
    for i, (texto, color) in enumerate(pares):
        o = {"text": texto, "index": i}
        if colores and color:
            o["color"] = color
        opciones[str(i)] = o
    return [{"type": "value", "options": opciones}]


def mapa_texto(dic, colores=None):
    opciones = {}
    for i, (k, v) in enumerate(dic.items()):
        o = {"text": v, "index": i}
        if colores and k in colores:
            o["color"] = colores[k]
        opciones[k] = o
    return [{"type": "value", "options": opciones}]


def columna(nombre, titulo, *props):
    return {"matcher": {"id": "byName", "options": nombre},
            "properties": [{"id": "displayName", "value": titulo}, *props]}


def umbrales(*pasos):
    return {"id": "thresholds", "value": {"mode": "absolute", "steps": [{"color": c, "value": v} for c, v in pasos]}}


TEXTO_COLOR = {"id": "custom.cellOptions", "value": {"type": "color-text"}}
FONDO_COLOR = {"id": "custom.cellOptions", "value": {"type": "color-background", "mode": "basic"}}


# ------------------------------------------------------------------------------------------------ paneles
def paneles():
    tecnico = json.loads(TECNICO.read_text(encoding="utf-8"))
    r4 = {p["id"]: p for p in tecnico["panels"] if p["id"] in (2, 3)}   # mismas consultas R4 que el panel técnico

    texto = {
        "type": "text", "title": "", "gridPos": {"x": 0, "y": 0, "w": 24, "h": 3},
        "options": {"mode": "markdown", "content": (
            "**Para quien decide.** Una fila por sector: en qué estado está, qué conviene hacer, cuándo habrá que regar "
            "y si te puedes fiar del dato. El color solo aparece cuando algo pide atención; lo normal se queda en gris (S12 §A8.2).\n\n"
            "Rango por defecto: la última hora (demo en vivo). El detalle técnico está en el panel **Gemelo del riego**; "
            "la maqueta 3D, en `visor/gemelo_3d.html`. **Si una fila dice «Revisar la sonda», no se decide con ese sector.**")},
    }

    estado = {
        "type": "stat", "title": "Estado de cada sector ahora", "datasource": DS,
        "gridPos": {"x": 0, "y": 3, "w": 18, "h": 5},
        "description": "Clase agronómica de la última lectura válida (umbrales del README del dataset). Si la sonda "
                       "está caída o no llegan datos, eso manda: un fallo del aparato no es un estado del cultivo (S12 §A7.5).",
        "targets": [objetivo("A", Q_ESTADO)],
        "fieldConfig": {"defaults": {
            "displayName": "${__field.labels.nombre}", "noValue": "sin datos", "decimals": 0,
            "color": {"mode": "thresholds"},
            "thresholds": {"mode": "absolute", "steps": [{"color": "#5E6660", "value": None}]},
            "mappings": mapa_valores(ESTADOS)}, "overrides": []},
        "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                    "colorMode": "background", "graphMode": "none", "textMode": "value_and_name",
                    "justifyMode": "center", "orientation": "auto", "wideLayout": True,
                    "text": {"titleSize": 16, "valueSize": 30}},
    }

    servicio = json.loads(json.dumps(r4[2]))
    servicio.update({"gridPos": {"x": 18, "y": 3, "w": 3, "h": 5}, "title": "Gemelo (R4)"})
    llega = json.loads(json.dumps(r4[3]))
    llega.update({"gridPos": {"x": 21, "y": 3, "w": 3, "h": 5}, "title": "Último dato hace (R4)"})

    tabla = {
        "type": "table", "title": "Qué hacer en cada sector", "datasource": DS,
        "gridPos": {"x": 0, "y": 8, "w": 24, "h": 8},
        "description": "«Regar en»: horas hasta quedar por debajo del umbral de riego si no se riega (previsión del gemelo). "
                       "«Qué hacer»: revisar la sonda si está caída, sin datos o caducada; regar ya si está en peligro o bajo "
                       "el umbral; regar en las próximas 6 h; no regar si sobra agua. «Sin datos» dura hasta que llega una "
                       "lectura posterior al aviso, y «Sonda caída», mientras la sonda siga en 0 %. Si la última lectura es un "
                       "salto que el gemelo aún no ha confirmado, la previsión se deja en blanco (—) hasta la siguiente. "
                       "R1: 30 min de edad máxima · R2: hora de la finca del último dato · R3: «CADUCADO» en rojo.",
        "targets": [objetivo("A", Q_TABLA), objetivo("B", Q_ULTIMA)],
        "transformations": [
            {"id": "joinByField", "options": {"byField": "sector", "mode": "outer"}},
            {"id": "organize", "options": {"indexByName": {
                "sector": 0, "estado": 1, "accion": 2, "humedad": 3, "regar": 4, "en24": 5, "estres": 6,
                "disp": 7, "hab": 8, "ultima_lectura": 9, "edad": 10, "caducado": 11}}},
        ],
        "fieldConfig": {
            "defaults": {"custom": {"align": "center", "cellOptions": {"type": "auto"}}, "noValue": "—"},
            "overrides": [
                columna("sector", "Sector", {"id": "mappings", "value": mapa_texto(NOMBRE)},
                        {"id": "custom.align", "value": "left"}, {"id": "custom.width", "value": 190}),
                columna("estado", "Estado", FONDO_COLOR, {"id": "mappings", "value": mapa_valores(ESTADOS)},
                        {"id": "custom.width", "value": 130}),
                columna("accion", "Qué hacer", FONDO_COLOR, {"id": "mappings", "value": mapa_valores(ACCIONES)},
                        {"id": "custom.align", "value": "left"}, {"id": "custom.width", "value": 330}),
                columna("humedad", "Humedad (%)", {"id": "decimals", "value": 0}),
                columna("regar", "Regar en", {"id": "decimals", "value": 0}, {"id": "unit", "value": "h"},
                        {"id": "mappings", "value": [{"type": "value", "options": {
                            "999": {"text": "más de 72 h", "index": 0}, "0": {"text": "ya", "index": 1},
                            "-1": {"text": "—", "color": "text", "index": 2}}}]},
                        TEXTO_COLOR, umbrales(("#2B6CB0", None), ("text", 6.01))),
                columna("en24", "Dentro de 24 h (%)", {"id": "decimals", "value": 0},
                        {"id": "mappings", "value": [{"type": "value", "options": {"-1": {"text": "—", "index": 0}}}]}),
                columna("estres", "Horas de estrés (24 h)", {"id": "decimals", "value": 0}, TEXTO_COLOR,
                        umbrales(("text", None), ("#B86A2E", 6))),
                columna("disp", "Datos que llegan (24 h, %)", {"id": "decimals", "value": 0}, TEXTO_COLOR,
                        umbrales(("#B86A2E", None), ("text", 90))),
                columna("hab", "Habilidad del gemelo (7 d)", {"id": "decimals", "value": 2}, TEXTO_COLOR,
                        umbrales(("#B86A2E", None), ("text", 0.1))),
                columna("ultima_lectura", "Último dato (hora de la finca)"),
                columna("edad", "Edad (min)", {"id": "decimals", "value": 0}, TEXTO_COLOR,
                        umbrales(("text", None), ("red", 30.5))),
                columna("caducado", "¿Al día?", FONDO_COLOR, {"id": "mappings", "value": [{"type": "value", "options": {
                    "0": {"text": "al día", "color": "transparent", "index": 0},
                    "1": {"text": "CADUCADO", "color": "red", "index": 1}}}]}),
            ]},
        "options": {"showHeader": True, "cellHeight": "md", "footer": {"show": False}},
    }

    avisos = {
        "type": "table", "title": "Avisos que piden una decisión (alarmas y decisiones)", "datasource": DS,
        "gridPos": {"x": 0, "y": 16, "w": 16, "h": 10},
        "description": "Solo alarmas y decisiones. Los avisos del residuo (subidas y bajadas raras) están en el panel técnico.",
        "targets": [objetivo("A", Q_AVISOS)],
        "transformations": [{"id": "organize", "options": {"indexByName": {"_time": 0, "sector": 1, "nivel": 2, "tipo": 3, "mensaje": 4}}}],
        "fieldConfig": {"defaults": {"custom": {"align": "left", "cellOptions": {"type": "auto"}}}, "overrides": [
            columna("_time", "Cuándo", {"id": "custom.width", "value": 170}),
            columna("sector", "Sector", {"id": "mappings", "value": mapa_texto(NOMBRE)}, {"id": "custom.width", "value": 170}),
            columna("nivel", "Nivel", FONDO_COLOR, {"id": "custom.width", "value": 100},
                    {"id": "mappings", "value": mapa_texto({"alarma": "Alarma", "decision": "Decisión"},
                                                           {"alarma": "#C2410C", "decision": "#2B6CB0"})}),
            columna("tipo", "Qué pasa", {"id": "mappings", "value": mapa_texto(TIPOS)}, {"id": "custom.width", "value": 210}),
            columna("mensaje", "Detalle"),
        ]},
        "options": {"showHeader": True, "cellHeight": "sm", "footer": {"show": False}},
    }

    litros = {
        "type": "bargauge", "title": "Litros de riego en el registro (minutos × caudal nominal)", "datasource": DS,
        "gridPos": {"x": 16, "y": 16, "w": 8, "h": 10},
        "description": "Suma de los litros del registro de riego por sector. No hay caudalímetro: son minutos de válvula abierta por el "
                       "caudal nominal. Al registro le faltan los riegos de menos de 15 minutos: el 89 % del agua del arándano (S5) y "
                       "el 48 % de la del calabacín (S4), según la telemetría en bruto de las válvulas (docs/06, apartado 6.8).",
        "targets": [objetivo("A", Q_LITROS)],
        "fieldConfig": {"defaults": {"displayName": "${__field.labels.nombre}", "unit": "suffix: L", "decimals": 0,
                                     "min": 0, "noValue": "0 L", "color": {"mode": "fixed", "fixedColor": "#2B6CB0"}},
                        "overrides": []},
        "options": {"orientation": "horizontal", "displayMode": "basic", "showUnfilled": True, "valueMode": "text",
                    "namePlacement": "top", "sizing": "auto", "minVizHeight": 16, "maxVizHeight": 30,
                    "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}},
    }

    lista = [texto, estado, servicio, llega, tabla, avisos, litros]
    for i, p in enumerate(lista, start=1):
        p["id"] = i
        p["gridPos"]["y"] += 2                       # sitio para la franja del origen
    origen = panel_origen()
    origen["id"] = len(lista) + 1
    return [origen] + lista


def main():
    tablero = {
        "uid": "finca-decision", "title": "Finca de Arnesano · vista para quien decide",
        "tags": ["finca", "gemelo", "riego", "decision"], "timezone": "browser", "schemaVersion": 39, "version": 1,
        "editable": True, "graphTooltip": 0, "refresh": "5s", "time": {"from": "now-1h", "to": "now"},
        "links": [{"title": "Detalle técnico: Gemelo del riego", "type": "link", "url": "/d/finca-gemelo",
                   "icon": "dashboard", "targetBlank": False, "keepTime": True}],
        "templating": {"list": []}, "annotations": {"list": []},
        "panels": paneles(),
    }
    SALIDA.write_text(json.dumps(tablero, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # enlace de vuelta en el panel técnico
    tecnico = json.loads(TECNICO.read_text(encoding="utf-8"))
    enlace = {"title": "Vista para quien decide", "type": "link", "url": "/d/finca-decision",
              "icon": "dashboard", "targetBlank": False, "keepTime": True}
    cambia = False
    if not any(l.get("url") == enlace["url"] for l in tecnico.get("links", [])):
        tecnico.setdefault("links", []).append(enlace)
        cambia = True
    # la misma franja del origen, arriba del panel técnico (se añade una vez)
    if not any(p.get("title") == TITULO_ORIGEN for p in tecnico["panels"]):
        for p in tecnico["panels"]:
            p["gridPos"]["y"] += 2
        origen = panel_origen()
        origen["id"] = max(p["id"] for p in tecnico["panels"]) + 1
        tecnico["panels"].insert(0, origen)
        cambia = True
    else:                                            # ya está: se deja al día
        for i, p in enumerate(tecnico["panels"]):
            if p.get("title") == TITULO_ORIGEN:
                nuevo = panel_origen()
                nuevo["id"] = p["id"]
                if nuevo != p:
                    tecnico["panels"][i], cambia = nuevo, True
    if cambia:
        TECNICO.write_text(json.dumps(tecnico, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Escrito {SALIDA.relative_to(AQUI.parent)} ({len(tablero['panels'])} paneles)")


if __name__ == "__main__":
    main()
