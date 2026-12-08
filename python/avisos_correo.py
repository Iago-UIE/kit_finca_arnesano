"""Servicio de avisos por correo: las averías que alguien tiene que ir a arreglar llegan por correo electrónico.

Escucha por MQTT las alertas de Node-RED y el estado del gemelo. Cuando hay una avería que no se arregla sola
(sonda caída o congelada, un sector sin datos, riego sin efecto o el gemelo caído), manda un correo a quien mantiene
la finca: el técnico de instrumentación y riego (U2 del CONOPS). Pocos correos: uno por avería y, como mucho,
CORREO_MAX_HORA (2) por hora; cada ▶ Demo empieza de cero. «Regar», el peligro del cultivo y la red caída, que en el
registro se va y vuelve sola, no mandan correo: se quedan en la maqueta y en Grafana.

Es un servicio aparte (contenedor «avisos»): si se cae el gemelo, el correo «Gemelo caído» sale igual. Para el correo
usa solo la biblioteca estándar de Python (smtplib), y paho-mqtt como el gemelo.

Configuración, en un fichero .env junto a docker-compose.yml (sin ella no se manda nada, y la página lo dice):
    CORREO_USUARIO    la cuenta que envía (por ejemplo, tu Gmail)
    CORREO_CLAVE      su contraseña de aplicación (Gmail: Cuenta de Google → Seguridad → Verificación en dos
                      pasos → Contraseñas de aplicaciones). Nunca la contraseña normal de la cuenta
    CORREO_PARA       a quién llega; si no se pone, a la misma cuenta
    CORREO_SERVIDOR   smtp.gmail.com por defecto · CORREO_PUERTO 465 (SSL) por defecto, o 587 (STARTTLS)
    CORREO_MAX_HORA   2 por defecto

Uso:
    python avisos_correo.py --broker localhost       en tu PC, con el kit levantado en Docker
    (en Docker arranca solo: servicio «avisos» del docker-compose)

Escucha:
    finca/alerta/#           las alertas de Node-RED (QoS 1)
    finca/gemelo/estado      (retenido) el estado del gemelo; su testamento MQTT trae en_marcha = false si se cae
    finca/origen             (retenido) cada ▶ Demo lo vuelve a publicar: la demo nueva empieza de cero
    finca/cmd/avisos         {"comprobar": true}: entra en el servidor de correo y sale, sin enviar nada
                             {"prueba": true}: manda un correo de prueba (no cuenta en el límite; uno por minuto)
Publica:
    finca/aviso/correo       cada correo: asunto, estado (enviado, error, sin_configurar, limite) y detalle
    finca/aviso/acceso       la respuesta a {"comprobar": true}
    finca/aviso/estado       (retenido) en marcha, si el correo está configurado y el límite; testamento: en_marcha false
Página:
    http://localhost:8090    los correos que ha mandado (o no, y por qué) y un botón para mandar uno de prueba
"""
import argparse
import json
import os
import queue
import signal
import smtplib
import ssl
import sys
import threading
import time
from collections import deque
from datetime import datetime
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from version import VERSION

AQUI = Path(__file__).resolve().parent
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Qué manda correo: averías de un equipo que alguien tiene que ir a arreglar (U2), y el gemelo caído (U3)
AVERIAS = {
    "sonda_caida": ("Sonda caída", "Revisar la sonda y su cable o conexión. Mientras no se arregle, este sector no "
                                   "tiene recomendación de riego."),
    "sonda_congelada": ("Sonda congelada", "Comprobar si la sonda está atascada o sin batería: repite siempre el mismo valor."),
    "sin_datos": ("Sector sin datos", "Revisar la sonda y su conexión con la pasarela."),
    "riego_sin_efecto": ("Riego sin efecto", "Revisar el gotero, la tubería y la colocación de la sonda: la válvula abre "
                                             "y la humedad no sube."),
    "gemelo_caido": ("Gemelo caído", "Volver a arrancar el servicio del gemelo (docker compose restart gemelo). Mientras "
                                     "tanto, Node-RED sigue validando y avisando; faltan la previsión y el residuo."),
}
# Lo que dice que una avería se ha arreglado: después, si vuelve a pasar, vuelve a mandar correo
ARREGLOS = {"sonda_recuperada": ("sonda_caida", "sonda_congelada"), "datos_recuperados": ("sin_datos",),
            "gemelo_vuelve": ("gemelo_caido",)}
REAVISO_S = 12 * 3600       # la misma avería sin arreglar, otra vez como mucho cada 12 h (en marcha de verdad)
PRUEBA_S = 60               # un correo de prueba por minuto como mucho
GUARDA = 30                 # los últimos correos que enseña la página


