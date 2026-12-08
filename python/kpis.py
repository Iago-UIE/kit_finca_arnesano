"""Tres KPI con definición cerrada (S12, Tarea U3): fórmula, ventana, denominador, umbral y decisión.

Un KPI sin fuente de datos es una promesa, no un indicador: por eso hay uno descartado.
Todos se calculan al cerrar cada hora de datos y se publican en finca/gemelo/kpi/sectorN.

Frescura del panel (reglas R1-R4 de la S12):
  R1 cada mensaje declara su edad máxima admisible (`edad_max_min`)
  R2 cada valor dice cuándo se midió (`ultima_lectura`, hora de la finca)
  R3 si el dato del sector es más viejo que lo admisible, `caducado` = true y el panel lo pinta en gris
  R4 la pérdida de conexión se ve: el servicio deja su testamento MQTT (finca/gemelo/estado, en_marcha=false)
     y Node-RED avisa de `red_caida`
"""
from collections import deque
from math import sqrt

DEFINICIONES = {
    "horas_estres_24h": {
        "nombre": "Horas en estrés hídrico", "unidad": "h",
        "formula": "nº de horas de las últimas 24 con humedad media < MADP del cultivo",
        "ventana": "24 h móviles (hora de la finca), se recalcula cada hora",
        "denominador": "horas con dato (≥ 3 lecturas válidas); se publica como horas_con_dato_24h",
        "umbral": "≥ 6 h", "estado_si_supera": "aviso",
        "decision": "revisar la programación del riego del sector (o la sonda si la disponibilidad es < 90 %)",
        "fuente": "measurement suelo (humedad) + umbral MADP del README del dataset",
    },
    "disponibilidad_24h": {
        "nombre": "Disponibilidad del dato de humedad", "unidad": "%",
        "formula": "lecturas válidas en 24 h / 144 lecturas esperadas × 100",
        "ventana": "24 h móviles", "denominador": "144 (una lectura cada 10 min)",
        "umbral": "< 90 %", "estado_si_supera": "aviso",
        "decision": "no decidir el riego de ese sector con el gemelo hasta revisar la sonda o la red",
        "fuente": "lecturas que llegan por MQTT (misma regla de validez que la sombra digital)",
    },
    "habilidad_7d": {
        "nombre": "Habilidad del gemelo frente a la persistencia", "unidad": "",
        "formula": "1 − RMSE(gemelo a 24 h) / RMSE(persistencia a 24 h), con las entradas que hubo",
        "ventana": "previsiones cuyo instante objetivo cae en los últimos 7 días (una por hora)",
        "denominador": "nº de pares previsión-medida (mínimo 24); se publica como pares_7d",
        "umbral": "< 0,1", "estado_si_supera": "aviso",
        "decision": "no usar la previsión del gemelo para decidir el riego de ese sector; revisar y reentrenar",
        "fuente": "measurement suelo + el modelo de previsión del sector (modelos/gemelo.json)",
        "nota": "si la persistencia ya acierta (RMSE < 0,5 pp en 24 h) el sector no cambia y la habilidad no se calcula",
    },
}
DESCARTADO = {
    "eficiencia_uso_agua": {
        "nombre": "Eficiencia del uso del agua (kg de fruto por m³)",
        "motivo": "el dataset no trae cosecha ni superficie por sector: sin fuente, sería una promesa",
    },
}

UMBRAL_ESTRES_H = 6
UMBRAL_DISPONIBILIDAD = 90.0
UMBRAL_HABILIDAD = 0.1
MIN_PARES = 24
MIN_RMSE_PERSISTENCIA = 0.5
EDAD_MAX_MIN = 30           # R1: tres lecturas sin llegar (10 min cada una) y el dato del sector caduca
HORIZONTE_H = 24
VENTANA_HAB_H = 24 * 7


def _rmse(v):
    return sqrt(sum(x * x for x in v) / len(v)) if v else None


