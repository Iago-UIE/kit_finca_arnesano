#!/usr/bin/env node
// Graba la demo para el visor sin Docker ni broker, con el MISMO código que corre en el kit:
//   · las funciones del flujo de Node-RED (se leen de node-red/flujo_finca_arnesano.json y se ejecutan tal cual):
//     reproductor, validación, estado agronómico, riego, reglas de alerta, vigilante y alarma de residuo;
//   · el Núcleo del servicio del gemelo (Python), a través de puente_gemelo.py.
// Cada mensaje que se publicaría por MQTT se guarda como una línea [topic, payload].
// Uso: node grabar.js [desde] [hasta] [salida.jsonl]      (por defecto, la demo de agosto: el registro real)
//      node grabar.js --simulacion [salida.jsonl]         la finca simulada con riego automático: lo mismo que hace el
//                                                         botón «▶ Demo: riego automático (simulación)» del flujo
'use strict';
const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { spawn } = require('child_process');

const KIT = process.env.KIT_FINCA || path.resolve(__dirname, '..', '..');
const flujo = JSON.parse(fs.readFileSync(path.join(KIT, 'node-red', 'flujo_finca_arnesano.json'), 'utf8'));
const SIMULACION = process.argv[2] === '--simulacion';
// Lo que manda el botón del flujo: la simulación se graba con la misma configuración que se reproduce en vivo
const BOTON = SIMULACION ? JSON.parse(flujo.find(n => n.id === 'injectSim').payload)
                         : { desde: process.argv[2] || '2025-07-25 00:00:00', hasta: process.argv[3] || '2025-09-01 00:00:00' };
const DESDE = BOTON.desde, HASTA = BOTON.hasta;
const CSV = path.join(KIT, 'datos', SIMULACION ? 'finca_simulada_riego_auto.csv' : 'finca_arnesano_10min.csv');
const SALIDA = (SIMULACION ? process.argv[3] : process.argv[4]) || path.join(__dirname, SIMULACION ? 'grabacion_simulada.jsonl' : 'grabacion.jsonl');

// ---------------------------------------------------------------- un Node-RED mínimo
const G = new Map();
const global = { get: k => G.get(k), set: (k, v) => G.set(k, v) };

function nodo(nombre) {
    const n = flujo.find(x => x.type === 'function' && x.name === nombre);
    if (!n) throw new Error(`No encuentro la función «${nombre}» en el flujo`);
    const ctx = new Map();
    const context = { get: k => ctx.get(k), set: (k, v) => ctx.set(k, v) };
    const node = { status() {}, log() {}, warn: m => console.warn(`[${nombre}]`, m), error: m => console.error(`[${nombre}]`, m) };
    if (n.initialize) new Function('node', 'context', 'flow', 'global', 'env', n.initialize)(node, context, {}, global, {});
    const f = new Function('msg', 'node', 'context', 'flow', 'global', 'env', n.func);
    // Devuelve, por cada salida del nodo, la lista de mensajes que sale por ella
    return msg => {
        const r = f(msg, node, context, {}, global, {});
        const salidas = (r === null || r === undefined) ? [] : (Array.isArray(r) ? r : [r]);
        return salidas.map(s => (s === null || s === undefined) ? [] : (Array.isArray(s) ? s.filter(Boolean) : [s]));
    };
}
const salida = (r, i) => r[i] || [];

const configurar = nodo('Configurar reproducción');
const publicar = nodo('Publicar como sensores');
const validar = nodo('Validar sonda');
const estado = nodo('Estado agronómico');
const registrarRiego = nodo('Registrar riego');
const registrarMeteo = nodo('Registrar meteo');
const reglas = nodo('Reglas de alerta');
const vigilante = nodo('Vigilante de sondas');
const residuo = nodo('Alarma de residuo');
// Como al pulsar ▶: la reproducción marca sus filas (msg.reproduccion) y «Publicar como sensores» solo saca las suyas
const REPRODUCCION = salida(configurar({ payload: { ...BOTON, desde: DESDE, hasta: HASTA, ms_por_fila: 200, hora_original: false } }), 0)[0].reproduccion;

