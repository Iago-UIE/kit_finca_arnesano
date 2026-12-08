"""Pruebas del servicio de avisos por correo (PRU-36 y PRU-37). Ejecutar: python -m pytest pruebas

PRU-36 · qué manda correo y cuántos: solo averías, una vez cada una, como mucho 2 por hora, de cero en cada ▶ Demo,
         y el gemelo caído aunque el gemelo no esté.
PRU-37 · el correo sale de verdad por SMTP (contra un servidor de correo local de mentira) y, si no puede salir,
         dice por qué; la página y lo publicado por MQTT no enseñan la dirección entera."""
import base64
import socket
import socketserver
import threading
from email import message_from_bytes, policy

import pytest

import avisos_correo as ac

T0 = 1_800_000_000.0          # una hora real cualquiera (segundos)


def alerta(tipo, sector="sector3", cultivo="tomate (maceta)", ts="2025-07-25 06:00:00", mensaje="texto de la regla"):
    return f"finca/alerta/{tipo}/{sector}", {"ts": ts, "sector": sector, "cultivo": cultivo, "tipo": tipo,
                                             "nivel": "alarma", "mensaje": mensaje}


@pytest.fixture
def d():
    d = ac.Decisor(max_hora=2)
    d.origen_nuevo({"origen": "registro", "ts": "2026-12-09T09:00:00Z"})     # la demo de agosto ya en marcha
    return d


# ---------------------------------------------------------------- PRU-36 · qué manda correo y cuántos
def test_pru36_el_paso_1_de_la_demo_manda_un_solo_correo_el_de_la_sonda_del_sector_3(d):
    # Lo que salta en los primeros 30 s de la demo de agosto (grabación del 3-dic): solo la sonda caída es una avería
    pasos = [alerta("regar", "sector1", "tomate (suelo)"), alerta("regar", "sector2", "tomate (suelo)"),
             alerta("regar", "sector4", "calabacín"), alerta("sonda_caida"),
             alerta("gemelo_sube_1h", "sector4", "calabacín"), alerta("red_caida", "todos", "todos"),
             alerta("red_recuperada", "todos", "todos"), alerta("regar", "sector4", "calabacín")]
    avisos = [a for i, (t, p) in enumerate(pasos) if (a := d.evento(t, p, T0 + i))]
    assert len(avisos) == 1
    a = avisos[0]
    assert a["tipo"] == "sonda_caida" and "estado" not in a                      # sale (no lo frena el límite)
    assert a["asunto"] == "Gemelo del riego: Sonda caída en el sector 3 (tomate en maceta)"
    assert "Qué hacer: Revisar la sonda" in a["cuerpo"]
    assert "Hora de la finca: 25 jul 2025, 06:00 (registro real de 2025, reproducido en la demo)" in a["cuerpo"]


def test_pru36_regar_el_peligro_la_red_y_el_residuo_no_mandan_correo(d):
    for tipo in ("regar", "peligro", "red_caida", "red_recuperada", "gemelo_sube", "gemelo_baja", "gemelo_sube_1h",
                 "datos_recuperados", "sonda_recuperada", "inventado"):
        assert d.evento(*alerta(tipo), T0) is None, tipo


def test_pru36_cada_averia_una_vez_hasta_que_se_arregla(d):
    assert d.evento(*alerta("sonda_caida"), T0)
    assert d.evento(*alerta("sonda_caida"), T0 + 60) is None                     # la misma, sin arreglar: no se repite
    assert d.evento(*alerta("sonda_recuperada"), T0 + 120) is None
    assert d.evento(*alerta("sonda_caida"), T0 + 4000)                           # se arregló y vuelve a pasar: otro correo
    assert d.evento(*alerta("sonda_caida", "sector4", "calabacín"), T0 + 4100)  # otra sonda es otra avería


def test_pru36_como_mucho_dos_por_hora_y_lo_que_pasa_del_limite_se_dice(d):
    a1 = d.evento(*alerta("sonda_caida"), T0)
    a2 = d.evento(*alerta("sin_datos", "sector4", "calabacín"), T0 + 10)
    a3 = d.evento(*alerta("riego_sin_efecto", "sector5", "arándano"), T0 + 20)
    assert "estado" not in a1 and "estado" not in a2
    assert a3["estado"] == "limite" and "ya van 2 correos en la última hora" in a3["detalle"]
    a4 = d.evento(*alerta("sonda_congelada", "sector2", "tomate (suelo)"), T0 + 3601)   # pasada la hora, vuelve a haber sitio
    assert "estado" not in a4


def test_pru36_cada_demo_empieza_de_cero_pero_un_mensaje_repetido_no(d):
    d.evento(*alerta("sonda_caida"), T0)
    d.evento(*alerta("sin_datos", "sector4", "calabacín"), T0 + 1)
    assert d.origen_nuevo({"origen": "registro", "ts": "2026-12-09T09:00:00Z"}) is False   # el mismo retenido otra vez
    assert d.evento(*alerta("sonda_caida"), T0 + 2) is None
    assert d.origen_nuevo({"origen": "simulacion", "ts": "2026-12-09T09:00:31Z"}) is True  # ▶ otra demo
    a = d.evento(*alerta("sonda_caida"), T0 + 3)
    assert "estado" not in a and a["asunto"].startswith("SIMULACIÓN · Gemelo del riego: Sonda caída")
    assert "(finca simulada: no son datos de la finca)" in a["cuerpo"] and a["simulacion"] is True


