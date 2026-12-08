"""Modelos matemáticos de la humedad del suelo para el gemelo digital.

Los tres comparten la misma idea: la humedad θ (escala 0-100 de la sonda) cambia por
    + el riego (litros q),
    - la evapotranspiración, que depende de la demanda atmosférica ET0 y del agua que queda,
    - el drenaje cuando el suelo pasa de capacidad de campo,
    + la lluvia P.

1. Balance hídrico FAO-56 (caja blanca): la ecuación la escribimos nosotros y los datos solo
   ajustan sus parámetros.
       dθ/dt = a·q·(1 - θ/100) - b·ET0·max(θ - θr, 0) - k·max(θ - CC, 0) + c·P
2. SINDy (caja gris, Brunton et al. 2016): los datos eligen qué términos de una biblioteca
   de candidatos forman la ecuación, con regresión dispersa (PySINDy, STLSQ) y el número de
   términos decidido por AICc.
3. PINN (Raissi et al. 2019): una red neuronal θ(t) que tiene que pasar por las medidas y,
   a la vez, cumplir en todo el intervalo la ecuación de secado que ha descubierto SINDy.
   Sus coeficientes se aprenden con la red (problema inverso) y la red rellena los huecos.

Todas las tasas van en puntos de humedad por hora (pp/h); ET0 en mm/h, q en L/h, P en mm/h.
"""
import numpy as np

# ---------------------------------------------------------------------------- utilidades

def horas_limpias(s, subida=1.5):
    """True en las horas sin una subida que no explica ni el riego registrado ni la lluvia.

    Esas subidas (riegos que el registro del actuador no recoge) no pueden ajustarse con un
    modelo que solo conoce el riego registrado: se apartan y se cuentan.
    """
    th, q, p = s["theta"].values, s["litros"].values, s["lluvia"].values
    d = np.diff(th, prepend=th[0])
    q_ant = np.concatenate([[0], q[:-1]])
    p_ant = np.concatenate([[0], p[:-1]])
    return ~((d > subida) & (q == 0) & (q_ant == 0) & (p < 0.2) & (p_ant < 0.2))


def ventanas(tramos, horas=24, paso=6, solo_limpias=True):
    """Ventanas de `horas` sobre tramos continuos (para calibrar y evaluar)."""
    for s in tramos:
        ok = horas_limpias(s) if solo_limpias else np.ones(len(s), bool)
        for i in range(0, len(s) - horas, paso):
            if ok[i + 1:i + horas + 1].all():
                yield s.iloc[i:i + horas + 1]


def simular(f, theta0, et0, litros, lluvia, dt=1.0):
    """Integra dθ/dt = f(θ, ET0, q, P) con Euler, entradas constantes en cada paso."""
    th = np.empty(len(et0) + 1)
    th[0] = theta0
    for i, (e, q, p) in enumerate(zip(et0, litros, lluvia)):
        th[i + 1] = min(max(th[i] + dt * f(th[i], e, q, p), 0.0), 100.0)
    return th


def simular_ventana(f, w):
    return simular(f, w["theta"].values[0], w["et0"].values[:-1], w["litros"].values[:-1], w["lluvia"].values[:-1])


def error_prevision(f, tramos, horas, paso=6):
    """Errores de prever `horas` hacia delante desde cada punto (entradas observadas)."""
    em, ep = [], []
    for w in ventanas(tramos, horas, paso, solo_limpias=False):
        sim = simular_ventana(f, w)
        real = w["theta"].values
        em.append(sim[-1] - real[-1])
        ep.append(real[0] - real[-1])          # persistencia: «mañana igual que ahora»
    return np.array(em), np.array(ep)


def rmse(e):
    return float(np.sqrt(np.mean(np.square(e)))) if len(e) else float("nan")


# ---------------------------------------------------------------------------- 1. balance FAO-56

