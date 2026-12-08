// Los datos que ve el visor, con la misma forma venga de la grabación o del directo:
// una posición por cada 10 minutos; por sector, h (humedad de la sonda), c (estado 0-4, solo lecturas válidas),
// l (litros), e (lo que esperaba el gemelo), r (residuo), hh (horas hasta regar; -1 = más de 72 h), p24.
import { partes } from './textos.js';

const PASO = 600000;
const CAMPOS_S = ['h', 'c', 'l', 'e', 'r', 'hh', 'p24'];
const CAMPOS_M = ['temp', 'hr', 'lluvia', 'viento', 'radiacion', 'et0'];
const aMs = ts => { const p = partes(ts); return Date.UTC(p.y, p.m - 1, p.d, p.hh, p.mm); };
const z = n => String(n).padStart(2, '0');
const deMs = ms => { const d = new Date(ms); return `${d.getUTCFullYear()}-${z(d.getUTCMonth() + 1)}-${z(d.getUTCDate())} ${z(d.getUTCHours())}:${z(d.getUTCMinutes())}:00`; };

class Datos {
    meteo(i) { const m = this.d.meteo; const o = {}; for (const k of CAMPOS_M) o[k] = m[k][i] ?? null; return o; }
    sector(s, i) { const x = this.d.sectores[s]; const o = {}; for (const k of CAMPOS_S) o[k] = x[k][i] ?? null; return o; }
    serie(s, campo) { return this.d.sectores[s][campo]; }
    kpi(s, i) {
        const L = this.d.kpi[s] || [];
        let lo = 0, hi = L.length - 1, r = null;
        while (lo <= hi) { const m = (lo + hi) >> 1; if (L[m][0] <= i) { r = L[m]; lo = m + 1; } else hi = m - 1; }
        return r;
    }
    get alertas() { return this.d.alertas; }
    // posición de la última lectura válida (con estado) en o antes de i
    ultimaValida(s, i) { const c = this.d.sectores[s].c; for (let j = i; j >= 0 && j > i - 3000; j--) if (c[j] !== null && c[j] !== undefined) return j; return null; }
}

export class Grabacion extends Datos {
    // origen: 'registro' (lo que pasó en la finca) o 'simulacion' (finca simulada con riego automático)
    constructor(d) { super(); this.d = d; this.base = aMs(d.t0); this.umbrales = d.umbrales; this.vivo = false; this.origen = d.origen === 'simulacion' ? 'simulacion' : 'registro'; }
    get n() { return this.d.n; }
    ts(i) { return deMs(this.base + i * PASO); }
}