def test_pru36_gemelo_caido_solo_al_caerse_y_otra_vez_si_vuelve_a_caer(d):
    E = "finca/gemelo/estado"
    assert d.evento(E, {"en_marcha": True, "version": "7.2"}, T0) is None        # lo primero que se ve: no es un cambio
    assert d.evento(E, {"en_marcha": True}, T0 + 1) is None                      # el retenido repetido al cambiar de finca
    a = d.evento(E, {"en_marcha": False}, T0 + 2)                                # su testamento MQTT
    assert a["tipo"] == "gemelo_caido" and a["asunto"] == "Gemelo del riego: Gemelo caído"
    assert "Node-RED sigue validando y avisando" in a["cuerpo"]
    assert d.evento(E, {"en_marcha": False}, T0 + 3) is None
    assert d.evento(E, {"en_marcha": True}, T0 + 4) is None                      # vuelve: no manda correo
    assert d.evento(E, {"en_marcha": False}, T0 + 5)["tipo"] == "gemelo_caido"


def test_pru36_si_el_servicio_arranca_con_el_gemelo_ya_caido_no_lo_cuenta_como_caida(d):
    assert d.evento("finca/gemelo/estado", {"en_marcha": False}, T0) is None


def test_pru36_en_la_simulacion_el_gemelo_caido_no_lleva_el_rotulo_porque_el_servicio_es_de_verdad(d):
    d.origen_nuevo({"origen": "simulacion", "ts": "otra"})
    d.evento("finca/gemelo/estado", {"en_marcha": True}, T0)
    a = d.evento("finca/gemelo/estado", {"en_marcha": False}, T0 + 1)
    assert not a["asunto"].startswith("SIMULACIÓN") and a["simulacion"] is False


def test_pru36_el_correo_de_prueba_no_cuenta_en_el_limite_y_va_de_uno_en_uno(d):
    d.evento(*alerta("sonda_caida"), T0)
    d.evento(*alerta("sin_datos", "sector4", "calabacín"), T0 + 1)
    p = d.prueba(T0 + 2)
    assert "estado" not in p and p["asunto"] == "Gemelo del riego: correo de prueba"
    assert d.prueba(T0 + 30)["estado"] == "limite"
    assert "estado" not in d.prueba(T0 + 63)


# ---------------------------------------------------------------- PRU-37 · el correo sale (o dice por qué no)
class SMTPDeMentira(socketserver.StreamRequestHandler):
    """Lo justo de un servidor SMTP para smtplib: EHLO, AUTH PLAIN, MAIL, RCPT, DATA y QUIT. Guarda lo que recibe."""
    recibidos, claves = [], []

    def handle(self):
        di = lambda s: self.wfile.write((s + "\r\n").encode())       # noqa: E731
        di("220 smtp.de-mentira ESMTP")
        while True:
            linea = self.rfile.readline().decode("utf-8", "replace").strip()
            if not linea:
                return
            orden = linea.split(" ")[0].upper()
            if orden == "EHLO":
                di("250-smtp.de-mentira"); di("250-AUTH PLAIN"); di("250 8BITMIME")
            elif orden == "AUTH":
                usuario_clave = base64.b64decode(linea.split(" ")[2]).split(b"\0")
                SMTPDeMentira.claves.append((usuario_clave[1].decode(), usuario_clave[2].decode()))
                di("535 5.7.8 Username and Password not accepted" if usuario_clave[2] == b"mala" else "235 2.7.0 Accepted")
            elif orden in ("MAIL", "RCPT"):
                di("250 OK")
            elif orden == "DATA":
                di("354 adelante")
                datos = []
                while (l := self.rfile.readline()) not in (b".\r\n", b""):
                    datos.append(l[1:] if l.startswith(b"..") else l)
                SMTPDeMentira.recibidos.append(b"".join(datos))
                di("250 OK: queued")
            elif orden == "QUIT":
                di("221 adiós")
                return
            else:
                di("250 OK")


@pytest.fixture
def servidor():
    SMTPDeMentira.recibidos, SMTPDeMentira.claves = [], []
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), SMTPDeMentira)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()
    srv.server_close()


def cfg(puerto, **mas):
    c = ac.config_desde_entorno({"CORREO_USUARIO": "riego.prueba@example.com", "CORREO_CLAVE": "abcd efgh ijkl mnop",
                                 "CORREO_SERVIDOR": "127.0.0.1", "CORREO_PUERTO": str(puerto)})
    c.update(mas)
    return c


