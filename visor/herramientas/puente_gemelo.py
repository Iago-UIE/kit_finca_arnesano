#!/usr/bin/env python3
"""Puente para grabar la demo sin broker: el Núcleo del servicio del gemelo (el mismo código que corre en
Docker) recibe por stdin lotes de mensajes MQTT [[topic, payload], …] y devuelve por stdout, en una línea,
lo que publicaría [[topic, payload], …]. Lo usa grabar.js."""
import json
import math
import os
import sys
from pathlib import Path

KIT = Path(os.environ.get("KIT_FINCA", Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(KIT / "python"))

protocolo = os.fdopen(os.dup(1), "w", encoding="utf-8")   # la salida de datos
sys.stdout = sys.stderr                                    # los print() del servicio van a stderr

from asistente import Registro          # noqa: E402
from gemelo_servicio import Nucleo      # noqa: E402


def limpio(x):
    """JSON válido para JavaScript: sin NaN ni infinitos."""
    if isinstance(x, float):
        return None if (math.isnan(x) or math.isinf(x)) else x
    if isinstance(x, dict):
        return {k: limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    return x


info = json.loads((KIT / "python" / "modelos" / "gemelo.json").read_text(encoding="utf-8"))
simulada = KIT / "python" / "modelos" / "gemelo_simulada.json"
nucleo = Nucleo(info, registro=Registro(None),
                info_simulada=json.loads(simulada.read_text(encoding="utf-8")) if simulada.exists() else None)
if os.environ.get("GEMELO_ORIGEN"):          # grabar.js --simulacion: la finca simulada, con su gemelo
    nucleo.cambiar_origen({"origen": os.environ["GEMELO_ORIGEN"]})
for linea in sys.stdin:
    salida = []
    for topic, payload in json.loads(linea):
        for t, p, _qos, _retain in nucleo.mensaje(topic, payload):
            salida.append([t, limpio(p)])
    protocolo.write(json.dumps(salida, ensure_ascii=False) + "\n")
    protocolo.flush()