// Lo que hace Node-RED con un mensaje que le llega por MQTT; devuelve lo que publica [topic, payload]
function nodeRed(topic, payload) {
    const m = { topic, payload: JSON.parse(JSON.stringify(payload)) };
    const p = topic.split('/');
    const out = [];
    if (p.length === 3 && p[2] === 'suelo') {
        for (const v of salida(validar(m), 0)) {
            const r = estado(v);
            for (const e of salida(r, 1)) out.push([e.topic, e.payload]);
            for (const h of salida(r, 2)) for (const a of salida(reglas(h), 0)) out.push([a.topic, a.payload]);
        }
    } else if (p.length === 3 && p[2] === 'riego') {
        registrarRiego(m);
    } else if (topic === 'finca/meteo') {
        for (const l of salida(registrarMeteo(m), 1)) for (const a of salida(vigilante(l), 0)) out.push([a.topic, a.payload]);
    } else if (p.length === 3 && p[1] === 'gemelo') {                 // finca/gemelo/+
        for (const a of salida(residuo(m), 0)) out.push([a.topic, a.payload]);
    }
    return out;
}

// ---------------------------------------------------------------- el servicio del gemelo (Python)
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const py = spawn(PY, [path.join(__dirname, 'puente_gemelo.py')],
                 { env: { ...process.env, KIT_FINCA: KIT, PYTHONIOENCODING: 'utf-8', ...(SIMULACION ? { GEMELO_ORIGEN: 'simulacion' } : {}) },
                   stdio: ['pipe', 'pipe', 'inherit'] });
const esperas = [];
readline.createInterface({ input: py.stdout }).on('line', l => esperas.shift()(JSON.parse(l)));
const gemelo = lote => new Promise(ok => { esperas.push(ok); py.stdin.write(JSON.stringify(lote) + '\n'); });

// ---------------------------------------------------------------- el CSV, como lo lee el nodo csv
function filas() {
    const lineas = fs.readFileSync(CSV, 'utf8').split(/\r?\n/).filter(Boolean);
    const cab = lineas[0].split(',');
    const res = [];
    for (const l of lineas.slice(1)) {
        const v = l.split(',');
        if (v[0] < DESDE || v[0] >= HASTA) continue;
        const fila = {};
        cab.forEach((c, i) => {
            if (v[i] === undefined || v[i] === '') return;              // el nodo csv no incluye los vacíos
            fila[c] = c === 'ts' ? v[i] : Number(v[i]);
        });
        res.push(fila);
    }
    return res;
}

(async () => {
    const t0 = Date.now();
    const out = fs.createWriteStream(SALIDA);
    const cuenta = {};
    const grabar = (t, p) => {
        out.write(JSON.stringify([t, p]) + '\n');
        const clave = t.startsWith('finca/alerta/') ? 'alerta:' + t.split('/')[2] : t.replace(/sector\d/, 'sectorN');
        cuenta[clave] = (cuenta[clave] || 0) + 1;
    };
    let pendientes = [];                    // alertas del gemelo que el servicio recibirá con la fila siguiente
    const lista = filas();
    for (const fila of lista) {
        const lote = pendientes;
        pendientes = [];
        for (const m of salida(publicar({ payload: fila, reproduccion: REPRODUCCION }), 0)) {
            grabar(m.topic, m.payload);
            lote.push([m.topic, m.payload]);
            for (const [t, p] of nodeRed(m.topic, m.payload)) {
                grabar(t, p);
                if (t.startsWith('finca/alerta/')) lote.push([t, p]);
            }
        }
        for (const [t, p] of await gemelo(lote)) {
            grabar(t, p);
            for (const [t2, p2] of nodeRed(t, p)) { grabar(t2, p2); pendientes.push([t2, p2]); }
        }
    }
    py.stdin.end();
    out.end();
    console.log(`${SIMULACION ? 'SIMULACIÓN · ' : ''}${lista.length} filas (${DESDE} → ${HASTA}) en ${((Date.now() - t0) / 1000).toFixed(1)} s → ${SALIDA}`);
    for (const k of Object.keys(cuenta).sort()) console.log(`  ${k}: ${cuenta[k]}`);
})();
