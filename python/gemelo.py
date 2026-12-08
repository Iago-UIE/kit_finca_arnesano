"""El gemelo de un sector, lectura a lectura (lo usan el servicio MQTT y el entrenamiento).

En cada lectura de humedad (cada 10 min):
1. Predice la lectura con el balance FAO-56 y con la ecuación de SINDy, a partir de la
   anterior y de lo que ha pasado entre medias (ET0, litros, lluvia).
2. Residuo = medida - predicción. Un residuo grande y que se repite indica algo que el modelo
   no conoce: un riego que no está en el registro, una fuga, una sonda que falla.
3. Asimila la medida (el gemelo vuelve a partir del dato real) salvo si es un pico suelto.
4. Recalibra en línea el coeficiente de evapotranspiración b con mínimos cuadrados recursivos.
5. Mira hacia delante: humedad dentro de 24 h si no se riega y horas hasta el umbral de riego,
   con la ET0 de las últimas 24 h como previsión. Para prever usa el modelo que ganó en el
   periodo de prueba de ese sector (`modelo_prevision` en gemelo.json: SINDy o FAO-56 + RLS).

Solo necesita numpy: el entrenamiento pesado (SINDy, PINN) se hace fuera y deja los
parámetros en modelos/gemelo.json.
"""
from collections import deque
from datetime import datetime

import numpy as np

from modelos import TERMINOS, RLSb

PICO = 15.0            # pp: más lejos de lo previsto que esto y sin repetirse = pico de la sonda


def _ts(v):
    if isinstance(v, datetime):
        return v
    return datetime.fromisoformat(str(v).replace(" ", "T")[:19])