class BalanceFAO:
    """dθ/dt = a·q·(1 - θ/100) - b·ET0·max(θ - θr, 0) - k·max(θ - CC, 0) + c·P"""

    NOMBRES = ("a", "b", "theta_r", "k", "c")

    def __init__(self, cc, a=0.0, b=0.0, theta_r=0.0, k=0.0, c=0.0):
        self.cc = float(cc)
        self.a, self.b, self.theta_r, self.k, self.c = a, b, theta_r, k, c

    def f(self, th, e, q, p):
        return (self.a * q * (1 - th / 100) - self.b * e * max(th - self.theta_r, 0.0)
                - self.k * max(th - self.cc, 0.0) + self.c * p)

    def parametros(self):
        return {n: float(getattr(self, n)) for n in self.NOMBRES} | {"cc": self.cc}

    def ajustar(self, tramos, horas=24, theta_r=0.0):
        """Calibra a, b, k y c por error de simulación a `horas` (no por error de un paso).

        θr se fija (0 por defecto: la evapotranspiración es proporcional a la humedad, la
        forma que también encuentra SINDy en el secado del arándano). Con θr libre el ajuste
        se inventa un «suelo» de humedad que no existe fuera del periodo de entrenamiento.
        """
        from scipy.optimize import least_squares
        W = list(ventanas(tramos, horas))
        if not W:
            raise ValueError("no hay ventanas limpias para calibrar")
        hay_riego = any(w["litros"].sum() > 0 for w in W)
        hay_lluvia = any(w["lluvia"].sum() > 0.5 for w in W)
        self.theta_r = float(theta_r)

        def residuos(p):
            m = BalanceFAO(self.cc, p[0], p[1], self.theta_r, p[2], p[3])
            return np.concatenate([simular_ventana(m.f, w)[1:] - w["theta"].values[1:] for w in W])

        sup = [5.0 if hay_riego else 1e-9, 1.0, 5.0, 20.0 if hay_lluvia else 1e-9]
        r = least_squares(residuos, np.minimum([0.3, 0.005, 0.05, 0.1], np.array(sup) * 0.999),
                          bounds=([0] * 4, sup))
        self.a, self.b, self.k, self.c = (float(v) for v in r.x)
        self.n_ventanas = len(W)
        return self


# ---------------------------------------------------------------------------- 2. SINDy

TERMINOS = {                          # biblioteca de candidatos (θ en escala 0-1)
    "θ": lambda x, e, q, p: x,                  # drenaje / pérdidas que no dependen del tiempo
    "θ·ET0": lambda x, e, q, p: x * e,          # evapotranspiración con estrés lineal (FAO-56)
    "θ²·ET0": lambda x, e, q, p: x * x * e,     # evapotranspiración con estrés no lineal
    "q": lambda x, e, q, p: q,                  # riego
    "θ·q": lambda x, e, q, p: x * q,            # el riego moja menos un suelo ya húmedo
    "P": lambda x, e, q, p: p,                  # lluvia
}
# Sin término constante ni ET0 suelta: sin agua no puede haber evapotranspiración y la humedad
# no puede subir ni bajar «porque sí». Es la parte «informada por la física» de la biblioteca.


