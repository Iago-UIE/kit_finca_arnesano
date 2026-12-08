"""Servicio del gemelo digital: escucha la finca por MQTT y publica lo que prevé el modelo.

Es la conexión entre Python y Node-RED. Node-RED reproduce los sensores y decide las alertas;
este servicio hace las cuentas del modelo matemático con los parámetros que deja
entrenar_gemelo.py en modelos/gemelo.json, calcula los KPI y responde al asistente.

Uso:
    python gemelo_servicio.py --broker localhost      en tu PC, con el kit levantado en Docker
    (en Docker arranca solo: servicio «gemelo» del docker-compose, con broker «mosquitto»)

Escucha:
    finca/meteo                  ET0 FAO-56 al momento (temperatura, humedad, viento, radiación, presión)
    finca/sectorN/riego          litros de cada 10 minutos
    finca/sectorN/suelo          humedad: dispara la predicción
    finca/alerta/#               las alertas que decide Node-RED (para que el asistente las explique)
    finca/cmd/gemelo             escenarios: {"sector": 4, "escenario": "sin_riego", "horas": 72}
                                 escenario = sin_riego | riego_ahora (con "litros") | ola_calor (con "factor_et0")
                                 sector = 1..5 o "todos"
    finca/cmd/asistente          preguntas: {"id": "...", "pregunta": "¿cuándo toca regar el arándano?"}
    finca/origen                 (retenido) de dónde salen los datos: {"origen": "registro" | "simulacion"}.
                                 Cada finca tiene su gemelo: con «simulacion» se cargan los modelos de
                                 modelos/gemelo_simulada.json (finca_simulada.py) y se vacía la memoria.
Publica:
    finca/gemelo/sectorN             una vez por lectura de humedad (previsto, residuo, previsión...)
    finca/gemelo/kpi/sectorN         los 3 KPI del sector, una vez por hora de datos
    finca/gemelo/escenario/sectorN   respuesta a cada escenario
    finca/asistente/respuesta        respuesta del asistente (con origen, evidencia y confianza)
    finca/gemelo/estado              (retenido) modelos cargados; testamento MQTT: en_marcha = false
"""
import argparse
import json
import os
import signal
import sys
import time
from pathlib import Path

from asistente import Asistente, Registro, TraductorLLM
from fao56 import ET0EnVivo
from gemelo import GemeloSector
from historial import Historial, a_fecha
from kpis import CalculadorKPI
from version import VERSION

AQUI = Path(__file__).resolve().parent
UMBRALES_S3 = {"pmp": 30, "madp": 60, "cc": 80, "sat": 90, "inicio": 60, "fin": 80}   # S3 no tiene gemelo
REPETIDA_S = 30          # una pregunta con el mismo id en menos de 30 s es un duplicado de QoS 1, no otra pregunta


