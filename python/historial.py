"""Memoria horaria del servicio: lo que ha pasado en la finca, hora a hora.

El servicio la rellena con lo que llega por MQTT (meteo, riego, humedad y alertas) y de ella salen
los KPI (kpis.py) y las respuestas del asistente (asistente.py). Es la misma agregación que hace
datos.horario() con el CSV:
    - humedad: media de las lecturas válidas de la hora; con menos de 3 lecturas, la hora no tiene dato
    - riego: litros sumados en la hora
    - meteo: ET0 FAO-56 y lluvia medias de la hora (mm/h → mm en esa hora)

Reloj: manda la hora de los datos (`ts`), no la del ordenador. Así funciona igual en la demo
acelerada que con sensores reales. Si la hora de los datos vuelve atrás, la reproducción ha vuelto
a empezar y la memoria se vacía.

Lectura válida (la misma regla que la sombra digital y el vigilante de Node-RED):
    0 ≤ humedad ≤ 100, y no estar en una racha de 36 ceros seguidos (6 h en 0 % = sonda caída).
"""
from collections import deque
from datetime import datetime, timedelta

CEROS_SONDA_CAIDA = 36          # 6 h de lecturas en 0 % (como «sonda_caida» en Node-RED)
LECTURAS_POR_HORA = 6           # una cada 10 min
MIN_LECTURAS_HORA = 3           # como datos.horario()


def a_fecha(v):
    if isinstance(v, datetime):
        return v.replace(tzinfo=None)
    return datetime.fromisoformat(str(v).replace(" ", "T")[:19])


def _media(v):
    return sum(v) / len(v) if v else None


class Historial:
    def __init__(self, sectores=(1, 2, 3, 4, 5), horas_max=24 * 120, alertas_max=5000):
        self.sectores = tuple(sectores)
        self.horas = deque(maxlen=horas_max)     # horas cerradas, de la más antigua a la más reciente
        self.alertas = deque(maxlen=alertas_max)
        self.reiniciar()

    def reiniciar(self):
        self.horas.clear()
        self.alertas.clear()
        self.abierta = None
        self.reloj = None                        # última hora de datos vista
        self.ultima = {}                         # sector → (ts, humedad) de la última lectura válida
        self.ceros = {n: 0 for n in self.sectores}
        self.tardias = 0                         # mensajes que llegan con una hora ya cerrada

    # ------------------------------------------------------------------ reloj de los datos
    @staticmethod
    def _hora(ts):
        return ts.replace(minute=0, second=0, microsecond=0)

    def _nueva(self, hora):
        return {"hora": hora, "et0": [], "lluvia": [], "b": {},
                "sec": {n: {"th": [], "litros": 0.0} for n in self.sectores}}

    def _cerrar(self, a):
        h = {"hora": a["hora"], "et0": _media(a["et0"]), "lluvia": _media(a["lluvia"]) or 0.0,
             "b": dict(a["b"]), "theta": {}, "lecturas": {}, "litros": {}}
        for n, s in a["sec"].items():
            h["lecturas"][n] = len(s["th"])
            h["theta"][n] = _media(s["th"]) if len(s["th"]) >= MIN_LECTURAS_HORA else None
            h["litros"][n] = s["litros"]
        self.horas.append(h)
        return h

    def avanzar(self, ts):
        """Lleva el reloj hasta `ts`. Devuelve las horas que se cierran (vacías si hubo un hueco).

        Devuelve None si `ts` es anterior a la hora abierta (mensaje tardío o reproducción reiniciada).
        """
        ts = a_fecha(ts)
        hora = self._hora(ts)
        if self.abierta is None:
            self.abierta = self._nueva(hora)
            self.reloj = ts
            return []
        if hora < self.abierta["hora"]:
            return None
        self.reloj = max(self.reloj, ts)
        if hora == self.abierta["hora"]:
            return []
        cerradas = [self._cerrar(self.abierta)]
        sig = self.abierta["hora"] + timedelta(hours=1)
        while sig < hora and len(cerradas) < self.horas.maxlen:     # hueco: horas sin nada
            cerradas.append(self._cerrar(self._nueva(sig)))
            sig += timedelta(hours=1)
        self.abierta = self._nueva(hora)
        return cerradas

    # ------------------------------------------------------------------ entradas
    def meteo(self, ts, et0, lluvia):
        """Devuelve las horas cerradas (o None si el dato es de antes: reproducción reiniciada)."""
        cerradas = self.avanzar(ts)
        if cerradas is None:
            return None
        self.abierta["et0"].append(float(et0))
        self.abierta["lluvia"].append(float(lluvia or 0.0))
        return cerradas

    def riego(self, n, ts, litros):
        if n not in self.sectores or self.avanzar(ts) is None:
            self.tardias += 1
            return
        self.abierta["sec"][n]["litros"] += float(litros or 0.0)

    def suelo(self, n, ts, humedad):
        """Anota una lectura. Devuelve True si es válida (cuenta para los KPI y el asistente)."""
        if n not in self.sectores:
            return False
        if self.avanzar(ts) is None:
            self.tardias += 1
            return False
        if humedad is None or not 0 <= humedad <= 100:
            return False
        self.ceros[n] = self.ceros[n] + 1 if humedad == 0 else 0
        if self.ceros[n] >= CEROS_SONDA_CAIDA:
            return False
        self.abierta["sec"][n]["th"].append(float(humedad))
        self.ultima[n] = (a_fecha(ts), float(humedad))
        return True

    def anotar_b(self, n, b):
        """b del gemelo en esta hora (para repetir sus previsiones con el b que tenía)."""
        if self.abierta is not None:
            self.abierta["b"][n] = float(b)

    def alerta(self, d):
        """Apunta un aviso. Llegan con QoS 1 («al menos una vez»), así que el mismo aviso puede llegar dos
        veces: se reconoce por (ts, sector, tipo) y no se cuenta de nuevo."""
        if not d.get("ts"):
            return False
        clave = (d.get("ts"), d.get("sector"), d.get("tipo"))
        for a in list(self.alertas)[-30:]:
            if (a.get("ts"), a.get("sector"), a.get("tipo")) == clave:
                return False
        self.alertas.append(d)
        return True

    # ------------------------------------------------------------------ consultas
    def entre(self, desde, hasta):
        """Horas cerradas con desde ≤ hora < hasta."""
        return [h for h in self.horas if desde <= h["hora"] < hasta]

    def ultimas(self, n_horas):
        return list(self.horas)[-n_horas:]

    def alertas_entre(self, desde, hasta, sector=None):
        out = []
        for a in self.alertas:
            try:
                t = a_fecha(a["ts"])
            except (ValueError, TypeError):
                continue
            if desde <= t < hasta and (sector is None or a.get("sector") in (sector, "todos")):
                out.append(a)
        return out