class SINDySuelo:
    """SINDy (PySINDy, STLSQ) con una biblioteca de términos con sentido físico.

    1. Derivada: cambio horario de la humedad suavizada (media móvil de 3 h), solo en horas limpias.
    2. Regresión dispersa STLSQ con columnas normalizadas. Sobrevive un término si su coeficiente
       normalizado supera τ·‖dθ/dt‖, es decir, si explica una parte apreciable del cambio.
    3. Comprobación física: la evapotranspiración nunca puede mojar el suelo, el riego nunca lo
       puede secar, la lluvia suma y el drenaje resta. Si la ecuación lo incumple en algún punto
       de 0-100 %, se quita el término culpable y se vuelve a ajustar.
    """

    def __init__(self, coef=None, tau=0.2):
        self.coef = dict(coef or {})
        self.tau = tau

    @staticmethod
    def _nombres(tramos):
        litros = sum(float(s["litros"].sum()) for s in tramos)
        lluvia = sum(float(s["lluvia"].sum()) for s in tramos)
        return [n for n in TERMINOS
                if not ((n in ("q", "θ·q") and litros == 0) or (n == "P" and lluvia < 0.5))]

    @staticmethod
    def _sistema(tramos, nombres):
        A, y = [], []
        for s in tramos:
            ok = horas_limpias(s)[1:]
            suave = s["theta"].rolling(3, center=True, min_periods=1).mean().values
            x = s["theta"].values / 100.0
            e, q, p = (s[c].values for c in ("et0", "litros", "lluvia"))
            F = np.column_stack([TERMINOS[n](x[:-1], e[:-1], q[:-1], p[:-1]) for n in nombres])
            A.append(F[ok])
            y.append(np.diff(suave)[ok])                       # pp/h
        return np.vstack(A), np.concatenate(y)

    @staticmethod
    def _incumple(coef):
        """Términos que hacen la ecuación físicamente imposible en algún θ de 0 a 1."""
        x = np.linspace(0.01, 1, 100)
        mal = []
        et = coef.get("θ·ET0", 0) * x + coef.get("θ²·ET0", 0) * x * x
        if (et > 1e-9).any():                                  # la ET mojaría el suelo
            mal += [n for n in ("θ·ET0", "θ²·ET0") if coef.get(n, 0) > 0]
        rg = coef.get("q", 0) + coef.get("θ·q", 0) * x
        if (rg < -1e-9).any():                                 # el riego secaría el suelo
            mal += [n for n in ("q", "θ·q") if coef.get(n, 0) < 0]
        if coef.get("θ", 0) > 0:
            mal.append("θ")
        if coef.get("P", 0) < 0:
            mal.append("P")
        return mal

    def ajustar(self, tramos):
        import pysindy as ps
        nombres = self._nombres(tramos)
        A, y = self._sistema(tramos, nombres)
        activos = list(nombres)
        while activos:
            cols = [nombres.index(n) for n in activos]
            opt = ps.STLSQ(threshold=self.tau * float(np.linalg.norm(y)), alpha=1e-4,
                           normalize_columns=True, max_iter=50)
            c = opt.fit(A[:, cols], y.reshape(-1, 1)).coef_[0]
            coef = {n: float(v) for n, v in zip(activos, c) if v != 0}
            mal = self._incumple(coef)
            if not mal:
                break
            activos = [n for n in activos if n not in mal]
        else:
            coef = {}
        self.coef = coef
        self.descartados = [n for n in nombres if n not in activos]
        self.n_horas = len(y)
        return self

    def f(self, th, e, q, p):
        x = np.float64(th / 100.0)
        return float(sum(c * TERMINOS[n](x, e, q, p) for n, c in self.coef.items()))

    def ecuacion(self):
        if not self.coef:
            return "dθ/dt = 0"
        partes = [f"{c:+.4g}·{n}" for n, c in self.coef.items()]
        return ("dθ/dt = " + " ".join(partes)).replace("= +", "= ")


# ---------------------------------------------------------------------------- recalibración en línea

class RLSb:
    """Mínimos cuadrados recursivos para el coeficiente b de la evapotranspiración.

    El gemelo no se queda con el b de la calibración: lo va corrigiendo con cada hora limpia,
    así se adapta si cambia el cultivo, la temporada o la sonda (olvido λ). Tres protecciones
    para que no aprenda lo que no es:
      - solo aprende en horas con demanda de agua (|φ| ≥ 1) y lejos de un riego (lo decide quien llama);
      - descarta la hora si el error es enorme (> 1 pp): eso no es evapotranspiración, es otra cosa
        (drenaje tras un riego, un riego que no está en el registro, una sonda que falla);
      - b se mueve como mucho entre la mitad y el doble del valor calibrado.
    """

    def __init__(self, b, lam=0.98, p0=1e-4, max_innov=1.0):
        self.b0 = float(b)
        self.b, self.lam, self.P, self.max_innov = float(b), float(lam), float(p0), float(max_innov)
        self.p0 = float(p0)

    def reiniciar(self):
        self.b, self.P = self.b0, self.p0

    def actualizar(self, phi, y):
        if abs(phi) < 1.0 or abs(y - phi * self.b) > self.max_innov:
            return self.b
        k = self.P * phi / (self.lam + phi * phi * self.P)
        b = self.b + k * (y - phi * self.b)
        self.b = min(max(b, 0.5 * self.b0), 2.0 * self.b0)
        self.P = (self.P - k * phi * self.P) / self.lam
        return self.b


# ---------------------------------------------------------------------------- 3. PINN

