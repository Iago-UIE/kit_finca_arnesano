// Ejecuta las funciones del flujo de Node-RED fuera de Node-RED, con el mismo código que se despliega.
// Lo usan las pruebas (node --test pruebas/): así se prueba la lógica real del flujo, no una copia.
'use strict';
const fs = require('node:fs');
const path = require('node:path');

const FLUJO = path.join(__dirname, '..', 'node-red', 'flujo_finca_arnesano.json');

function contexto() {
    const m = new Map();
    return { get: k => m.get(k), set: (k, v) => { m.set(k, v); }, keys: () => [...m.keys()] };
}

/** Carga el flujo y devuelve un objeto con las funciones listas para llamar por su nombre. */
function cargar() {
    const nodos = JSON.parse(fs.readFileSync(FLUJO, 'utf8'));
    const global = contexto(), flow = contexto();
    const funciones = {};
    for (const n of nodos.filter(x => x.type === 'function')) {
        const ctx = contexto();
        const nodo = { id: n.id, name: n.name, status() {}, warn() {}, error(e) { throw (e instanceof Error ? e : new Error(String(e))); }, log() {}, send() {} };
        const env = { get: () => undefined };
        if (n.initialize) new Function('node', 'context', 'flow', 'global', 'env', n.initialize)(nodo, ctx, flow, global, env);
        const cuerpo = new Function('msg', 'node', 'context', 'flow', 'global', 'env', n.func);
        funciones[n.name] = msg => cuerpo(JSON.parse(JSON.stringify(msg)), nodo, ctx, flow, global, env);
        funciones[n.name].contexto = ctx;
    }
    return { funciones, global, flow, nodos };
}

/** Normaliza la salida de una función de Node-RED a una lista de listas de mensajes (una por salida). */
function salidas(r) {
    if (r === null || r === undefined) return [];
    if (!Array.isArray(r)) return [[r]];
    return r.map(s => (s === null || s === undefined) ? [] : (Array.isArray(s) ? s : [s]));
}

module.exports = { cargar, salidas, FLUJO };
