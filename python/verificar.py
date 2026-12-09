#!/usr/bin/env python3
"""Comprueba la cadena entera del gemelo, punto por punto: broker → sensores → sombra digital → gemelo →
órdenes → asistente → InfluxDB → Grafana → avisos por correo. Dice qué funciona y qué no, y deja el resultado
en un fichero.

Con Docker en marcha, desde la carpeta del kit (no hay que instalar nada: se ejecuta dentro del contenedor):

    docker compose exec gemelo python verificar.py                 comprobación normal (unos 30 s)
    docker compose exec gemelo python verificar.py --con-fallo     además provoca una caída de red y mira que se avise
    docker compose exec gemelo python verificar.py --simulacion    lo mismo, con la finca simulada con riego automático
                                                                   (para lo que hubiera y la arranca desde el principio)

Fuera de Docker (con paho-mqtt instalado): python python/verificar.py --local
Si la reproducción no está en marcha, la arranca (▶ Demo: agosto). Termina con código 0 si todo va bien.
"""
import argparse
import base64
import csv
import io
import json
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from version import VERSION

SIN_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
MEDIDAS = ("crudo", "suelo", "riego", "meteo", "gemelo", "kpi")   # las que deben tener puntos recientes con la demo en marcha
ESTADOS = {0: "Peligro", 1: "Estrés", 2: "Óptimo", 3: "Exceso", 4: "Saturación", 5: "Sonda caída", 6: "Sin datos"}
ACCIONES = {0: "nada que hacer", 1: "regar en las próximas 6 h", 2: "no regar: sobra agua", 3: "revisar la sonda: no decidir con este dato", 4: "regar ya"}
FUNCIONES = ("Publicar como sensores", "Guardar en bruto (lago)", "Validar sonda", "Estado agronómico", "Reglas de alerta",
             "Vigilante de sondas", "Alarma de residuo", "Guardar KPI", "Fallos provocados", "Registrar origen")
ORIGENES = {"registro": "registro real de la finca",
            "simulacion": "SIMULACIÓN: finca simulada con riego automático (no son datos de la finca)"}
TITULO_ORIGEN = "De dónde salen los datos que se ven"          # la franja de arriba de los dos paneles de Grafana


class Informe:
    def __init__(self):
        self.lineas, self.bien, self.mal, self.avisos = [], 0, 0, 0

    def decir(self, texto=""):
        print(texto, flush=True)
        self.lineas.append(texto)

    def bloque(self, titulo):
        self.decir(f"\n {titulo}")

    def punto(self, ok, texto, detalle=""):
        self.bien += bool(ok)
        self.mal += not ok
        self.decir(f"   {'✔' if ok else '✘'} {texto}{' — ' + detalle if detalle else ''}")
        return bool(ok)

    def aviso(self, texto):
        self.avisos += 1
        self.decir(f"   · {texto}")


def http(url, datos=None, cabeceras=None, timeout=10, metodo=None):
    """Devuelve (código, texto). Código 0 si no se pudo conectar."""
    req = urllib.request.Request(url, data=datos, headers=cabeceras or {}, method=metodo)
    try:
        with SIN_PROXY.open(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        return 0, str(getattr(e, "reason", e))


def http_con_espera(url, vale, segundos=40, **kw):
    """Como http(), pero si el servicio aún está arrancando (recién reiniciado) lo vuelve a intentar un rato."""
    fin = time.time() + segundos
    while True:
        codigo, texto = http(url, **kw)
        if vale(codigo, texto) or time.time() >= fin:
            return codigo, texto
        time.sleep(3)


class Escucha:
    """Se suscribe a finca/# y guarda lo que llega: los retenidos y lo que se publique mientras dura la comprobación."""

    def __init__(self, broker, puerto):
        import paho.mqtt.client as mqtt
        self.msgs, self.cv, self.conectado = [], threading.Condition(), False
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"verificar-{os.getpid()}")
        self.c.on_connect = self._conectar
        self.c.on_message = self._mensaje
        self.c.connect(broker, puerto, 30)
        self.c.loop_start()

    def _conectar(self, c, u, flags, rc, props=None):
        self.conectado = True
        c.subscribe("finca/#", qos=1)

    def _mensaje(self, c, u, m):
        try:
            p = json.loads(m.payload.decode("utf-8"))
        except ValueError:
            p = None
        with self.cv:
            self.msgs.append((time.time(), m.topic, p, bool(m.retain), m.qos))
            self.cv.notify_all()

    def marca(self):
        with self.cv:
            return len(self.msgs)

    def esperar(self, cond, desde=0, timeout=10):
        fin, i = time.time() + timeout, desde
        with self.cv:
            while True:
                while i < len(self.msgs):
                    if cond(self.msgs[i][1], self.msgs[i][2]):
                        return self.msgs[i]
                    i += 1
                if time.time() >= fin:
                    return None
                self.cv.wait(0.3)

    def todos(self, cond, desde=0):
        with self.cv:
            return [m for m in self.msgs[desde:] if cond(m[1], m[2])]

    def publicar(self, topic, payload, qos=1):
        self.c.publish(topic, json.dumps(payload, ensure_ascii=False), qos=qos)


