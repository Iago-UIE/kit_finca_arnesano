// PRU-17 · Valida todas las consultas Flux de los paneles de Grafana con el analizador oficial de Flux
// (sintaxis y tipos). No hace falta InfluxDB. Uso:  cd grafana/pruebas && npm install && node validar_flux.js
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { Flux } = require('@influxdata/flux-lsp-node');

const CARPETA = path.join(__dirname, '..', 'dashboards');
// Grafana sustituye ${sector} y define el registro v antes de mandar la consulta: aquí se hace lo mismo
const V = 'v = {timeRangeStart: -1h, timeRangeStop: now(), windowPeriod: 10s}\n';
const preparar = q => {
    q = q.replace(/\$\{sector\}/g, 'sector4');
    const lineas = q.split('\n');
    const imp = lineas.filter(l => l.startsWith('import '));
    const resto = lineas.filter(l => !l.startsWith('import '));
    return (imp.length ? imp.join('\n') + '\n' : '') + V + resto.join('\n');
};

let total = 0, mal = 0;
for (const fichero of fs.readdirSync(CARPETA).filter(f => f.endsWith('.json'))) {
    const tablero = JSON.parse(fs.readFileSync(path.join(CARPETA, fichero), 'utf8'));
    for (const panel of tablero.panels || []) {
        for (const t of panel.targets || []) {
            if (!t.query) continue;
            total++;
            let ok;
            try { ok = new Flux(preparar(t.query)).is_valid(); } catch (e) { ok = false; }
            if (!ok) mal++;
            console.log(`${ok ? 'ok   ' : 'FALLA'} · ${fichero} · ${panel.title || '(sin título)'} [${t.refId}]`);
        }
    }
}
console.log(`PRU-17: ${total - mal} de ${total} consultas válidas`);
process.exit(mal ? 1 : 0);