class Nucleo:
    """Toda la lógica del servicio, sin MQTT: cada entrada devuelve los mensajes que hay que publicar
    como (topic, payload, qos, retain). Así se prueba igual en línea que fuera de línea."""

    def __init__(self, info, registro=None, llm=None, info_simulada=None):
        # Dos fincas, cada una con su gemelo: el registro real y la finca simulada con riego automático
        self.infos = {"registro": info, "simulacion": info_simulada}
        self.origen = "registro"
        self.cuenta = 0
        self.respondidas = {}                         # id de pregunta → respuesta (las órdenes llegan con QoS 1)
        self.asistente = Asistente(self, registro=registro, llm=llm)
        self._montar(info)

    def _montar(self, info):
        """Carga los modelos de una finca y vacía la memoria (historial, KPI y ET0)."""
        self.info = info
        self.gemelos = {int(n): GemeloSector(int(n), c) for n, c in info["sectores"].items()}
        self.umbrales = {n: g.conf["umbrales"] for n, g in self.gemelos.items()}
        for n, u in (info.get("umbrales") or {}).items():
            self.umbrales.setdefault(int(n), u)
        self.umbrales.setdefault(3, UMBRALES_S3)
        self.historial = Historial(sectores=tuple(sorted(set(self.umbrales) | {1, 2, 3, 4, 5})))
        self.kpi = CalculadorKPI(self.historial, self.umbrales,
                                 prevision={n: g.f_prev for n, g in self.gemelos.items()},
                                 modelo_prevision={n: g.modelo_prevision for n, g in self.gemelos.items()})
        self.et0 = ET0EnVivo()
        self.ultimo_ts_meteo = None
        self.ultimo_gemelo, self.ultimos_kpi = {}, {}

    def cambiar_origen(self, d):
        """finca/origen: el reproductor dice de dónde salen los datos que va a mandar. Si cambia la finca,
        cambia el gemelo. Devuelve el estado nuevo (retenido) para que el panel y la maqueta lo sepan."""
        origen = str(d.get("origen") or "registro")
        if origen == self.origen:
            return []
        if self.infos.get(origen) is None:
            print(f"Origen «{origen}» sin modelos cargados: sigo con los de «{self.origen}»", flush=True)
            return []
        self.origen = origen
        self._montar(self.infos[origen])
        print(f"Cambia el origen de los datos → {origen}: gemelos de {sorted(self.gemelos)} cargados y memoria vacía", flush=True)
        return [("finca/gemelo/estado", self.estado(), 1, True)]

    def reiniciar(self):
        for g in self.gemelos.values():
            g.reiniciar()
        self.historial.reiniciar()
        self.kpi.reiniciar()
        self.et0 = ET0EnVivo()
        self.ultimo_gemelo, self.ultimos_kpi = {}, {}

    def estado(self):
        return {
            "en_marcha": True,
            "version": VERSION,
            "origen": self.origen,
            "finca": self.info.get("nombre", "Registro real de la finca"),
            "creado": self.info.get("creado"),
            "ecuacion_fao": self.info.get("ecuacion_fao"),
            "asistente": {"llm": self.asistente.llm.modelo if self.asistente.llm else None,
                          "registro": str(self.asistente.registro.ruta) if self.asistente.registro.ruta else None},
            "sectores": {f"sector{n}": {"cultivo": g.conf["cultivo"], "b": g.b0,
                                        "sindy": g.conf.get("sindy_ecuacion"),
                                        "modelo_prevision": g.modelo_prevision,
                                        "umbral_residuo": g.umbral_residuo}
                         for n, g in self.gemelos.items()},
        }

    # ------------------------------------------------------------------ entradas
    def meteo(self, d):
        claves = ("temp", "hr", "viento", "radiacion", "presion")
        if any(d.get(k) is None for k in claves) or not d.get("ts"):
            return []
        ts = d["ts"]
        if self.ultimo_ts_meteo and a_fecha(ts) < a_fecha(self.ultimo_ts_meteo):
            print("La reproducción ha vuelto a empezar: reinicio los gemelos, el historial y los KPI", flush=True)
            self.reiniciar()
        self.ultimo_ts_meteo = ts
        e = self.et0(ts, *(d[k] for k in claves))
        lluvia = d.get("lluvia") or 0.0
        for g in self.gemelos.values():
            g.meteo(ts, e, lluvia)
        cerradas = self.historial.meteo(ts, e, lluvia)
        out = []
        if cerradas:                                  # se ha cerrado al menos una hora: KPI de cada sector
            for n in self.historial.sectores:
                k = self.kpi.calcular(n)
                if k:
                    self.ultimos_kpi[n] = k
                    out.append((f"finca/gemelo/kpi/sector{n}", k, 0, False))
        return out

    def riego(self, n, d):
        self.historial.riego(n, d.get("ts"), d.get("litros"))
        if n in self.gemelos:
            self.gemelos[n].riego(d.get("ts"), d.get("litros"))
        return []

    def suelo(self, n, d):
        h = d.get("humedad")
        if h is None or not d.get("ts"):
            return []
        valida = self.historial.suelo(n, d["ts"], h)
        if n not in self.gemelos or not 0 <= h <= 100:
            return []                                 # lo imposible ya va a cuarentena en Node-RED
        out = self.gemelos[n].lectura(d["ts"], h)
        if not out:
            return []
        out["cultivo"] = self.gemelos[n].conf["cultivo"]
        out["valida"] = valida
        self.ultimo_gemelo[n] = out
        self.historial.anotar_b(n, self.gemelos[n].rls.b)
        self.cuenta += 1
        if self.cuenta % 1000 == 0:
            print(f"{self.cuenta} predicciones publicadas (último ts {out['ts']})", flush=True)
        return [(f"finca/gemelo/sector{n}", out, 0, False)]

    def alerta(self, d):
        self.historial.alerta(d)
        return []

    def escenario(self, d):
        pedido = d.get("sector", "todos")
        sectores = list(self.gemelos) if str(pedido) == "todos" else [int(str(pedido).removeprefix("sector"))]
        out = []
        for n in sectores:
            if n not in self.gemelos:
                continue
            r = self.gemelos[n].escenario(d.get("escenario", "sin_riego"), int(d.get("horas", 72)),
                                         float(d.get("litros", 0) or 0), float(d.get("factor_et0", 1.0) or 1.0))
            out.append((f"finca/gemelo/escenario/sector{n}", r, 1, False))
            print("Escenario:", r.get("resumen", r.get("error")), flush=True)
        return out

    def pregunta(self, d):
        # QoS 1 es «al menos una vez»: la misma pregunta (mismo id) puede llegar repetida. Se contesta lo
        # mismo que la primera vez y no se vuelve a apuntar en el registro (consumidor idempotente).
        id_, ahora = d.get("id"), time.monotonic()
        antes = self.respondidas.get(id_) if id_ is not None else None
        if antes and ahora - antes[0] < REPETIDA_S and antes[1]["pregunta"] == str(d.get("pregunta", ""))[:500]:
            return [("finca/asistente/respuesta", antes[1], 1, False)]
        r = self.asistente.responder(d.get("pregunta", ""), id_)
        print(f"Asistente [{r['origen']}] {r['pregunta']!r} → {r['respuesta'][:120]}", flush=True)
        if id_ is not None:
            self.respondidas[id_] = (ahora, r)
            while len(self.respondidas) > 50:
                self.respondidas.pop(next(iter(self.respondidas)))
        return [("finca/asistente/respuesta", r, 1, False)]

    def mensaje(self, topic, datos):
        """Despacha un mensaje MQTT ya decodificado. Devuelve lo que hay que publicar."""
        partes = topic.split("/")
        if topic == "finca/meteo":
            return self.meteo(datos)
        if topic == "finca/cmd/gemelo":
            return self.escenario(datos)
        if topic == "finca/cmd/asistente":
            return self.pregunta(datos)
        if topic == "finca/origen":
            return self.cambiar_origen(datos)
        if partes[:2] == ["finca", "alerta"]:
            return self.alerta(datos)
        if len(partes) == 3 and partes[1].startswith("sector"):
            n = int(partes[1].removeprefix("sector"))
            if partes[2] == "riego":
                return self.riego(n, datos)
            if partes[2] == "suelo":
                return self.suelo(n, datos)
        return []


