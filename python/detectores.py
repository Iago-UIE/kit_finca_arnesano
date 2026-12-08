"""Detectores sobre el residuo del gemelo (S09-S10): cinco formas de decidir que algo no cuadra.

Residuo = humedad medida − humedad que prevé el gemelo (pp, una por lectura de 10 min).
Mismo protocolo para todos, como en el laboratorio de anomalías de la S09: la escala σ y los
umbrales salen del periodo de entrenamiento y se evalúan en datos que el modelo no ha visto.

1. Umbral + confirmación (el que corre en Node-RED): |r| > U = max(4σ, 2 pp) en 3 lecturas
   seguidas del mismo signo, sobre el residuo de 10 min. Se rearma cuando vuelve a la banda.
2. La misma regla sobre el residuo a 1 h (multiescala, S09): previsión desde la lectura de hace una
   hora sin asimilar entre medias. Un escalón (un riego que no está en el registro) dura una hora.
   Su umbral se elige en entrenamiento con un presupuesto de avisos: como mucho 1 al día por sector.
3. EWMA (Roberts, 1959): z = λ·r + (1−λ)·z₋₁ con λ = 0,2; alarma si |z| supera el percentil 99 de
   |z| en entrenamiento (protocolo común de la S09).
4. CUSUM bilateral (Page, 1954): S⁺ = max(0, S⁺ + r − k), S⁻ = max(0, S⁻ − r − k), k = 0,5σ; alarma
   si S supera el percentil 99 de S en entrenamiento; reinicia al avisar.
5. Isolation Forest (Liu, Ting y Zhou, 2008) sobre [residuo, cambio de humedad, litros, ET0], sin
   ecuación: umbral = percentil 99 de su puntuación en entrenamiento.

σ es robusta (MAD × 1,4826): los riegos no registrados del entrenamiento no la inflan.
Las lecturas marcadas como «pico» por el gemelo no cuentan, igual que en Node-RED.

Causas probables (las mismas que usa el asistente para explicar una alarma):
    riego_reciente      hubo riego registrado en la hora de la alarma o en la anterior: la sonda,
                        cerca del gotero, sube de golpe más de lo que reparte un balance calibrado por horas
    lluvia              lluvia ≥ 0,2 mm en las 3 h anteriores
    agua_sin_registrar  la humedad sube sin riego registrado ni lluvia
    secado_rapido       baja más de lo que explica la evapotranspiración: fuga, drenaje o sonda
Solo son hipótesis: el gemelo no sabe lo que pasa en la finca, sabe lo que no le cuadra.
"""
import numpy as np

CAUSAS = {
    "riego_reciente": "hubo riego registrado en la hora de la alarma o la anterior: la sonda, cerca del "
                      "gotero, sube de golpe más de lo que reparte el balance calibrado con medias horarias",
    "lluvia": "ha llovido en las 3 h anteriores",
    "agua_sin_registrar": "la humedad sube sin riego registrado ni lluvia: ¿riego manual o un pulso que no "
                          "está en el registro del actuador?",
    "secado_rapido": "baja más de lo que explica la evapotranspiración: ¿fuga, drenaje o sonda que falla?",
}


def sigma_robusta(r):
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    return float(1.4826 * np.median(np.abs(r - np.median(r)))) if len(r) else float("nan")


# ------------------------------------------------------------------------------ los detectores
def umbral_confirmacion(r, u, persistencia=3):
    """|r| > u en `persistencia` lecturas seguidas del mismo signo; se rearma al volver a la banda
    o al cambiar de signo (una subida justo después de una bajada es otro episodio).
    r puede traer None/NaN (lecturas sin residuo a 1 h todavía): cuentan como «dentro de la banda»."""
    out, racha, signo, activa = [], 0, 0, False
    for i, v in enumerate(r):
        v = 0.0 if v is None or not np.isfinite(v) else v
        sg = 1 if v > u else (-1 if v < -u else 0)
        if sg != 0 and sg == signo:
            racha += 1
        else:
            racha, signo = (1, sg) if sg != 0 else (0, 0)
            activa = False                      # vuelta a la banda o cambio de signo: episodio nuevo
        if racha >= persistencia and not activa:
            out.append((i, sg))
            activa = True
    return out


def umbral_por_presupuesto(r, dias, presupuesto_dia=1.0, persistencia=3, rejilla=None):
    """El umbral más bajo con el que la regla da como mucho `presupuesto_dia` avisos al día en el
    entrenamiento (carga de alarmas a la ISA-18.2: un aviso que salta cada hora deja de mirarse)."""
    rejilla = np.arange(2.0, 20.01, 0.5) if rejilla is None else rejilla
    for u in rejilla:
        n = len(umbral_confirmacion(r, u, persistencia))
        if n / max(dias, 1e-9) <= presupuesto_dia:
            return float(u), n
    return float(rejilla[-1]), len(umbral_confirmacion(r, rejilla[-1], persistencia))


def umbral_residuo(r_entreno, minimo=2.0):
    """Umbral del gemelo: max(4σ, 2 pp) con σ robusta del entrenamiento (el que corre en Node-RED)."""
    return max(4 * sigma_robusta(r_entreno), minimo)