class CalculadorKPI:
    """Calcula los tres KPI de cada sector a partir del Historial.

    `prevision` = {sector: función f(θ, ET0, q, P, b) del modelo de previsión del sector} para la
    habilidad. Los pares de la habilidad se calculan una vez por hora (cuando se cierra la hora
    objetivo) y se guardan: repetir la cuenta con el b que tenía el gemelo al empezar cada previsión.
    """

    def __init__(self, historial, umbrales, prevision=None, modelo_prevision=None):
        self.h = historial
        self.umbrales = umbrales                     # {n: {"madp": ..}}
        self.prevision = prevision or {}
        self.modelo_prevision = modelo_prevision or {}
        self.reiniciar()

    def reiniciar(self):
        self.pares = {n: deque(maxlen=VENTANA_HAB_H) for n in self.h.sectores}
        self.ultimo_par = {}                         # hora objetivo del último par calculado

    # ------------------------------------------------------------------ habilidad
    def _nuevo_par(self, n, horas):
        f = self.prevision.get(n)
        if f is None or len(horas) < HORIZONTE_H + 1:
            return
        w = horas[-(HORIZONTE_H + 1):]
        if any(x["theta"][n] is None for x in w):
            return
        if (w[-1]["hora"] - w[0]["hora"]).total_seconds() != HORIZONTE_H * 3600:
            return
        th0 = w[0]["theta"][n]
        b = w[0]["b"].get(n)
        sim = th0
        for x in w[:-1]:
            sim = min(max(sim + f(sim, x["et0"] or 0.0, x["litros"][n], x["lluvia"] or 0.0, b), 0.0), 100.0)
        real = w[-1]["theta"][n]
        self.pares[n].append((w[-1]["hora"], sim - real, th0 - real))

    # ------------------------------------------------------------------ cálculo
    def calcular(self, n):
        horas = self.h.ultimas(HORIZONTE_H + 1)
        if not horas or self.h.reloj is None:
            return None
        if self.ultimo_par.get(n) != horas[-1]["hora"]:      # un par por hora objetivo, aunque se pregunte dos veces
            self._nuevo_par(n, horas)
            self.ultimo_par[n] = horas[-1]["hora"]
        fin = horas[-1]["hora"]
        reloj = self.h.reloj
        ult24 = horas[-24:]
        con_dato = [x for x in ult24 if x["theta"][n] is not None]
        madp = self.umbrales[n]["madp"]
        estres = sum(1 for x in con_dato if x["theta"][n] < madp)
        lecturas = sum(x["lecturas"][n] for x in ult24)
        esperadas = 6 * len(ult24)
        disp = round(100.0 * lecturas / esperadas, 1) if esperadas else None

        pares = [p for p in self.pares[n] if (fin - p[0]).total_seconds() < VENTANA_HAB_H * 3600]
        rg, rp = _rmse([p[1] for p in pares]), _rmse([p[2] for p in pares])
        hab, motivo = None, None
        if n not in self.prevision:
            motivo = "sector sin gemelo"
        elif len(pares) < MIN_PARES:
            motivo = f"solo {len(pares)} pares de previsión (mínimo {MIN_PARES})"
        elif rp < MIN_RMSE_PERSISTENCIA:
            motivo = f"el sector apenas cambia en 24 h (persistencia {rp:.2f} pp): no hay nada que prever"
        else:
            hab = round(1.0 - rg / rp, 3)

        ult = self.h.ultima.get(n)
        edad = None if ult is None else round((reloj - ult[0]).total_seconds() / 60.0)
        caducado = edad is None or edad > EDAD_MAX_MIN
        estado = {
            "horas_estres_24h": "sin_dato" if not con_dato else ("aviso" if estres >= UMBRAL_ESTRES_H else "ok"),
            "disponibilidad_24h": "aviso" if disp is not None and disp < UMBRAL_DISPONIBILIDAD else "ok",
            "habilidad_7d": "sin_dato" if hab is None else ("aviso" if hab < UMBRAL_HABILIDAD else "ok"),
        }
        return {
            "ts": reloj.strftime("%Y-%m-%d %H:%M:%S"),
            "hora_cerrada": fin.strftime("%Y-%m-%d %H:%M:%S"),
            "sector": f"sector{n}",
            "horas_estres_24h": estres if con_dato else None,
            "horas_con_dato_24h": len(con_dato),
            "disponibilidad_24h": disp,
            "lecturas_24h": lecturas,
            "habilidad_7d": hab,
            "habilidad_motivo": motivo,
            "pares_7d": len(pares),
            "rmse_gemelo_7d": None if rg is None else round(rg, 2),
            "rmse_persistencia_7d": None if rp is None else round(rp, 2),
            "modelo_prevision": self.modelo_prevision.get(n),
            "ultima_lectura": None if ult is None else ult[0].strftime("%Y-%m-%d %H:%M:%S"),
            "humedad": None if ult is None else ult[1],
            "edad_dato_min": edad,
            "edad_max_min": EDAD_MAX_MIN,
            "caducado": caducado,
            "estado": estado,
        }
