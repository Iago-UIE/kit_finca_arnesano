#!/usr/bin/env node
// Huella de un flujo de Node-RED: la misma si el contenido es el mismo, aunque cambien el orden de los nodos,
// el orden de las propiedades o el sangrado del fichero. La usa arrancar.sh para saber si el flujo que hay en el
// volumen es un flujo anterior del kit SIN TOCAR (y entonces lo actualiza) o uno que alguien ha cambiado (no lo toca).
//   node huella_flujo.js flows.json                      → imprime la huella
//   node huella_flujo.js flows.json anteriores.json      → sale con 0 si la huella está en la lista (imprime la versión)
'use strict';
const fs = require('fs');
const crypto = require('crypto');

function ordenado(v) {
    if (Array.isArray(v)) return v.map(ordenado);
    if (v && typeof v === 'object') return Object.fromEntries(Object.keys(v).sort().map(k => [k, ordenado(v[k])]));
    return v;
}

function huella(ruta) {
    const f = JSON.parse(fs.readFileSync(ruta, 'utf8'));
    const nodos = Array.isArray(f) ? f : (f && Array.isArray(f.flows) ? f.flows : null);
    if (!nodos) throw new Error('no es un flujo de Node-RED');
    const canon = nodos.map(ordenado).sort((a, b) => String(a.id).localeCompare(String(b.id)));
    return crypto.createHash('sha256').update(JSON.stringify(canon)).digest('hex');
}

if (require.main === module) {
    let h;
    try { h = huella(process.argv[2]); } catch (e) { process.exit(2); }
    if (!process.argv[3]) { console.log(h); process.exit(0); }
    let lista = [];
    try { lista = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')); } catch (e) { process.exit(2); }
    const cual = lista.find(x => x.sha256 === h);
    if (cual) { console.log(cual.version); process.exit(0); }
    process.exit(1);
}
module.exports = { huella };