class Servicio:
    def __init__(self, nucleo):
        self.nucleo = nucleo
        self.cliente = None

    def conectar(self, broker, puerto):
        import paho.mqtt.client as mqtt
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gemelo-finca")
        c.on_connect = self.al_conectar
        c.on_message = self.al_recibir
        c.will_set("finca/gemelo/estado", json.dumps({"en_marcha": False}), qos=1, retain=True)
        self.cliente = c
        while True:
            try:
                c.connect(broker, puerto, keepalive=30)
                break
            except OSError as e:
                print(f"No llego al broker {broker}:{puerto} ({e}); reintento en 5 s", flush=True)
                time.sleep(5)
        c.loop_forever(retry_first_connection=True)

    def al_conectar(self, cliente, userdata, flags, reason_code, properties=None):
        print(f"Conectado al broker ({reason_code}). Sectores con gemelo: {sorted(self.nucleo.gemelos)}", flush=True)
        cliente.subscribe([("finca/meteo", 0), ("finca/+/riego", 0), ("finca/+/suelo", 0),
                           ("finca/alerta/#", 1), ("finca/cmd/gemelo", 1), ("finca/cmd/asistente", 1),
                           ("finca/origen", 1)])
        cliente.publish("finca/gemelo/estado", json.dumps(self.nucleo.estado(), ensure_ascii=False), qos=1, retain=True)

    def al_recibir(self, cliente, userdata, msg):
        try:
            datos = json.loads(msg.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return
        if not isinstance(datos, dict):
            return
        try:
            for topic, payload, qos, retain in self.nucleo.mensaje(msg.topic, datos):
                cliente.publish(topic, json.dumps(payload, ensure_ascii=False), qos=qos, retain=retain)
        except Exception as e:                    # un mensaje raro no puede tumbar el servicio
            print(f"Error con {msg.topic}: {type(e).__name__}: {e}", flush=True)


def main():
    try:                                   # que una consola de Windows no se caiga con «θ» o «→»
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--broker", default=os.environ.get("MQTT_BROKER", "localhost"))
    ap.add_argument("--puerto", type=int, default=int(os.environ.get("MQTT_PUERTO", 1883)))
    ap.add_argument("--modelos", default=str(AQUI / "modelos" / "gemelo.json"))
    ap.add_argument("--modelos-simulada", default=str(AQUI / "modelos" / "gemelo_simulada.json"),
                    help="modelos de la finca simulada con riego automático (finca_simulada.py)")
    ap.add_argument("--registro", default=os.environ.get("ASISTENTE_REGISTRO", str(AQUI.parent / "registro" / "asistente.jsonl")),
                    help="registro de solo añadir del asistente (JSONL encadenado con SHA-256)")
    args = ap.parse_args()
    if not Path(args.modelos).exists():
        sys.exit(f"No encuentro {args.modelos}. Ejecuta antes: python entrenar_gemelo.py")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    info = json.loads(Path(args.modelos).read_text(encoding="utf-8"))
    simulada = Path(args.modelos_simulada)
    info_simulada = json.loads(simulada.read_text(encoding="utf-8")) if simulada.exists() else None
    llm = TraductorLLM.desde_entorno()
    nucleo = Nucleo(info, registro=Registro(args.registro), llm=llm, info_simulada=info_simulada)
    print(f"Gemelo cargado ({args.modelos}); asistente con {'LLM ' + llm.modelo if llm else 'reglas (sin LLM)'}; "
          f"registro en {args.registro}; conectando a {args.broker}:{args.puerto}", flush=True)
    Servicio(nucleo).conectar(args.broker, args.puerto)


if __name__ == "__main__":
    main()