def ewma_score(r, lam=0.2):
    z, out = 0.0, np.empty(len(r))
    for i, v in enumerate(np.nan_to_num(np.asarray(r, float))):
        z = lam * v + (1 - lam) * z
        out[i] = z
    return out


def cusum_score(r, k):
    """S⁺ y S⁻ sin reiniciar (para fijar el umbral con el entrenamiento)."""
    sp = sn = 0.0
    out = np.empty((len(r), 2))
    for i, v in enumerate(np.nan_to_num(np.asarray(r, float))):
        sp, sn = max(0.0, sp + v - k), max(0.0, sn - v - k)
        out[i] = sp, sn
    return out


def alarmas_por_score(score, umbral, signos):
    """Alarma cuando la puntuación supera el umbral; se rearma al volver por debajo."""
    out, activa = [], False
    for i, v in enumerate(score):
        if v > umbral and not activa:
            out.append((i, int(signos[i]) if signos[i] != 0 else 1))
            activa = True
        elif v <= umbral:
            activa = False
    return out


def cusum(r, k, h):
    """CUSUM bilateral con reinicio al avisar (Page, 1954)."""
    out, sp, sn = [], 0.0, 0.0
    for i, v in enumerate(np.nan_to_num(np.asarray(r, float))):
        sp, sn = max(0.0, sp + v - k), max(0.0, sn - v - k)
        if sp > h:
            out.append((i, 1))
            sp = 0.0
        if sn > h:
            out.append((i, -1))
            sn = 0.0
    return out


def p99(x):
    x = np.asarray(x, float)
    return float(np.percentile(x[np.isfinite(x)], 99))


def rasgos_if(res):
    """[residuo, cambio de humedad en la lectura, litros, ET0] de cada lectura."""
    m = res["medida"].to_numpy(float)
    d = np.diff(m, prepend=m[0])
    return np.column_stack([res["residuo"].to_numpy(float), d, res["litros"].to_numpy(float),
                            res["et0"].to_numpy(float)])


def isolation_forest(X_tr, X_te, residuo_te, percentil=99.0, semilla=0):
    from sklearn.ensemble import IsolationForest
    m = IsolationForest(n_estimators=200, contamination="auto", random_state=semilla).fit(X_tr)
    umbral = float(np.percentile(-m.score_samples(X_tr), percentil))
    return alarmas_por_score(-m.score_samples(X_te), umbral, np.sign(residuo_te)), umbral


# ------------------------------------------------------------------------------ eventos y evaluación

def eventos_agua(h, subida=1.5):
    """Horas en las que aparece agua que nadie ha puesto: la humedad media sube más de `subida` pp
    sin riego registrado (en esa hora ni en la anterior) ni lluvia. Es la misma regla con la que se
    apartan esas horas al calibrar (modelos.horas_limpias). Etiqueta por regla física: una hipótesis
    declarada, no la verdad de la finca."""
    th, q, p = (h[c].to_numpy(float) for c in ("theta", "litros", "lluvia"))
    d = th - np.concatenate([[np.nan], th[:-1]])
    q_ant = np.concatenate([[0.0], q[:-1]])
    p_ant = np.concatenate([[0.0], p[:-1]])
    m = (d > subida) & (q == 0) & (q_ant == 0) & (p < 0.2) & (p_ant < 0.2)
    ev = list(h.index[np.nan_to_num(m, nan=0).astype(bool)])
    # una subida de varias horas seguidas es un único evento
    out = []
    for t in ev:
        if not out or (t - out[-1]).total_seconds() > 3 * 3600:
            out.append(t)
    return out


def emparejar(alarmas, eventos, antes_h=1.0, despues_h=3.0):
    """alarmas = [(ts, signo)]. Acierto = alarma de subida entre 1 h antes y 3 h después de un evento."""
    usadas, retardos, detectados = set(), [], 0
    for e in eventos:
        cand = [(i, (t - e).total_seconds() / 3600) for i, (t, sg) in enumerate(alarmas)
                if sg > 0 and -antes_h <= (t - e).total_seconds() / 3600 <= despues_h]
        if cand:
            detectados += 1
            retardos.append(min(c[1] for c in cand))
            usadas.update(i for i, _ in cand)
    return {"eventos": len(eventos), "detectados": detectados, "alarmas": len(alarmas),
            "alarmas_con_evento": len(usadas), "alarmas_sin_evento": len(alarmas) - len(usadas),
            "retardo_mediano_min": round(float(np.median(retardos)) * 60) if retardos else None}


def causa_probable(signo, litros_h, lluvia_h):
    """Causa de una alarma con lo que hubo en las 3 horas anteriores (la última, la de la alarma)."""
    litros_h, lluvia_h = list(litros_h)[-3:], list(lluvia_h)[-3:]
    if sum(lluvia_h) >= 0.2 and signo > 0:
        return "lluvia"
    if any(v > 0 for v in litros_h[-2:]):
        return "riego_reciente"
    return "agua_sin_registrar" if signo > 0 else "secado_rapido"