def consulta_flux(influx, token, org, flux):
    """Ejecuta una consulta Flux y devuelve (filas, error). Cada fila es un dict columna → texto."""
    codigo, texto = http(f"{influx}/api/v2/query?org={urllib.parse.quote(org)}", flux.encode("utf-8"),
                         {"Authorization": f"Token {token}", "Content-Type": "application/vnd.flux", "Accept": "application/csv"},
                         timeout=30)
    if codigo != 200:
        try:
            texto = json.loads(texto).get("message", texto)
        except ValueError:
            pass
        return [], f"HTTP {codigo}: {str(texto).strip()[:300]}"
    filas, cab = [], None
    for linea in csv.reader(io.StringIO(texto)):
        if not linea or (linea[0] or "").startswith("#"):
            cab = None if not linea else cab          # una línea en blanco separa tablas
            continue
        if cab is None:
            cab = linea
            continue
        filas.append(dict(zip(cab, linea)))
    return filas, None


def hace_segundos(hora):
    """Segundos desde una hora RFC3339 de InfluxDB («2026-12-08T06:35:10.123456789Z»), o None."""
    try:
        base, _, frac = str(hora).rstrip("Z").partition(".")
        t = datetime.fromisoformat(base + ("." + frac[:6] if frac else "")).replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t).total_seconds()
    except ValueError:
        return None


def por_que_se_contradice(influx, token, org, sector):
    """Cuando la tabla «Qué hacer» se contradice: de qué hora es cada dato que junta. La humedad y la previsión del
    gemelo llegan a InfluxDB por caminos distintos; si la previsión es mucho más vieja que la humedad, la tabla
    está juntando la lectura de ahora con lo que el gemelo dijo de otra (de una prueba anterior, por ejemplo)."""
    hum, e1 = consulta_flux(influx, token, org, f'''from(bucket: "finca") |> range(start: -1h)
    |> filter(fn: (r) => r._measurement == "suelo" and r._field == "humedad" and r.sector == "{sector}")
    |> group() |> sort(columns: ["_time"]) |> last()''')
    gem, e2 = consulta_flux(influx, token, org, f'''from(bucket: "finca") |> range(start: -1h)
    |> filter(fn: (r) => r._measurement == "gemelo" and r.sector == "{sector}")
    |> filter(fn: (r) => r._field == "medida" or r._field == "horas_hasta_riego" or r._field == "pico")
    |> group() |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
    |> sort(columns: ["_time"]) |> last(column: "medida")''')
    n_gem, e3 = consulta_flux(influx, token, org, f'''from(bucket: "finca") |> range(start: -1m)
    |> filter(fn: (r) => r._measurement == "gemelo" and r._field == "medida" and r.sector == "{sector}")
    |> group() |> count()''')
    if e1 or e2 or not hum or not gem:
        return f"no he podido ver de qué hora es cada dato ({e1 or e2 or 'sin puntos en la última hora'})", None
    a, b = hace_segundos(hum[-1].get("_time")), hace_segundos(gem[-1].get("_time"))
    g = gem[-1]
    n = int(float(n_gem[-1].get("_value") or 0)) if n_gem and not e3 else None
    texto = (f"la fila junta la humedad {hum[-1].get('_value')} % de hace {a:.0f} s con el punto del gemelo de hace {b:.0f} s "
             f"(medida {g.get('medida')} %, horas hasta regar {g.get('horas_hasta_riego') or 'más de 72'}, pico {g.get('pico') or '0'}); "
             f"puntos del gemelo de {sector} en el último minuto: {n if n is not None else '?'}") if a is not None and b is not None else "no he podido leer de qué hora es cada dato"
    vieja = a is not None and b is not None and b - a > 30
    return texto, vieja


def siguiente_hora(E, m, segundos=6):
    """La siguiente fila de meteorología con otra hora de la finca, de las que llegan DESPUÉS de m.

    Antes se buscaba entre todo lo recibido. Con --simulacion eso incluye las filas de agosto de antes del cambio,
    y el 9-dic-2026 «el reloj de la finca avanza» salió bien con «06:00 → 00:00»: una fila de agosto, hacia atrás.
    """
    with E.cv:
        i = next((k + 1 for k in range(len(E.msgs) - 1, -1, -1) if E.msgs[k] is m), len(E.msgs))
    return E.esperar(lambda t, p: t == "finca/meteo" and isinstance(p, dict) and p.get("ts") != m[2].get("ts"), i, segundos)


def esperar_lecturas(E, segundos=25):
    """Espera a que estén llegando lecturas de suelo de 3 sectores o más (en el último segundo: 5 filas de demo).

    Devuelve los segundos que ha esperado, o None si no han llegado. Tras la primera lectura deja medio segundo
    (dos o tres filas) para que el vigilante de Node-RED dé la red por recuperada."""
    t0 = time.time()
    while time.time() - t0 < segundos:
        ahora = time.time()
        recientes = {m[1].split("/")[1] for m in E.todos(lambda t, p: t.endswith("/suelo")) if ahora - m[0] <= 1.0 and not m[3]}
        if len(recientes) >= 3:
            esperado = time.time() - t0
            if esperado > 1:
                time.sleep(0.5)
            return esperado
        time.sleep(0.25)
    return None