export class EnDirecto extends Datos {
    // umbralesSim: los de la finca simulada; se usan cuando el reproductor dice por finca/origen que manda la simulación
    constructor(umbrales, umbralesSim) {
        super(); this.porOrigen = { registro: umbrales, simulacion: umbralesSim || umbrales };
        this.origen = 'registro'; this.umbrales = umbrales; this.vivo = true; this.version = 0; this.servicio = null; this.reiniciar();
    }
    ponerOrigen(o) {
        o = o === 'simulacion' ? 'simulacion' : 'registro';
        if (o === this.origen) return false;
        this.origen = o; this.umbrales = this.porOrigen[o];
        return true;
    }
    reiniciar() {
        this.tss = []; this.idx = new Map(); this.version++;
        const m = {}; for (const k of CAMPOS_M) m[k] = [];
        const s = {}; const kpi = {};
        for (let n = 1; n <= 5; n++) { s[n] = {}; for (const k of CAMPOS_S) s[n][k] = []; kpi[n] = []; }
        this.d = { meteo: m, sectores: s, kpi, alertas: [] };
    }
    get n() { return this.tss.length; }
    ts(i) { return this.tss[i]; }
    _paso(ts, crear) {
        let i = this.idx.get(ts);
        if (i !== undefined || !crear) return i;
        const ult = this.tss[this.tss.length - 1];
        if (ult && ts < ult) this.reiniciar();          // la reproducción ha vuelto a empezar
        i = this.tss.length;
        this.tss.push(ts); this.idx.set(ts, i);
        for (const k of CAMPOS_M) this.d.meteo[k].push(null);
        for (let n = 1; n <= 5; n++) for (const k of CAMPOS_S) this.d.sectores[n][k].push(null);
        return i;
    }
    // Un mensaje MQTT tal cual llega del broker. Devuelve true si cambia algo que haya que dibujar.
    mensaje(topic, texto) {
        let p;
        try { p = JSON.parse(texto); } catch { return false; }
        if (!p || typeof p !== 'object') return false;
        const t = topic.split('/');
        const num = v => (typeof v === 'number' && Number.isFinite(v)) ? v : null;
        if (topic === 'finca/meteo' && p.ts) {
            const i = this._paso(String(p.ts), true);
            for (const k of CAMPOS_M) if (k !== 'et0') this.d.meteo[k][i] = num(p[k]);
            return true;
        }
        // Cambia la finca: lo que había es de la otra y no se mezcla (el gemelo hace lo mismo: «memoria vacía»)
        if (topic === 'finca/origen') { if (!this.ponerOrigen(p.origen)) return false; this.reiniciar(); return true; }
        if (topic === 'finca/gemelo/estado') {
            this.servicio = p.en_marcha !== false && p.en_marcha !== 0;
            // el gemelo repite con qué finca trabaja: si se perdió el aviso retenido del reproductor, lo simulado sigue rotulado
            if (p.origen === 'simulacion' && this.ponerOrigen('simulacion')) this.reiniciar();
            return true;
        }
        if (t[0] !== 'finca') return false;
        if (t.length === 3 && /^sector\d$/.test(t[1]) && p.ts) {
            const n = Number(t[1].slice(6)); const i = this._paso(String(p.ts), false);
            if (i === undefined || !this.d.sectores[n]) return false;
            const S = this.d.sectores[n];
            if (t[2] === 'suelo') S.h[i] = num(p.humedad);
            else if (t[2] === 'riego') S.l[i] = num(p.litros) ?? 0;
            else if (t[2] === 'estado') S.c[i] = num(p.clase);
            else return false;
            return true;
        }
        if (t[1] === 'gemelo' && t.length === 3 && /^sector\d$/.test(t[2]) && p.ts) {
            const n = Number(t[2].slice(6)); const i = this._paso(String(p.ts), false);
            if (i === undefined || !this.d.sectores[n]) return false;
            const S = this.d.sectores[n];
            S.e[i] = num(p.fao); S.r[i] = num(p.residuo); S.p24[i] = num(p.prevision_24h);
            S.hh[i] = (p.horas_hasta_riego === null || p.horas_hasta_riego === undefined) ? -1 : num(p.horas_hasta_riego);
            if (this.d.meteo.et0[i] === null) this.d.meteo.et0[i] = num(p.et0);
            return true;
        }
        if (t[1] === 'gemelo' && t[2] === 'kpi' && p.sector && p.ts) {
            const n = Number(String(p.sector).slice(6)); const i = this._paso(String(p.ts), false);
            if (i === undefined || !this.d.kpi[n]) return false;
            const e = p.estado || {}; const cod = v => ({ ok: 0, aviso: 1 }[v] ?? 2);
            const m = String(p.habilidad_motivo || '');
            const motivo = !m ? 0 : m.startsWith('solo') ? 1 : m.includes('apenas cambia') ? 2 : m.includes('sin gemelo') ? 3 : 4;
            this.d.kpi[n].push([i, num(p.horas_estres_24h), num(p.disponibilidad_24h), num(p.habilidad_7d),
                cod(e.horas_estres_24h), cod(e.disponibilidad_24h), cod(e.habilidad_7d), num(p.edad_dato_min), p.caducado ? 1 : 0,
                motivo, num(p.rmse_gemelo_7d), num(p.rmse_persistencia_7d)]);
            return true;
        }
        if (t[1] === 'alerta' && p.tipo && p.ts) {
            let i = this._paso(String(p.ts), false);
            if (i === undefined) i = this.n - 1;
            if (i < 0) return false;
            const s = String(p.sector || 'todos');
            const fila = [i, s === 'todos' ? 0 : Number(s.slice(6)), String(p.tipo), String(p.nivel || 'info'), String(p.mensaje || '')];
            // las alertas viajan con QoS 1 («al menos una vez»): si el broker repite una, no se apunta dos veces
            const A = this.d.alertas;
            for (let k = A.length - 1; k >= 0 && k >= A.length - 30; k--) if (A[k][0] === fila[0] && A[k][1] === fila[1] && A[k][2] === fila[2]) return false;
            A.push(fila);
            return true;
        }
        return false;
    }
}