def config_desde_entorno(entorno=os.environ):
    usuario = entorno.get("CORREO_USUARIO", "").strip()
    puerto = int(entorno.get("CORREO_PUERTO", "") or 465)
    seguridad = entorno.get("CORREO_SEGURIDAD", "").strip().lower() or ("ssl" if puerto == 465 else "starttls" if puerto == 587 else "ninguna")
    return {
        "usuario": usuario,
        "clave": entorno.get("CORREO_CLAVE", "").replace(" ", "").strip(),     # Google la enseña en grupos de 4
        "para": entorno.get("CORREO_PARA", "").strip() or usuario,
        "servidor": entorno.get("CORREO_SERVIDOR", "").strip() or "smtp.gmail.com",
        "puerto": puerto,
        "seguridad": seguridad,
        "max_hora": max(1, int(entorno.get("CORREO_MAX_HORA", "") or 2)),
    }


def tapada(direccion):
    """a***@gmail.com: la página y el registro no enseñan la dirección entera."""
    if not direccion or "@" not in direccion:
        return "—"
    nombre, dominio = direccion.split("@", 1)
    return f"{nombre[:1]}***@{dominio}"


def hora_finca(ts):
    """'2025-08-13 07:10:00' → '13 ago 2025, 07:10'"""
    try:
        d = datetime.strptime(str(ts)[:16].replace("T", " "), "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    return f"{d.day} {MESES[d.month - 1]} {d.year}, {d:%H:%M}"


def hora_real(segundos):
    d = datetime.fromtimestamp(segundos)
    return f"{d.day} {MESES[d.month - 1]} {d.year}, {d:%H:%M:%S}"


def donde(sector, cultivo):
    if sector in (None, "", "todos", "gemelo"):
        return ""
    n = str(sector).replace("sector", "")
    c = str(cultivo or "").replace(" (", " en ").rstrip(")")
    return f"el sector {n}" + (f" ({c})" if c and c != "todos" else "")


class Decisor:
    """Decide qué correo sale y cuál no. No envía nada: así se prueba sin servidor de correo (pruebas/test_avisos_correo.py)."""

    def __init__(self, max_hora=2):
        self.max_hora = max_hora
        self.enviados = deque()          # cuándo salió cada correo de avería (para el límite por hora)
        self.avisados = {}               # (tipo, sector) → cuándo se avisó, hasta que se arregla
        self.gemelo = None               # último en_marcha visto (None: todavía nada)
        self.demo = None                 # ts del último finca/origen: cada ▶ trae uno nuevo
        self.origen = None               # 'registro', 'simulacion' o None (sensores en vivo)
        self.ultima_prueba = -1e18

    def _contar(self, ahora):
        while self.enviados and ahora - self.enviados[0] >= 3600:
            self.enviados.popleft()
        return len(self.enviados)

    def origen_nuevo(self, p):
        """Cada ▶ Demo vuelve a publicar finca/origen (retenido) con su hora: la demo nueva empieza de cero."""
        self.origen = p.get("origen") if isinstance(p, dict) else None
        marca = p.get("ts") if isinstance(p, dict) else None
        nueva = self.demo is not None and marca != self.demo
        if nueva:
            self.enviados.clear()
            self.avisados.clear()
        self.demo = marca
        return nueva

    def evento(self, topic, p, ahora):
        """Devuelve el aviso que pide correo ({tipo, sector, asunto, cuerpo, ...}) o None."""
        p = p if isinstance(p, dict) else {}
        if topic == "finca/gemelo/estado":
            if not isinstance(p.get("en_marcha"), bool):
                return None
            antes, self.gemelo = self.gemelo, p["en_marcha"]
            if antes is True and p["en_marcha"] is False:
                return self._aviso("gemelo_caido", "gemelo", None, "El servicio del gemelo (Python) ha dejado de "
                                   "responder: el broker ha publicado su testamento MQTT.", None, ahora)
            if antes is False and p["en_marcha"] is True:
                self._arreglado("gemelo_vuelve", "gemelo")
            return None
        if not topic.startswith("finca/alerta/"):
            return None
        partes = topic.split("/")
        tipo = p.get("tipo") or (partes[2] if len(partes) > 2 else "")
        sector = p.get("sector") or (partes[3] if len(partes) > 3 else "")
        if tipo in ARREGLOS:
            self._arreglado(tipo, sector)
            return None
        if tipo not in AVERIAS or tipo == "gemelo_caido":
            return None
        return self._aviso(tipo, sector, p.get("cultivo"), p.get("mensaje"), p.get("ts"), ahora)

    def _arreglado(self, tipo, sector):
        for t in ARREGLOS[tipo]:
            self.avisados.pop((t, sector), None)

    def _aviso(self, tipo, sector, cultivo, mensaje, ts, ahora):
        clave = (tipo, sector)
        if clave in self.avisados and ahora - self.avisados[clave] < REAVISO_S:
            return None                                   # ya avisado y sin arreglar: no se repite
        self.avisados[clave] = ahora
        titulo, que_hacer = AVERIAS[tipo]
        lugar = donde(sector, cultivo)
        sim = self.origen == "simulacion" and tipo != "gemelo_caido"
        pref = "SIMULACIÓN · " if sim else ""
        asunto = f"{pref}Gemelo del riego: {titulo}" + (f" en {lugar}" if lugar else "")
        h = hora_finca(ts) if ts else None
        de_donde = {"registro": " (registro real de 2025, reproducido en la demo)",
                    "simulacion": " (finca simulada: no son datos de la finca)"}.get(self.origen, "")
        texto = str(mensaje or "").strip()
        if texto and texto[-1] not in ".!?…":
            texto += "."
        cuerpo = "\n".join([
            f"{titulo}" + (f" en {lugar}." if lugar else "."), "",
            texto, "",
            f"Qué hacer: {que_hacer}", "",
            *( [f"Hora de la finca: {h}{de_donde}"] if h else [] ),
            f"Hora del aviso: {hora_real(ahora)}",
            "", "—",
            "Gemelo digital del riego · finca de Arnesano",
            "Este correo lo manda el servicio de avisos del kit cuando hay una avería que alguien tiene que ir a "
            f"arreglar: uno por avería y como mucho {self.max_hora} por hora. Lo demás está en la maqueta y en Grafana.",
        ])
        aviso = {"tipo": tipo, "sector": sector, "asunto": asunto, "cuerpo": cuerpo, "ts_finca": ts,
                 "simulacion": sim, "creado": ahora}
        if self._contar(ahora) >= self.max_hora:
            aviso["estado"] = "limite"
            aviso["detalle"] = f"no sale: ya van {self.max_hora} correos en la última hora"
        else:
            self.enviados.append(ahora)
        return aviso

    def prueba(self, ahora):
        if ahora - self.ultima_prueba < PRUEBA_S:
            return {"tipo": "prueba", "asunto": "Gemelo del riego: correo de prueba", "cuerpo": "", "creado": ahora,
                    "estado": "limite", "detalle": "uno por minuto como mucho: espera un poco"}
        self.ultima_prueba = ahora
        return {"tipo": "prueba", "sector": None, "asunto": "Gemelo del riego: correo de prueba", "simulacion": False,
                "creado": ahora, "cuerpo": "Si lees esto, los correos de averías de la finca te llegan bien.\n\n"
                f"Hora: {hora_real(ahora)}\n\n—\nGemelo digital del riego · finca de Arnesano"}


class Cartero:
    """Manda el correo con smtplib. Con conectar= se cambia la conexión (las pruebas usan una falsa)."""

    def __init__(self, cfg, conectar=None):
        self.cfg = cfg
        self.conectar = conectar or self._conectar

    @property
    def configurado(self):
        return bool(self.cfg["usuario"] and self.cfg["clave"] and self.cfg["para"])

    def _conectar(self):
        c = self.cfg
        if c["seguridad"] == "ssl":
            return smtplib.SMTP_SSL(c["servidor"], c["puerto"], timeout=20, context=ssl.create_default_context())
        s = smtplib.SMTP(c["servidor"], c["puerto"], timeout=20)
        if c["seguridad"] == "starttls":
            s.starttls(context=ssl.create_default_context())
        return s

    def _entrar(self):
        s = self.conectar()
        if self.cfg["clave"]:
            s.login(self.cfg["usuario"], self.cfg["clave"])
        return s

    def comprobar(self):
        """Entra en el servidor y sale, sin mandar nada: dice si el usuario y la contraseña valen."""
        if not self.configurado:
            return "sin_configurar", "faltan CORREO_USUARIO y CORREO_CLAVE en el fichero .env"
        try:
            s = self._entrar()
            s.quit()
            return "acceso_ok", f"{self.cfg['servidor']} acepta la cuenta {tapada(self.cfg['usuario'])}"
        except Exception as e:                       # cualquier fallo se dice, no tumba el servicio
            return "error", explicar(e, self.cfg)

    def enviar(self, asunto, cuerpo):
        if not self.configurado:
            return "sin_configurar", "no sale nada: faltan CORREO_USUARIO y CORREO_CLAVE en el fichero .env"
        m = EmailMessage()
        m["From"] = f"Gemelo del riego <{self.cfg['usuario']}>"
        m["To"] = self.cfg["para"]
        m["Subject"] = asunto
        m["Date"] = formatdate(localtime=True)
        m["Message-ID"] = make_msgid(domain="gemelo-riego.local")
        m.set_content(cuerpo, cte="quoted-printable")     # tildes y «» sin depender de 8BITMIME
        try:
            s = self._entrar()
            s.send_message(m)
            s.quit()
            return "enviado", f"{self.cfg['servidor']} lo ha aceptado para {tapada(self.cfg['para'])}"
        except Exception as e:
            return "error", explicar(e, self.cfg)


def explicar(e, cfg):
    if isinstance(e, smtplib.SMTPAuthenticationError):
        return (f"{cfg['servidor']} no acepta el usuario o la contraseña ({e.smtp_code}). Con Gmail hace falta una "
                "contraseña de aplicación, no la de la cuenta")
    if isinstance(e, ssl.SSLError):
        return (f"fallo de TLS con {cfg['servidor']} ({type(e).__name__}): puede que la red intercepte las conexiones; "
                "prueba con los datos del móvil")
    if isinstance(e, (TimeoutError, ConnectionError, OSError)) and not isinstance(e, smtplib.SMTPException):
        return (f"no llego a {cfg['servidor']}:{cfg['puerto']} ({type(e).__name__}): ¿hay internet? Algunas redes "
                "bloquean el correo saliente; prueba con los datos del móvil")
    return f"{type(e).__name__}: {e}"


class Servicio:
    """MQTT + cola de envío + página web. El correo sale en otro hilo: un servidor lento no frena los mensajes."""

    def __init__(self, cartero, decisor, publicar=None, reloj=time.time):
        self.cartero, self.decisor, self.reloj = cartero, decisor, reloj
        self.publicar = publicar or (lambda topic, payload, qos=1, retain=False: None)
        self.bandeja = deque(maxlen=GUARDA)
        self.cerrojo = threading.RLock()       # RLock: la prueba se encola desde dentro de mensaje()
        self.cola = queue.Queue()
        self.n = 0

    def estado(self, en_marcha=True):
        return {"en_marcha": en_marcha, "version": VERSION, "correo_configurado": self.cartero.configurado,
                "para": tapada(self.cartero.cfg["para"]), "servidor": self.cartero.cfg["servidor"],
                "max_hora": self.decisor.max_hora}

    def mensaje(self, topic, p):
        ahora = self.reloj()
        with self.cerrojo:
            if topic == "finca/origen":
                if self.decisor.origen_nuevo(p):
                    self.bandeja.appendleft({"separador": True, "creado": ahora,
                                             "texto": "Empieza la finca simulada (SIMULACIÓN): la cuenta vuelve a cero"
                                             if self.decisor.origen == "simulacion"
                                             else "Empieza una demo nueva: la cuenta vuelve a cero"})
                return None
            if topic == "finca/cmd/avisos":
                if isinstance(p, dict) and p.get("comprobar"):
                    self.cola.put(("comprobar", None))
                if isinstance(p, dict) and p.get("prueba"):
                    return self._encolar(self.decisor.prueba(ahora))
                return None
            aviso = self.decisor.evento(topic, p, ahora)
        return self._encolar(aviso) if aviso else None

    def _encolar(self, aviso):
        with self.cerrojo:
            self.n += 1
            aviso["id"] = f"correo-{self.n}"
            if "estado" not in aviso:
                aviso["estado"] = "enviando" if self.cartero.configurado else "sin_configurar"
                aviso["detalle"] = ("…" if self.cartero.configurado
                                    else "no sale nada: faltan CORREO_USUARIO y CORREO_CLAVE en el fichero .env")
                if self.cartero.configurado:
                    self.cola.put(("enviar", aviso))
            self.bandeja.appendleft(aviso)
        if aviso["estado"] != "enviando":
            self._contar(aviso)
        return aviso

    def _contar(self, aviso):
        print(f"[avisos] {aviso['id']} · {aviso['estado']} · {aviso['asunto']} · {aviso.get('detalle', '')}", flush=True)
        self.publicar("finca/aviso/correo", {k: aviso.get(k) for k in ("id", "tipo", "sector", "asunto", "estado", "detalle",
                                                                          "ts_finca", "simulacion")}, 1, False)

    def trabajar(self, una_vez=False):
        """Hilo de envío: saca de la cola y manda. Con una_vez=True, vacía la cola y vuelve (pruebas)."""
        while True:
            try:
                que, aviso = self.cola.get(timeout=0.2) if una_vez else self.cola.get()
            except queue.Empty:
                return
            if que == "comprobar":
                estado, detalle = self.cartero.comprobar()
                print(f"[avisos] comprobar acceso · {estado} · {detalle}", flush=True)
                self.publicar("finca/aviso/acceso", {"estado": estado, "detalle": detalle}, 1, False)
                continue
            estado, detalle = self.cartero.enviar(aviso["asunto"], aviso["cuerpo"])
            with self.cerrojo:
                aviso["estado"], aviso["detalle"] = estado, detalle
            self._contar(aviso)

    def para_la_pagina(self):
        with self.cerrojo:
            ahora = self.reloj()
            return {"configurado": self.cartero.configurado, "para": tapada(self.cartero.cfg["para"]),
                    "servidor": self.cartero.cfg["servidor"], "max_hora": self.decisor.max_hora,
                    "ultima_hora": self.decisor._contar(ahora), "correos": [dict(a) for a in self.bandeja]}

    def vaciar(self):
        with self.cerrojo:
            self.bandeja.clear()


def pagina_web(servicio, host, puerto):
    html = (AQUI / "avisos_correo.html").read_bytes()

    class Pagina(BaseHTTPRequestHandler):
        def _responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
            datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                return self._responder(200, html, "text/html; charset=utf-8")
            if self.path.startswith("/correos"):
                return self._responder(200, servicio.para_la_pagina())
            return self._responder(404, {"error": "no existe"})

        def do_POST(self):
            if self.path == "/prueba":
                a = servicio.mensaje("finca/cmd/avisos", {"prueba": True})
                return self._responder(200, {"ok": True, "estado": a["estado"] if a else None})
            if self.path == "/vaciar":
                servicio.vaciar()
                return self._responder(200, {"ok": True})
            return self._responder(404, {"error": "no existe"})

        def log_message(self, *args):          # sin una línea por cada consulta de la página
            pass

    srv = ThreadingHTTPServer((host, puerto), Pagina)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--broker", default=os.environ.get("MQTT_BROKER", "localhost"))
    ap.add_argument("--puerto", type=int, default=int(os.environ.get("MQTT_PUERTO", 1883)))
    ap.add_argument("--web-host", default=os.environ.get("AVISOS_WEB_HOST", "0.0.0.0"),
                    help="dónde escucha la página (en Docker 0.0.0.0; el docker-compose solo la abre en 127.0.0.1)")
    ap.add_argument("--web-puerto", type=int, default=int(os.environ.get("AVISOS_WEB_PUERTO", 8090)))
    args = ap.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    import paho.mqtt.client as mqtt

    cfg = config_desde_entorno()
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="avisos-correo-finca")
    servicio = Servicio(Cartero(cfg), Decisor(cfg["max_hora"]),
                        publicar=lambda t, p, q=1, r=False: c.publish(t, json.dumps(p, ensure_ascii=False), qos=q, retain=r))
    c.will_set("finca/aviso/estado", json.dumps({"en_marcha": False}), qos=1, retain=True)

    def al_conectar(cliente, userdata, flags, reason_code, properties=None):
        print(f"[avisos] conectado al broker ({reason_code})", flush=True)
        cliente.subscribe([("finca/alerta/#", 1), ("finca/gemelo/estado", 1), ("finca/origen", 1), ("finca/cmd/avisos", 1)])
        cliente.publish("finca/aviso/estado", json.dumps(servicio.estado(), ensure_ascii=False), qos=1, retain=True)

    def al_recibir(cliente, userdata, msg):
        try:
            p = json.loads(msg.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return
        try:
            servicio.mensaje(msg.topic, p)
        except Exception as e:                    # un mensaje raro no puede tumbar el servicio
            print(f"[avisos] error con {msg.topic}: {type(e).__name__}: {e}", flush=True)

    c.on_connect, c.on_message = al_conectar, al_recibir
    threading.Thread(target=servicio.trabajar, daemon=True).start()
    pagina_web(servicio, args.web_host, args.web_puerto)
    print(f"[avisos] versión {VERSION} · correo {'a ' + tapada(cfg['para']) + ' por ' + cfg['servidor'] if servicio.cartero.configurado else 'SIN CONFIGURAR (no sale nada; ver .env.ejemplo)'}"
          f" · como mucho {cfg['max_hora']} por hora · página en el puerto {args.web_puerto}", flush=True)
    while True:
        try:
            c.connect(args.broker, args.puerto, keepalive=30)
            break
        except OSError as e:
            print(f"[avisos] no llego al broker {args.broker}:{args.puerto} ({e}); reintento en 5 s", flush=True)
            time.sleep(5)
    c.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