def incoherencias(fila):
    """Lo que no puede salir junto en una fila de la tabla «Qué hacer». Devuelve frases (lista vacía = fila coherente).

    Sale de la primera comprobación con Docker (3-dic-2026): la tabla decía «Sin datos» de un sector cuyo último
    dato tenía 10 min, y «Óptimo» junto a «regar ya». Ninguna de las 53 comprobaciones de entonces lo miraba.
    """
    def n(k):
        try:
            return float(fila.get(k))
        except (TypeError, ValueError):
            return None
    estado, accion, edad, caducado = n("estado"), n("accion"), n("edad"), n("caducado")
    mal = []
    if estado in (2, 3, 4) and accion == 4:
        mal.append(f"dice «{ESTADOS[estado]}» y a la vez «regar ya»")
    if estado in (5, 6) and accion != 3:
        mal.append(f"dice «{ESTADOS[estado]}» y no manda revisar la sonda")
    if caducado == 1 and accion != 3:
        mal.append("el dato está caducado y aun así propone una acción")
    if estado == 6 and caducado == 0 and edad is not None and edad <= 30:
        mal.append(f"dice «Sin datos» y su último dato tiene {edad:.0f} min")
    return mal


def con_rango(flux, sector="sector4"):
    """Lo que hace Grafana antes de mandar la consulta: pone el rango de tiempo (v) y las variables."""
    flux = flux.replace("${sector}", sector)
    lineas = flux.split("\n")
    imp = [l for l in lineas if l.startswith("import ")]
    resto = [l for l in lineas if not l.startswith("import ")]
    v = "v = {timeRangeStart: -1h, timeRangeStop: now(), windowPeriod: 10s}"
    return "\n".join(imp + [v] + resto)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--local", action="store_true", help="fuera de Docker: todo en localhost")
    ap.add_argument("--broker"), ap.add_argument("--nodered"), ap.add_argument("--influx"), ap.add_argument("--grafana")
    ap.add_argument("--avisos", help="página del servicio de avisos por correo (por defecto, http://avisos:8090)")
    ap.add_argument("--token", default=os.environ.get("INFLUX_TOKEN", "lab-finca-token-0001"))
    ap.add_argument("--org", default="lab")
    ap.add_argument("--grafana-usuario", default="lab:lab-finca-2026")
    ap.add_argument("--con-fallo", action="store_true", help="provoca una caída de red (botón ⚡) y comprueba el aviso y la vuelta")
    ap.add_argument("--simulacion", action="store_true",
                    help="arranca la finca simulada con riego automático (para lo que hubiera en marcha) y la comprueba")
    ap.add_argument("--salida", default=None, help="fichero donde dejar el resultado (por defecto, en registro/)")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

    def anfitrion(nombre):
        if a.local:
            return "localhost"
        try:
            socket.gethostbyname(nombre)
            return nombre
        except OSError:
            return "localhost"
    broker = a.broker or anfitrion("mosquitto")
    nodered = (a.nodered or f"http://{anfitrion('nodered')}:1880").rstrip("/")
    influx = (a.influx or f"http://{anfitrion('influxdb')}:8086").rstrip("/")
    grafana = (a.grafana or f"http://{anfitrion('grafana')}:3000").rstrip("/")
    avisos_web = (a.avisos or f"http://{anfitrion('avisos')}:8090").rstrip("/")

    I = Informe()
    I.decir(f"Comprobación de la cadena del gemelo del riego · {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    I.decir(f"broker {broker}:1883 · Node-RED {nodered} · InfluxDB {influx} · Grafana {grafana}")

    # ------------------------------------------------------------------ 1 · broker
    I.bloque("1. Broker MQTT")
    try:
        E = Escucha(broker, 1883)
        t = time.time()
        while not E.conectado and time.time() - t < 5:
            time.sleep(0.1)
        if not I.punto(E.conectado, f"conexión con mqtt://{broker}:1883"):
            raise OSError("sin conexión")
    except (OSError, ImportError) as e:
        I.punto(False, f"conexión con mqtt://{broker}:1883", f"{type(e).__name__}: {e}")
        I.decir("\n Sin broker no se puede comprobar nada más: ¿está en marcha Docker? (docker compose ps)")
        return terminar(I, a)

    # ------------------------------------------------------------------ 2 · sensores (reproductor)
    I.bloque("2. Sensores: el reproductor publica la finca")
    es_meteo = lambda t, p: t == "finca/meteo" and isinstance(p, dict)
    desde = 0                                           # a partir de qué mensaje se mira (todo, salvo con --simulacion)
    if a.simulacion:
        http(f"{nodered}/inject/inject004", b"", metodo="POST")            # ⏹ Parar lo que hubiera
        time.sleep(1.2)
        # Primero agosto y, con agosto en marcha, la simulación SIN «⏹ Parar», como haría cualquiera en la demo: el rótulo
        # y las filas tienen que ser de la misma reproducción (el 6-dic, con la versión 7, no lo eran: PRU-35)
        antes = E.marca()
        http(f"{nodered}/inject/inject002", b"", metodo="POST")            # ▶ Demo: agosto
        E.esperar(es_meteo, antes, 5)
        time.sleep(1.5)
        desde = E.marca()
        codigo, _ = http(f"{nodered}/inject/injectSim", b"", metodo="POST")
        a.simulacion_arrancada = codigo == 200
        I.punto(codigo == 200, "Node-RED tiene el botón «▶ Demo: riego automático (simulación)» y lo ha pulsado", f"HTTP {codigo}"
                + (": el flujo cargado es el de una versión anterior → README, «Si ya tenías una versión anterior del kit»" if codigo == 404 else ""))
        m = E.esperar(es_meteo, desde, 15)
    else:
        m = E.esperar(es_meteo, 0, 4)
    if not m and not a.simulacion:
        codigo, _ = http(f"{nodered}/inject/inject002", b"", metodo="POST")
        I.aviso(f"no llegaban datos: he pulsado «▶ Demo: agosto» por la API de Node-RED (HTTP {codigo})")
        m = E.esperar(es_meteo, 0, 15)
    if I.punto(bool(m), "llega la meteorología por finca/meteo", f"hora de la finca {m[2].get('ts')}" if m else "la reproducción no arranca"):
        i0 = E.marca()
        m2 = siguiente_hora(E, m, 6)
        I.punto(bool(m2), "el reloj de la finca avanza", f"{m[2].get('ts')} → {m2[2].get('ts')}" if m2 else "siempre la misma hora")
        time.sleep(4)                                   # 4 s de reproducción: unas 20 filas (más de 3 h de datos)
        suelo = {t.split("/")[1] for _t, t, p, r, q in E.todos(lambda t, p: t.endswith("/suelo"), desde)}
        if len(suelo) < 3 and not a.simulacion:
            # La demo ya estaba en marcha y pasa por un corte real de los datos: en la grabación hay siete tramos de
            # 4 s o más con menos de 3 sectores (el más largo dura 14 s de demo; el primero empieza a los 16 s).
            # Se vuelve a empezar desde el principio, donde hay 15 s seguidos de datos, y se mira otra vez.
            http(f"{nodered}/inject/inject004", b"", metodo="POST")        # ⏹ Parar: vacía la cola de la reproducción en curso
            time.sleep(1)
            codigo, _ = http(f"{nodered}/inject/inject002", b"", metodo="POST")
            I.aviso(f"la demo pasaba por un corte real de los datos ({m2[2].get('ts') if m2 else m[2].get('ts')}): la he parado y vuelto a empezar desde el principio (HTTP {codigo})")
            i0 = E.marca()
            time.sleep(6)
            suelo = {t.split("/")[1] for _t, t, p, r, q in E.todos(lambda t, p: t.endswith("/suelo"), i0)}
        riego = {t.split("/")[1] for _t, t, p, r, q in E.todos(lambda t, p: t.endswith("/riego"), desde)}
        I.punto(len(riego) == 5, "llega el riego de los 5 sectores", ", ".join(sorted(riego)))
        I.punto(len(suelo) >= 3, "llegan lecturas de suelo", f"{len(suelo)} sectores en 4 s: {', '.join(sorted(suelo)) or 'ninguno'}"
                + ("" if len(suelo) == 5 else " (si faltan, puede ser un corte real de los datos)"))
        con_ts = E.todos(lambda t, p: (t.endswith("/suelo") or t.endswith("/riego")) and isinstance(p, dict))
        I.punto(bool(con_ts) and all("ts" in p for _t, t, p, r, q in con_ts), "cada lectura trae su hora de origen (ts)")
    # De dónde salen los datos: lo dice el reproductor al arrancar (finca/origen, retenido) y lo repite el gemelo en su estado
    avisos_origen = E.todos(lambda t, p: t == "finca/origen" and isinstance(p, dict))
    origen = avisos_origen[-1][2].get("origen") if avisos_origen else None
    I.punto(origen in ORIGENES, "el reproductor dice de dónde salen los datos (finca/origen, retenido)",
            ORIGENES.get(origen, "no llega: pulsa ⏹ Parar y ▶ otra vez en Node-RED; si sigue sin llegar, el flujo cargado es el de una "
                                 "versión anterior → README, «Si ya tenías una versión anterior del kit»"))
    if a.simulacion:
        cambio_de_demo(I, E, nodered, desde)
        r = E.esperar(lambda t, p: t.startswith("finca/alerta/regar/") and isinstance(p, dict), desde, 8)
        I.punto(bool(r), "en la simulación, la regla recomienda regar los sectores que están en estrés",
                f"{r[2].get('sector')} a las {str(r[2].get('ts'))[11:16]}: {str(r[2].get('mensaje'))[:70]}" if r else "sin aviso «regar» en 8 s")
        r = E.esperar(lambda t, p: t.endswith("/riego") and isinstance(p, dict) and (p.get("minutos") or 0) > 0, desde, 10)
        I.punto(bool(r), "en la simulación, el riego automático abre la válvula",
                f"{r[1].split('/')[1]} a las {str(r[2].get('ts'))[11:16]}: {r[2].get('minutos')} min, {r[2].get('litros')} L" if r else "ninguna válvula abierta en 10 s")

    # ------------------------------------------------------------------ 3 · sombra digital
    I.bloque("3. Sombra digital (Node-RED)")
    codigo, texto = http(f"{nodered}/flows")
    if I.punto(codigo == 200, f"Node-RED responde en {nodered}", f"HTTP {codigo}" if codigo else texto):
        flujo = json.loads(texto)
        pestanas = [n.get("label") for n in flujo if n.get("type") == "tab"]
        I.punto(len(pestanas) == 5, "están las 5 pestañas del flujo", " | ".join(str(p) for p in pestanas))
        nombres = {n.get("name") for n in flujo if n.get("type") == "function"}
        faltan = [f for f in FUNCIONES if f not in nombres]
        conf = next((n for n in flujo if n.get("type") == "function" and n.get("name") == "Configurar reproducción"), None)
        if conf is not None and int(conf.get("outputs") or 1) < 3:      # el de la 7: un ▶ no paraba la demo en marcha
            faltan.append("«Configurar reproducción» que para la demo en marcha (está el de la versión 7)")
        I.punto(not faltan, "están las funciones del flujo actual", "faltan: " + ", ".join(faltan) + " → está cargado un flujo antiguo: README, «Si ya tenías una versión anterior del kit»" if faltan else f"{len(nombres)} funciones")
        I.punto(any(n.get("type") == "influxdb out" for n in flujo), "está el nodo de InfluxDB")
    estados = {t.split("/")[1]: p for _t, t, p, r, q in E.todos(lambda t, p: t.endswith("/estado") and t.startswith("finca/sector") and isinstance(p, dict))}
    I.punto(len(estados) >= 4, "publica el estado agronómico de cada sector (retenido)",
            " · ".join(f"{s[-1]}: {p.get('etiqueta')} {p.get('humedad')} %" for s, p in sorted(estados.items())))

    # ------------------------------------------------------------------ 4 · gemelo
    I.bloque("4. Gemelo (servicio en Python)")
    E.esperar(lambda t, p: t == "finca/gemelo/estado" and isinstance(p, dict), 0, 3)
    estados_gemelo = E.todos(lambda t, p: t == "finca/gemelo/estado" and isinstance(p, dict))
    est = estados_gemelo[-1] if estados_gemelo else None          # el último: al cambiar de finca lo vuelve a publicar
    I.punto(bool(est) and est[2].get("en_marcha") is not False, "el servicio dice que está en marcha (mensaje retenido)",
            "sin mensaje de estado" if not est else ("en_marcha: false → está caído" if est[2].get("en_marcha") is False else ""))
    en_marcha = (est[2].get("version") if est else None) or "anterior a la 6.1"
    I.punto(en_marcha == VERSION, f"el servicio en marcha es el de esta versión del kit ({VERSION})",
            "" if en_marcha == VERSION else f"el que está en marcha es de la versión {en_marcha}: desde la carpeta de este kit,  docker compose up -d --build")
    origen_gemelo = est[2].get("origen") if est else None
    I.punto(origen is not None and origen_gemelo == origen, "el gemelo usa los modelos de la finca que se está reproduciendo",
            "el servicio no dice con qué finca trabaja" if not origen_gemelo
            else f"usa los de «{origen_gemelo}», pero el reproductor no ha dicho de dónde salen los datos (bloque 2)" if origen is None
            else f"{origen_gemelo}: {', '.join(sorted((est[2].get('sectores') or {})))}"
                 + ("" if origen_gemelo == origen else f" · pero se está reproduciendo «{origen}»: reinicia el gemelo (docker compose restart gemelo)"))
    sal = {t.split("/")[2]: p for _t, t, p, r, q in E.todos(lambda t, p: t.startswith("finca/gemelo/sector") and isinstance(p, dict), desde)}
    if not I.punto(len(sal) >= 2, "publica el valor esperado y el residuo de cada lectura", f"{len(sal)} sectores: {', '.join(sorted(sal))}"):
        I.aviso("si el servicio acaba de arrancar, necesita unos segundos de datos")
    for s, p in sorted(sal.items())[:1]:
        I.punto(p.get("fao") is not None and abs(p["medida"] - p["fao"]) < 30, f"el valor esperado es coherente con el medido ({s})",
                f"medido {p.get('medida')} %, esperado {p.get('fao')} %, residuo {p.get('residuo')} pp")
        I.punto("horas_hasta_riego" in p and "prevision_24h" in p, "publica la previsión", f"en 24 h: {p.get('prevision_24h')} % · horas hasta el umbral de riego: "
                + ("más de 72" if p.get("horas_hasta_riego") is None else str(p.get("horas_hasta_riego"))))
    k = E.esperar(lambda t, p: t.startswith("finca/gemelo/kpi/") and isinstance(p, dict), 0, 6)
    I.punto(bool(k), "publica los KPI (una vez por hora de datos)",
            f"{k[1].split('/')[-1]}: estrés {k[2].get('horas_estres_24h')} h, disponibilidad {k[2].get('disponibilidad_24h')} %, edad del dato {k[2].get('edad_dato_min')} min" if k else "")

    # ------------------------------------------------------------------ 5 · órdenes
    I.bloque("5. Órdenes al gemelo (escenario «¿y si no riego?»)")
    i = E.marca()
    E.publicar("finca/cmd/gemelo", {"sector": 4, "escenario": "sin_riego", "horas": 72})
    r = E.esperar(lambda t, p: t == "finca/gemelo/escenario/sector4" and isinstance(p, dict), i, 8)
    I.punto(bool(r), "el gemelo contesta a un escenario sin tocar la finca", str(r[2].get("resumen") or r[2].get("limitacion"))[:150] if r else "sin respuesta en 8 s")

    # ------------------------------------------------------------------ 6 · asistente
    I.bloque("6. Asistente (página web → Node-RED → MQTT → gemelo)")
    for q, espera in (("¿Cuándo tengo que regar el arándano?", "responde"), ("Riega el sector 4", "se niega a actuar")):
        codigo, texto = http(f"{nodered}/asistente/pregunta?q={urllib.parse.quote(q)}", timeout=20)
        try:
            d = json.loads(texto)
        except ValueError:
            d = {}
        ok = codigo == 200 and d.get("actua_sobre_la_finca") is False and bool(d.get("respuesta"))
        I.punto(ok, f"«{q}»: {espera}", f"[{d.get('origen')}] {str(d.get('respuesta'))[:130]}" if d else f"HTTP {codigo}: {texto[:120]}")

    # ------------------------------------------------------------------ 7 · avisos
    I.bloque("7. Avisos (finca/alerta/#, QoS 1)")
    al = E.todos(lambda t, p: t.startswith("finca/alerta/"))
    I.aviso(f"{len(al)} avisos desde que empezó la comprobación" + (": " + ", ".join(sorted({t.split('/')[2] for _t, t, p, r, q in al})) if al else " (es normal si la demo va por un rato tranquilo)"))
    if a.con_fallo:
        # Si la demo pasa justo ahora por un corte real, el aviso de red caída ya ha saltado solo y el fallo provocado
        # no añadiría ninguno: se espera a que vuelvan las lecturas (el corte más largo dura 14 s de demo).
        espera = esperar_lecturas(E)
        if espera is None:
            I.aviso("no llegan lecturas de suelo desde hace 25 s: el fallo se provoca igual, pero el aviso puede haber saltado antes")
        elif espera > 1:
            I.aviso(f"la demo pasaba por un corte real de los datos: he esperado {espera:.0f} s a que volvieran las lecturas antes de provocar el fallo")
        i = E.marca(); t0 = time.time()
        http(f"{nodered}/inject/falloRed", b"", metodo="POST")
        r = E.esperar(lambda t, p: t == "finca/alerta/red_caida/todos", i, 20)
        I.punto(bool(r), "fallo provocado «⚡ Se cae la red» → aviso red_caida", f"en {r[0] - t0:.1f} s: {r[2].get('mensaje')[:110]}" if r else "no ha saltado en 20 s (¿había ya un corte real en ese momento?)")
        I.punto(bool(r) and r[4] == 1, "el aviso viaja con QoS 1")
        i = E.marca(); t0 = time.time()
        http(f"{nodered}/inject/falloQuitar", b"", metodo="POST")
        r = E.esperar(lambda t, p: t == "finca/alerta/red_recuperada/todos", i, 20)
        I.punto(bool(r), "«✔ Quitar los fallos» → aviso red_recuperada", f"en {r[0] - t0:.1f} s" if r else "no ha saltado en 20 s")
    else:
        I.aviso("con --con-fallo se provoca una caída de red y se comprueba que se avisa y que vuelve")

    # ------------------------------------------------------------------ 8 · InfluxDB
    I.bloque("8. InfluxDB")
    sano = lambda c, x: c == 200 and '"pass"' in x.replace(" ", "")      # noqa: E731
    codigo, texto = http_con_espera(f"{influx}/health", sano)
    hay_influx = I.punto(sano(codigo, texto), f"responde en {influx}", f"HTTP {codigo}" if codigo else texto)
    if hay_influx:
        filas, err = consulta_flux(influx, a.token, a.org, 'from(bucket: "finca") |> range(start: -5m) |> count() '
                                   '|> group(columns: ["_measurement"]) |> sum() |> keep(columns: ["_measurement", "_value"])')
        if I.punto(err is None, "acepta el token y ejecuta una consulta Flux", err or ""):
            puntos = {f.get("_measurement"): int(float(f.get("_value") or 0)) for f in filas}
            for med in MEDIDAS:
                I.punto(puntos.get(med, 0) > 0, f"Node-RED guarda la medida «{med}»", f"{puntos.get(med, 0)} valores en los últimos 5 min")
            otras = {k: v for k, v in puntos.items() if k not in MEDIDAS}
            if otras:
                I.aviso("también hay: " + ", ".join(f"{k} ({v})" for k, v in sorted(otras.items())))
            # el estado del servicio solo se escribe cuando cambia: se mira el último que haya, sea de cuando sea
            filas, err = consulta_flux(influx, a.token, a.org, 'from(bucket: "finca") |> range(start: -30d) '
                                       '|> filter(fn: (r) => r._measurement == "servicio" and r._field == "en_marcha") '
                                       '|> group() |> sort(columns: ["_time"]) |> last()')
            ultimo = filas[-1].get("_value") if filas else None
            I.punto(err is None and ultimo is not None and float(ultimo) == 1.0, "el último estado guardado del servicio del gemelo es «en marcha»",
                    err or ("no hay ningún estado guardado: reinicia el gemelo (docker compose restart gemelo)" if ultimo is None else f"en_marcha = {ultimo}"))
            # de dónde salen los datos: se apunta cada vez que arranca una reproducción; es lo que enseña la franja de arriba de los paneles
            filas, err = consulta_flux(influx, a.token, a.org, 'from(bucket: "finca") |> range(start: -30d) '
                                       '|> filter(fn: (r) => r._measurement == "origen" and r._field == "simulacion") '
                                       '|> group() |> sort(columns: ["_time"]) |> last()')
            ultimo = filas[-1].get("_value") if filas else None
            esperado = {"registro": 0.0, "simulacion": 1.0}.get(origen)
            apuntado = None if ultimo is None else ("simulación" if float(ultimo) == 1.0 else "registro real de la finca")
            I.punto(err is None and ultimo is not None and esperado is not None and float(ultimo) == esperado,
                    "InfluxDB tiene apuntado de dónde salen los datos (es lo que rotula la franja de arriba de Grafana)",
                    err or ("no hay nada apuntado: pulsa ⏹ Parar y ▶ otra vez en Node-RED" if ultimo is None
                            else f"apuntado: {apuntado}" + ("" if float(ultimo) == esperado else f" · pero el reproductor dice: {ORIGENES.get(origen, 'nada')}")))

    # ------------------------------------------------------------------ 9 · Grafana y sus consultas
    I.bloque("9. Grafana y las consultas de sus paneles")
    cab = {"Authorization": "Basic " + base64.b64encode(a.grafana_usuario.encode()).decode()}
    codigo, texto = http_con_espera(f"{grafana}/api/health", lambda c, x: c == 200)
    hay_grafana = I.punto(codigo == 200, f"responde en {grafana}", f"HTTP {codigo}" if codigo else texto)
    tableros = {}
    for uid, nombre in (("finca-gemelo", "panel técnico"), ("finca-decision", "vista para quien decide")):
        if hay_grafana:
            codigo, texto = http(f"{grafana}/api/dashboards/uid/{uid}", cabeceras=cab)
            ok = codigo == 200
            if ok:
                tableros[uid] = json.loads(texto).get("dashboard", {})
            I.punto(ok, f"está cargado en Grafana: {nombre} ({uid})", tableros.get(uid, {}).get("title", "") if ok else f"HTTP {codigo}")
        else:                                           # sin Grafana, las consultas se leen del propio kit si se puede
            ruta = Path(__file__).resolve().parents[1] / "grafana" / "dashboards" / ("gemelo_finca.json" if uid == "finca-gemelo" else "vista_decision.json")
            if ruta.exists():
                tableros[uid] = json.loads(ruta.read_text(encoding="utf-8"))
    decision = next((o.get("query", "") for pn in tableros.get("finca-decision", {}).get("panels", [])
                     if pn.get("title", "").startswith("Qué hacer") for o in pn.get("targets", []) if o.get("refId") == "A"), "")
    if decision:                                        # ¿el panel cargado es el de esta versión? (tabla corregida y franja del origen)
        franja = all(any(pn.get("title") == TITULO_ORIGEN for pn in tb.get("panels", [])) for tb in tableros.values())
        al_dia = "t_sin" in decision and "salto" in decision and franja
        I.punto(al_dia, f"los paneles cargados en Grafana son los de esta versión del kit ({VERSION})",
                "" if al_dia else "Grafana tiene cargados los paneles antiguos: comprueba que Docker arranca desde la carpeta nueva; "
                                  "Grafana los recarga en 30 s, o  docker compose restart grafana")
    if hay_influx and tableros:
        for uid, tablero in tableros.items():
            for panel in tablero.get("panels", []):
                for obj in panel.get("targets", []):
                    if not obj.get("query"):
                        continue
                    filas, err = consulta_flux(influx, a.token, a.org, con_rango(obj["query"]))
                    I.punto(err is None, f"consulta de «{panel.get('title') or '(sin título)'}» [{obj.get('refId')}]",
                            err or f"{len(filas)} filas")
                    if err is None and uid == "finca-decision" and panel.get("title", "").startswith("Qué hacer") and obj.get("refId") == "A":
                        for f in filas:                # lo mismo que enseña la tabla «Qué hacer», en palabras
                            def n(k):
                                try:
                                    return float(f.get(k))
                                except (TypeError, ValueError):
                                    return None
                            estado = ESTADOS.get(n("estado"), "?")
                            accion = ACCIONES.get(n("accion"), "?")
                            I.decir(f"       {f.get('sector')}: {estado} · {accion} · humedad {f.get('humedad') or '—'} % · "
                                    f"edad del dato {f.get('edad') or '—'} min" + (" · CADUCADO" if n("caducado") == 1 else ""))
                        mal = {f.get("sector"): incoherencias(f) for f in filas}
                        mal = {s: m for s, m in mal.items() if m}
                        if mal:                        # ¿una lectura a medio llegar o algo que se queda? Se mira otra vez
                            time.sleep(1.5)
                            otra, _ = consulta_flux(influx, a.token, a.org, con_rango(obj["query"]))
                            sigue = {f.get("sector"): incoherencias(f) for f in otra}
                            for s in sorted(s for s in mal if not sigue.get(s)):
                                I.aviso(f"{s}: {'; '.join(mal[s])}, pero se corrige solo en la lectura siguiente")
                            mal = {s: m for s, m in mal.items() if sigue.get(s)}
                        for s in sorted(mal):          # por qué: de qué hora es cada dato que junta la fila
                            texto, vieja = por_que_se_contradice(influx, a.token, a.org, s)
                            I.decir(f"       {s}: {texto}")
                            if vieja:
                                I.aviso(f"{s}: la previsión del gemelo que usa la tabla es más vieja que la humedad: el gemelo no está "
                                        "guardando sus puntos en InfluxDB a tiempo, o son de una prueba anterior (mira  docker compose logs nodered)")
                        I.punto(not mal, "la tabla «Qué hacer» no se contradice (estado, acción y edad del dato)",
                                "; ".join(f"{s} {'; '.join(m)}" for s, m in sorted(mal.items())) if mal else f"{len(filas)} sectores")
    elif not tableros:
        I.aviso("sin Grafana ni los JSON de los paneles a mano: no se han comprobado sus consultas")
    avisos_por_correo(I, E, avisos_web)
    return terminar(I, a)


def avisos_por_correo(I, E, web):
    """Bloque 10: el servicio de avisos por correo (opcional: sin .env no manda nada, y eso también está bien).
    Comprueba que la cuenta entra en el servidor de correo SIN mandar ningún correo."""
    I.bloque("10. Avisos por correo (servicio aparte)")
    E.esperar(lambda t, p: t == "finca/aviso/estado" and isinstance(p, dict), 0, 3)
    estados = E.todos(lambda t, p: t == "finca/aviso/estado" and isinstance(p, dict))
    est = estados[-1][2] if estados else {}
    marcha, conf = est.get("en_marcha") is True, bool(est.get("correo_configurado"))
    I.punto(marcha and est.get("version") == VERSION, f"el servicio de avisos por correo está en marcha y es el de esta versión ({VERSION})",
            "no está en marcha: desde la carpeta de este kit,  docker compose up -d --build" if not marcha
            else f"es el de la versión {est.get('version')}: desde la carpeta de este kit,  docker compose up -d --build"
            if est.get("version") != VERSION
            else f"correo a {est.get('para')} por {est.get('servidor')}, como mucho {est.get('max_hora')} por hora" if conf
            else "sin configurar: no sale ningún correo (es opcional: README, «Avisos por correo»)")
    if not marcha:
        return
    i = E.marca()
    E.publicar("finca/cmd/avisos", {"comprobar": True})
    r = E.esperar(lambda t, p: t == "finca/aviso/acceso" and isinstance(p, dict), i, 30)
    estado = r[2].get("estado") if r else None
    I.punto(estado == ("acceso_ok" if conf else "sin_configurar"),
            "el servidor de correo acepta la cuenta (entra y sale, sin mandar ningún correo)" if conf
            else "sin cuenta de correo, el servicio lo dice y no intenta mandar nada",
            r[2].get("detalle") if r else "el servicio no contesta en 30 s")
    codigo, texto = http(f"{web}/correos")
    try:
        d = json.loads(texto) if codigo == 200 else {}
    except ValueError:
        d = {}
    I.punto(codigo == 200 and "correos" in d, "responde la página de los correos (http://localhost:8090, solo en este ordenador)",
            f"{len([c for c in d.get('correos', []) if not c.get('separador')])} correos en la bandeja, "
            f"{d.get('ultima_hora')} de {d.get('max_hora')} en la última hora" if d else f"HTTP {codigo}: {texto[:100]}")


def cambio_de_demo(I, E, nodered, desde):
    """Tras pulsar la simulación con agosto en marcha: ninguna lectura de agosto sale ya con el rótulo de la simulación."""
    codigo, texto = http(f"{nodered}/flows")
    try:
        inicio = json.loads(next(n for n in json.loads(texto) if n.get("id") == "injectSim")["payload"])["desde"]
    except (TypeError, ValueError, StopIteration, KeyError):
        inicio = "2025-07-25 06:00:00"
    with E.cv:
        msgs = E.msgs[desde:]
    i = next((k for k, m in enumerate(msgs) if m[1] == "finca/origen" and isinstance(m[2], dict) and m[2].get("origen") == "simulacion"), None)
    if i is None:
        return I.punto(False, "al pasar de agosto a la simulación sin «⏹ Parar», solo salen filas de la simulación",
                       "no llega el aviso de la simulación por finca/origen")
    lecturas = [str(p.get("ts")) for _t, t, p, r, q in msgs[i + 1:]
                if not r and isinstance(p, dict) and p.get("ts") and (t == "finca/meteo" or t.endswith("/suelo"))]
    viejas = [ts for ts in lecturas if ts < inicio]
    ok = bool(lecturas) and not viejas and lecturas[0] == inicio
    return I.punto(ok, "al pasar de agosto a la simulación sin «⏹ Parar», solo salen filas de la simulación",
                   f"empieza en {inicio} y no sale ninguna de agosto" if ok else
                   (f"{len(viejas)} lecturas de agosto (la primera, {viejas[0]}) salieron rotuladas como simulación: el flujo cargado "
                    "es el de una versión anterior → README, «Si ya tenías una versión anterior del kit»" if viejas
                    else f"la primera lectura es la de {lecturas[0] if lecturas else '—'}, no la de {inicio}"))


def terminar(I, a):
    I.decir("")
    if getattr(a, "simulacion_arrancada", False):
        I.decir(" · La simulación sigue en marcha. Para volver al registro real de la finca: en Node-RED, «▶ Demo: agosto».")
        I.decir("")
    I.decir(f" {'✔' if not I.mal else '✘'} {I.bien} comprobaciones bien" + (f", {I.mal} falla{'' if I.mal == 1 else 'n'}" if I.mal else "") + ".")
    ruta = a.salida
    if ruta is None:
        for carpeta in (Path("/registro"), Path(__file__).resolve().parents[1] / "registro"):
            if carpeta.is_dir() and os.access(carpeta, os.W_OK):
                ruta = carpeta / f"verificacion_{datetime.now().strftime('%Y-%m-%d_%H%M')}.txt"
                break
    if ruta:
        try:
            Path(ruta).write_text("\n".join(I.lineas) + "\n", encoding="utf-8")
            print(f" Resultado guardado en {ruta} (dentro de Docker, /registro es la carpeta registro/ del kit)")
        except OSError as e:
            print(f" No he podido guardar el resultado ({e})")
    return 1 if I.mal else 0


if __name__ == "__main__":
    sys.exit(main())