class GemeloSector:
    def __init__(self, sector, conf):
        self.sector = sector
        self.conf = conf
        fao = conf["fao"]
        self.a, self.b0, self.theta_r = fao["a"], fao["b"], fao["theta_r"]
        self.k, self.c, self.cc = fao["k"], fao["c"], fao["cc"]
        self.sindy = conf.get("sindy", {})
        self.inicio = conf["umbrales"]["inicio"]
        self.umbral_residuo = conf.get("umbral_residuo", 3.0)
        self.umbral_residuo_1h = conf.get("umbral_residuo_1h", 3.0)
        self.rls = RLSb(self.b0, lam=conf.get("rls_lambda", 0.98))
        self.modelo_prevision = conf.get("modelo_prevision", "fao_rls")
        self.reiniciar()

    def reiniciar(self):
        self.theta = None          # última humedad aceptada
        self.ts = None
        self.et0 = 0.0             # mm/h en el último dato de meteo
        self.lluvia = 0.0          # mm/h
        self.q = 0.0               # L/h del último dato de riego
        self.historia_et0 = deque(maxlen=24 * 6)
        self.pasos = deque(maxlen=6)  # última hora de pasos (θ de partida, dt, ET0, q, P) para el residuo a 1 h
        self.pico_pendiente = None
        self.hora = None           # acumuladores de la hora en curso para el RLS
        self.ultimo_riego = None   # ts del último riego registrado o subida sin explicar
        self.rls.reiniciar()

    # ------------------------------------------------------------------ entradas
    def meteo(self, ts, et0, lluvia=0.0):
        self.et0 = float(et0)
        self.lluvia = float(lluvia or 0.0)
        self.historia_et0.append(self.et0)

    def riego(self, ts, litros_10min):
        self.q = float(litros_10min or 0.0) * 6.0       # L en 10 min → L/h

    # ------------------------------------------------------------------ modelos
    def f_fao(self, th, e, q, p, b=None):
        b = self.rls.b if b is None else b
        return (self.a * q * (1 - th / 100) - b * e * max(th - self.theta_r, 0.0)
                - self.k * max(th - self.cc, 0.0) + self.c * p)

    def f_sindy(self, th, e, q, p):
        x = np.float64(th / 100.0)
        return float(sum(c * TERMINOS[n](x, e, q, p) for n, c in self.sindy.items()))

    def f_prev(self, th, e, q, p, b=None):
        """Modelo de previsión del sector (el que ganó en la prueba)."""
        if self.modelo_prevision == "sindy":
            return self.f_sindy(th, e, q, p)
        return self.f_fao(th, e, q, p, b)

    def sabe_regar(self):
        """¿Conoce el modelo cuánto sube la humedad con un riego? (a ≈ 0: el registro no lo explica)"""
        return self.a > 1e-3

    def _perfil_et0(self):
        """ET0 horaria de las próximas 24 h = la de las últimas 24 h (persistencia del tiempo)."""
        h = list(self.historia_et0)
        if len(h) < 6:
            return [self.et0] * 24
        n = len(h) // 6 * 6
        horas = [float(np.mean(h[i:i + 6])) for i in range(0, n, 6)]
        while len(horas) < 24:
            horas = horas + horas[:24 - len(horas)]
        return horas[:24]

    def mirar_adelante(self, theta, horas=72, litros_ahora=0.0, factor_et0=1.0, f=None):
        """Trayectoria horaria sin riego (salvo `litros_ahora` en la primera hora)."""
        f = f or self.f_prev
        perfil = self._perfil_et0()
        th = [float(theta)]
        for i in range(horas):
            q = litros_ahora if i == 0 else 0.0
            th.append(min(max(th[-1] + f(th[-1], perfil[i % 24] * factor_et0, q, 0.0), 0.0), 100.0))
        return th

    @staticmethod
    def horas_hasta(tray, umbral):
        """Primera hora en la que la trayectoria queda POR DEBAJO del umbral (estricto, como la regla del dataset
        «regar por debajo de» y como la clase y la regla de riego de Node-RED). Justo en el umbral todavía no."""
        for i, v in enumerate(tray):
            if v < umbral:
                return i
        return None

    # ------------------------------------------------------------------ lectura de humedad
    def lectura(self, ts, theta):
        ts, theta = _ts(ts), float(theta)
        if self.ts is not None and ts < self.ts:
            self.reiniciar()                   # la reproducción ha vuelto a empezar
        if self.theta is None or self.ts is None or (ts - self.ts).total_seconds() > 3 * 3600 \
                or ts <= self.ts:
            # primera lectura o hueco largo: el gemelo arranca desde el dato real
            self.theta, self.ts, self.pico_pendiente, self.hora = theta, ts, None, None
            self.pasos.clear()
            return None
        dt = (ts - self.ts).total_seconds() / 3600
        e, q, p = self.et0, self.q, self.lluvia
        pred_fao = min(max(self.theta + dt * self.f_fao(self.theta, e, q, p), 0.0), 100.0)
        pred_sindy = min(max(self.theta + dt * self.f_sindy(self.theta, e, q, p), 0.0), 100.0)
        residuo = theta - pred_fao
        # residuo a 1 h (multiescala): lo que prevé el gemelo desde la lectura de hace una hora, sin
        # asimilar entre medias. Un riego que no está en el registro es un escalón: en el residuo de
        # 10 min deja una sola lectura rara (y el gemelo lo asimila); en el de 1 h dura una hora.
        self.pasos.append((self.theta, dt, e, q, p))
        residuo_1h = None
        if len(self.pasos) == self.pasos.maxlen and sum(x[1] for x in self.pasos) <= 1.5:
            th1 = self.pasos[0][0]
            for _, dti, ei, qi, pi in self.pasos:
                th1 = min(max(th1 + dti * self.f_fao(th1, ei, qi, pi), 0.0), 100.0)
            residuo_1h = round(theta - th1, 2)

        pico = False
        if abs(residuo) > PICO and self.pico_pendiente is None:
            pico = True                        # se espera a la siguiente lectura para creerlo
            self.pico_pendiente = theta
        else:
            self.pico_pendiente = None
            self._rls(ts, dt, e, q, p, theta)
            self.theta = theta
        self.ts = ts

        tray = self.mirar_adelante(self.theta)
        h_riego = self.horas_hasta(tray, self.inicio)      # 0 = ya está por debajo del umbral de riego
        return {
            "ts": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "sector": f"sector{self.sector}",
            "medida": theta,
            "fao": round(pred_fao, 2),
            "sindy": round(pred_sindy, 2),
            "residuo": round(residuo, 2),
            "residuo_sindy": round(theta - pred_sindy, 2),
            "residuo_1h": residuo_1h,
            "umbral_residuo_1h": self.umbral_residuo_1h,
            "umbral_residuo": self.umbral_residuo,
            "pico": pico,
            "b": round(self.rls.b, 5),
            "et0": round(e, 3),
            "prevision_24h": round(tray[24], 1),
            "horas_hasta_riego": h_riego,          # None = más de 72 h
            "umbral_riego": self.inicio,
            "modelo_prevision": self.modelo_prevision,
        }

    def _rls(self, ts, dt, e, q, p, theta_nueva):
        """Acumula la hora y, al cerrarla, corrige b si la hora ha sido limpia y lejos de un riego."""
        hora = ts.replace(minute=0, second=0)
        if self.hora is None or self.hora["hora"] != hora:
            if self.hora is not None and self.hora["limpia"] and self.hora["q"] == 0:
                lejos = self.ultimo_riego is None or (self.hora["hora"] - self.ultimo_riego).total_seconds() >= 3 * 3600
                if lejos:
                    self.rls.actualizar(self.hora["phi"], self.hora["dtheta"] - self.hora["otros"])
            self.hora = {"hora": hora, "dtheta": 0.0, "phi": 0.0, "otros": 0.0, "q": 0.0, "limpia": True}
        th = self.theta
        self.hora["dtheta"] += theta_nueva - th
        self.hora["phi"] += -dt * e * max(th - self.theta_r, 0.0)
        self.hora["otros"] += dt * (self.a * q * (1 - th / 100) - self.k * max(th - self.cc, 0.0) + self.c * p)
        self.hora["q"] += q
        if q > 0:
            self.ultimo_riego = ts
        if theta_nueva - th > 1.5 and q == 0 and p < 0.2:
            self.hora["limpia"] = False             # subida sin explicación: no enseña nada sobre b
            self.ultimo_riego = ts                  # (y lo que viene detrás es drenaje, tampoco)

    # ------------------------------------------------------------------ escenarios
    def escenario(self, tipo="sin_riego", horas=72, litros=0.0, factor_et0=1.0):
        if self.theta is None:
            return {"sector": f"sector{self.sector}", "error": "el gemelo aún no tiene ninguna lectura"}
        f = None
        if tipo == "riego_ahora":
            litros = litros or 20.0
            if not self.sabe_regar():
                return {"ts": self.ts.strftime("%Y-%m-%d %H:%M:%S"), "sector": f"sector{self.sector}",
                        "cultivo": self.conf["cultivo"], "escenario": tipo, "litros": litros,
                        "humedad_ahora": round(self.theta, 1), "limitacion": "no_conoce_el_riego",
                        "resumen": (f"{self.conf['cultivo']} ({self.sector}): no lo sé. El riego registrado no explica "
                                    f"la humedad de este sector (a ≈ 0 al calibrar), así que el gemelo no sabe cuánto "
                                    f"subiría con {litros:g} L. Sí puedo simular el secado sin riego.")}
            f = self.f_fao                          # el término del riego solo está en el balance FAO-56
        elif tipo == "ola_calor":
            factor_et0 = factor_et0 if factor_et0 != 1.0 else 1.3
        tray = self.mirar_adelante(self.theta, horas, litros_ahora=litros, factor_et0=factor_et0, f=f)
        u = self.conf["umbrales"]
        # si se riega ahora, cuenta desde después del riego (la primera hora)
        desde = 1 if litros > 0 else 0
        hasta = {}
        for k in ("inicio", "madp", "pmp"):
            h = self.horas_hasta(tray[desde:], u[k])
            hasta[k] = None if h is None else h + desde

        def txt(h):
            return "ya" if h == 0 else (f"en {h} h" if h is not None else f"no en {horas} h")
        return {
            "ts": self.ts.strftime("%Y-%m-%d %H:%M:%S"),
            "sector": f"sector{self.sector}",
            "cultivo": self.conf["cultivo"],
            "escenario": tipo,
            "modelo": "fao_rls" if f is not None else self.modelo_prevision,
            "litros": litros,
            "factor_et0": factor_et0,
            "humedad_ahora": round(self.theta, 1),
            "humedad_24h": round(tray[min(24, horas)], 1),
            "humedad_final": round(tray[-1], 1),
            "horas_hasta_umbral_riego": hasta["inicio"],
            "horas_hasta_estres": hasta["madp"],
            "horas_hasta_marchitez": hasta["pmp"],
            "trayectoria": [round(v, 1) for v in tray],
            "resumen": (f"{self.conf['cultivo']} ({self.sector}): {round(self.theta)} % ahora, "
                        f"{round(tray[min(24, horas)])} % en 24 h. Umbral de riego {txt(hasta['inicio'])}, "
                        f"estrés {txt(hasta['madp'])}, marchitez {txt(hasta['pmp'])}."),
        }