def test_pru37_la_configuracion_sale_del_entorno_con_valores_de_gmail_por_defecto():
    c = ac.config_desde_entorno({"CORREO_USUARIO": "a@b.es", "CORREO_CLAVE": "abcd efgh ijkl mnop"})
    assert (c["servidor"], c["puerto"], c["seguridad"], c["para"], c["clave"], c["max_hora"]) == \
           ("smtp.gmail.com", 465, "ssl", "a@b.es", "abcdefghijklmnop", 2)
    assert ac.config_desde_entorno({"CORREO_PUERTO": "587"})["seguridad"] == "starttls"
    assert ac.Cartero(ac.config_desde_entorno({})).configurado is False
    assert ac.tapada("ana.prueba@example.com") == "a***@example.com" and ac.tapada("") == "—"


def test_pru37_el_correo_sale_por_smtp_con_su_asunto_su_texto_y_la_contrasena_sin_espacios(servidor, d):
    cartero = ac.Cartero(cfg(servidor))
    a = d.evento(*alerta("sonda_caida", mensaje="La sonda marca 0 % desde hace 6 h"), T0)
    estado, detalle = cartero.enviar(a["asunto"], a["cuerpo"])
    assert estado == "enviado" and "r***@example.com" in detalle
    assert SMTPDeMentira.claves == [("riego.prueba@example.com", "abcdefghijklmnop")]
    m = message_from_bytes(SMTPDeMentira.recibidos[0], policy=policy.default)
    assert m["Subject"] == "Gemelo del riego: Sonda caída en el sector 3 (tomate en maceta)"
    assert m["To"] == "riego.prueba@example.com" and "Gemelo del riego" in m["From"]
    assert "La sonda marca 0 % desde hace 6 h" in m.get_content() and "Qué hacer" in m.get_content()


def test_pru37_si_no_puede_salir_dice_por_que_sin_tumbar_el_servicio(servidor):
    estado, detalle = ac.Cartero(cfg(servidor, clave="mala")).enviar("asunto", "cuerpo")
    assert estado == "error" and "contraseña de aplicación" in detalle
    with socket.socket() as s:                       # un puerto donde no escucha nadie
        s.bind(("127.0.0.1", 0)); libre = s.getsockname()[1]
    estado, detalle = ac.Cartero(cfg(libre)).enviar("asunto", "cuerpo")
    assert estado == "error" and "¿hay internet?" in detalle
    estado, detalle = ac.Cartero(ac.config_desde_entorno({})).enviar("asunto", "cuerpo")
    assert estado == "sin_configurar" and ".env" in detalle


def test_pru37_comprobar_entra_en_el_servidor_sin_mandar_nada(servidor):
    assert ac.Cartero(cfg(servidor)).comprobar()[0] == "acceso_ok"
    assert SMTPDeMentira.recibidos == [] and len(SMTPDeMentira.claves) == 1
    assert ac.Cartero(cfg(servidor, clave="mala")).comprobar()[0] == "error"
    assert ac.Cartero(ac.config_desde_entorno({})).comprobar()[0] == "sin_configurar"


def test_pru37_el_servicio_encola_envia_y_publica_sin_la_direccion_entera(servidor):
    publicado = []
    reloj = iter(range(int(T0), int(T0) + 100))
    s = ac.Servicio(ac.Cartero(cfg(servidor)), ac.Decisor(2), publicar=lambda *a: publicado.append(a),
                    reloj=lambda: float(next(reloj)))
    s.mensaje("finca/origen", {"origen": "registro", "ts": "uno"})
    s.mensaje("finca/gemelo/estado", {"en_marcha": True})
    a = s.mensaje(*alerta("sonda_caida"))
    assert a["estado"] == "enviando"
    s.mensaje("finca/gemelo/estado", {"en_marcha": False})
    s.trabajar(una_vez=True)
    pagina = s.para_la_pagina()
    assert [c["estado"] for c in pagina["correos"]] == ["enviado", "enviado"]
    assert pagina["para"] == "r***@example.com" and pagina["ultima_hora"] == 2 and len(SMTPDeMentira.recibidos) == 2
    assert all(t == "finca/aviso/correo" for t, *_ in publicado)
    assert "riego.prueba@example.com" not in repr(publicado) + repr(pagina)
    # Otra ▶: una raya en la página y la cuenta a cero
    s.mensaje("finca/origen", {"origen": "simulacion", "ts": "dos"})
    assert s.para_la_pagina()["correos"][0]["separador"] is True and s.para_la_pagina()["ultima_hora"] == 0


def test_pru37_sin_configurar_no_sale_nada_pero_la_pagina_ensena_lo_que_se_mandaria():
    s = ac.Servicio(ac.Cartero(ac.config_desde_entorno({})), ac.Decisor(2), reloj=lambda: T0)
    s.mensaje("finca/origen", {"origen": "registro", "ts": "uno"})
    a = s.mensaje(*alerta("sonda_caida"))
    assert a["estado"] == "sin_configurar" and s.cola.empty()
    assert s.para_la_pagina()["correos"][0]["asunto"].startswith("Gemelo del riego: Sonda caída")
