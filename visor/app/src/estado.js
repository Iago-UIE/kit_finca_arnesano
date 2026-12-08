// Lo que se ve en un instante, sacado de los datos: aviso activo, sonda caída, sin datos, red caída,
// subida sin riego apuntado y edad del último dato válido. Sirve igual para la grabación y para el directo.
import { partes } from './textos.js';

export const PRIORIDAD = { alarma: 3, aviso: 2, decision: 1, info: 0 };
const VIDA_AVISO = 6;     // un aviso sigue encendido durante 1 h (6 pasos de 10 min)
const SIN_DATOS = 13;     // 130 min sin humedad válida: lo mismo que mira el vigilante de Node-RED
export const EDAD_MAX = 30; // minutos: a partir de aquí el dato está caducado (edad_max_min del kit)

export function indexarAlertas(D) {
    const A = D.alertas;
    if (D._ia && D._ia.n === A.length && D._ia.v === D.version) return D._ia;
    const por = { 0: [], 1: [], 2: [], 3: [], 4: [], 5: [] };
    for (const a of A) if (por[a[1]]) por[a[1]].push(a);
    for (const k in por) por[k].sort((x, y) => x[0] - y[0]);
    D._ia = { n: A.length, v: D.version, por };
    return D._ia;
}

// posición en la lista ordenada del último elemento con índice <= i
export function hasta(L, i) {
    let lo = 0, hi = L.length - 1, r = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (L[m][0] <= i) { r = m; lo = m + 1; } else hi = m - 1; }
    return r;
}

// La humedad sube 6 puntos o más en 10 min sin riego apuntado ni lluvia en la última hora
export function salto(D, n, j) {
    if (j < 1) return false;
    const h = D.serie(n, 'h'), c = D.serie(n, 'c'), l = D.serie(n, 'l'), ll = D.d.meteo.lluvia;
    if (h[j] == null || h[j - 1] == null || c[j] == null || c[j - 1] == null) return false;
    if (h[j] - h[j - 1] < 6) return false;
    for (let k = Math.max(0, j - 6); k <= j; k++) if ((l[k] || 0) > 0 || (ll[k] || 0) > 0) return false;
    return true;
}

function sinLectura(D, i) {
    if (i < 0) return 0;
    let k = 0;
    for (let n = 1; n <= 5; n++) if (D.serie(n, 'h')[i] == null) k++;
    return k;
}

export function vista(D, i) {
    const ts = D.ts(i), p = partes(ts);
    const IA = indexarAlertas(D);
    const sectores = {};
    for (let n = 1; n <= 5; n++) {
        const e = D.sector(n, i);
        const L = IA.por[n], k = hasta(L, i);
        let sonda = null;
        for (let j = k; j >= 0; j--) {
            const t = L[j][2];
            if (t === 'sonda_caida' || t === 'sonda_congelada') { sonda = t; break; }
            if (t === 'sonda_recuperada') break;
        }
        e.sondaCaida = sonda !== null;                    // la sonda falla: caída (marca 0 %) o congelada (repite un valor)
        e.sondaCongelada = sonda === 'sonda_congelada';
        const uv = D.ultimaValida(n, i);
        e.ultima = uv;
        e.edad = uv === null ? null : (i - uv) * 10;
        e.hv = uv === null ? null : D.serie(n, 'h')[uv];
        e.cv = uv === null ? null : D.serie(n, 'c')[uv];
        e.sinDatos = !sonda && (uv === null ? i >= SIN_DATOS : i - uv >= SIN_DATOS);
        e.descartada = e.h !== null && e.c === null;
        let mejor = null;
        for (let j = k; j >= 0 && L[j][0] > i - VIDA_AVISO; j--) {
            const a = L[j];
            if (a[3] === 'info') continue;
            if (!mejor || PRIORIDAD[a[3]] > PRIORIDAD[mejor[3]]) mejor = a;
        }
        e.alerta = mejor ? { i: mejor[0], tipo: mejor[2], nivel: mejor[3], mensaje: mejor[4] } : null;
        e.pulso = false;
        for (let j = i; j > i - 3 && j > 0; j--) if (salto(D, n, j)) { e.pulso = true; break; }
        sectores[n] = e;
    }
    // red caída: tres o más sectores sin lectura durante dos pasos seguidos (una fila suelta no cuenta)
    const redCaida = sinLectura(D, i) >= 3 && sinLectura(D, i - 1) >= 3;
    const todos = IA.por[0], kt = hasta(todos, i);
    let avisoGeneral = null;
    for (let j = kt; j >= 0 && todos[j][0] > i - VIDA_AVISO; j--) if (todos[j][3] !== 'info') { avisoGeneral = todos[j]; break; }
    return { i, ts, hh: p.hh, mm: p.mm, meteo: D.meteo(i), sectores, redCaida, avisoGeneral };
}