def entrenar_pinn(t_obs, th_obs, t_col, et0_col, iteraciones=3000, semilla=0,
                  lambda_fis=0.1, verbose=False):
    """PINN del secado con la física que descubre SINDy: dθ/dt = -(c1·x + c2·x²)·ET0, x = θ/100.

    La red θ_NN(t) tiene que pasar por las medidas (pérdida de datos) y cumplir la ecuación en
    todos los puntos de colocación, también donde no hay datos (pérdida física). c1 y c2 se
    aprenden a la vez que la red: es un problema inverso.

    t_obs, th_obs: horas y humedad medidas (con huecos).
    t_col, et0_col: puntos de colocación (cada 10 min) y ET0 en cada uno.
    lambda_fis: peso de la física frente a los datos (con 1 la red se pega demasiado a una
    ecuación que no es perfecta; con 0 es una red cualquiera que no sabe qué hacer en los huecos).
    Devuelve (función θ(t), parámetros identificados, historial de pérdidas).
    """
    import torch
    torch.manual_seed(semilla)
    np.random.seed(semilla)
    T = float(max(t_col.max(), t_obs.max()))

    class Red(torch.nn.Module):
        def __init__(self, n_frec=24, ancho=64):
            super().__init__()
            # rasgos de Fourier: el secado va a escalones diarios (la ET0 solo actúa de día)
            self.register_buffer("w", torch.arange(1, n_frec + 1, dtype=torch.float32) * np.pi)
            self.mlp = torch.nn.Sequential(
                torch.nn.Linear(2 * n_frec + 1, ancho), torch.nn.Tanh(),
                torch.nn.Linear(ancho, ancho), torch.nn.Tanh(),
                torch.nn.Linear(ancho, ancho), torch.nn.Tanh(),
                torch.nn.Linear(ancho, 1))

        def forward(self, t):
            z = t / T
            rasgos = torch.cat([z, torch.sin(z * self.w), torch.cos(z * self.w)], dim=1)
            return self.mlp(rasgos)

    red = Red()
    inv = float(np.log(np.expm1(2.0)))                  # softplus⁻¹(2): arranque neutro, c1 = c2 = 2
    p1 = torch.nn.Parameter(torch.tensor(inv))
    p2 = torch.nn.Parameter(torch.tensor(inv))
    opt = torch.optim.Adam(list(red.parameters()) + [p1, p2], lr=2e-3)
    sched = torch.optim.lr_scheduler.StepLR(opt, step_size=max(iteraciones // 3, 1), gamma=0.3)

    to = torch.tensor(t_obs, dtype=torch.float32).reshape(-1, 1)
    yo = torch.tensor(th_obs / 100.0, dtype=torch.float32).reshape(-1, 1)
    tc = torch.tensor(t_col, dtype=torch.float32).reshape(-1, 1).requires_grad_(True)
    ec = torch.tensor(et0_col, dtype=torch.float32).reshape(-1, 1)
    sp = torch.nn.functional.softplus
    hist = []
    for it in range(iteraciones):
        opt.zero_grad()
        loss_dat = torch.mean((100 * (red(to) - yo)) ** 2)                    # pp²
        x = red(tc)
        dx = torch.autograd.grad(x, tc, torch.ones_like(x), create_graph=True)[0]
        c1, c2 = sp(p1), sp(p2)
        xp = torch.clamp(x, min=0.0)
        resid = 100 * dx + (c1 * xp + c2 * xp * xp) * ec                     # pp/h
        loss_fis = torch.mean(resid ** 2)
        loss = loss_dat + lambda_fis * loss_fis          # pp² + λ·(pp/h)²
        loss.backward()
        opt.step()
        sched.step()
        if it % 200 == 0 or it == iteraciones - 1:
            hist.append((it, float(loss_dat), float(loss_fis)))
            if verbose:
                print(it, hist[-1], float(c1), float(c2))

    def theta(t):
        with torch.no_grad():
            return red(torch.tensor(np.asarray(t, dtype=np.float32).reshape(-1, 1))).numpy().ravel() * 100

    params = {"θ·ET0": -float(sp(p1)), "θ²·ET0": -float(sp(p2))}
    return theta, params, hist
