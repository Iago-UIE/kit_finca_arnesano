// PRU-21 · Exporta la maqueta 3D a glTF 2.0 (.glb) y la valida con el validador de Khronos.
// Abre visor/gemelo_3d.html en un Chromium sin pantalla, pide la exportación (la misma del botón «Exportar glTF»),
// guarda visor/maqueta/finca_arnesano.glb y comprueba: fichero válido, jerarquía finca → sector → equipo,
// identificador de cada sonda y válvula como nombre de nodo y tags MQTT en «extras».
// Uso:  cd visor/pruebas && npm install && npx playwright install chromium && node exportar_maqueta.js
//       node exportar_maqueta.js --solo-validar     (no exporta: valida el .glb que ya hay)
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const validador = require('gltf-validator');

const GLB = path.join(__dirname, '..', 'maqueta', 'finca_arnesano.glb');
const VISOR = 'file://' + path.join(__dirname, '..', 'gemelo_3d.html');
let fallos = 0;
const comprobar = (cond, texto) => { console.log(`${cond ? 'ok   ' : 'FALLA'} · ${texto}`); if (!cond) fallos++; };

async function exportar() {
    const { chromium } = require('playwright');
    const nav = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined,
        args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    const pag = await nav.newPage({ viewport: { width: 1280, height: 800 } });
    await pag.goto(VISOR);
    await pag.waitForFunction(() => window.__visor && document.querySelector('.etq'), null, { timeout: 30000 });
    await pag.waitForTimeout(1500);                       // que los colores lleguen al estado del instante inicial
    const b64 = await pag.evaluate(() => window.__visor.exportarGLTF());
    const visible = await pag.evaluate(() => !document.querySelector('.exportar').hidden);
    await nav.close();
    fs.mkdirSync(path.dirname(GLB), { recursive: true });
    fs.writeFileSync(GLB, Buffer.from(b64, 'base64'));
    comprobar(visible, 'el botón «Exportar glTF» está a la vista al abrir el fichero del kit');
}

function leerJSON(buf) {                                  // trozo JSON de un .glb (cabecera de 12 bytes + trozos)
    const largo = buf.readUInt32LE(12);
    return JSON.parse(buf.subarray(20, 20 + largo).toString('utf8'));
}

(async () => {
    if (!process.argv.includes('--solo-validar')) await exportar();
    const buf = fs.readFileSync(GLB);
    const informe = await validador.validateBytes(new Uint8Array(buf), { maxIssues: 0 });
    const I = informe.issues, inf = informe.info;
    console.log(`${path.basename(GLB)} · ${(buf.length / 1024).toFixed(0)} kB · glTF ${inf.version} · escrito por ${inf.generator}`);
    console.log(`  errores: ${I.numErrors} · avisos: ${I.numWarnings} · notas: ${I.numInfos} · pistas: ${I.numHints}`);
    console.log(`  mallas dibujadas: ${inf.drawCallCount} · materiales: ${inf.materialCount} · triángulos: ${inf.totalTriangleCount} · vértices: ${inf.totalVertexCount}`);
    console.log(`  extensiones que exige: ${(inf.extensionsRequired || []).join(', ') || 'ninguna'} · extensiones que usa: ${(inf.extensionsUsed || []).join(', ') || 'ninguna'}`);
    comprobar(I.numErrors === 0, 'glTF 2.0 válido: 0 errores');
    comprobar(I.numWarnings === 0, '0 avisos');
    comprobar(!(inf.extensionsRequired || []).length, 'no exige extensiones: se abre en cualquier programa');

    const g = leerJSON(buf), N = g.nodes;
    const por = nombre => N.find(n => n.name === nombre);
    const hijos = n => (n.children || []).map(i => N[i]);
    const raiz = por('finca_arnesano');
    comprobar(!!raiz && g.scenes[0].nodes.length === 1 && N[g.scenes[0].nodes[0]] === raiz, 'una sola raíz: finca_arnesano');
    comprobar(!!por('pasarela'), 'nodo de la pasarela');
    for (let n = 1; n <= 5; n++) {
        const s = por(`sector${n}`), sonda = por(`SUT0000${n}`), valvula = por(`AIRR0000${n}`);
        const bien = s && hijos(raiz).includes(s) && sonda && valvula && hijos(s).includes(sonda) && hijos(s).includes(valvula)
            && s.extras && s.extras.tags_mqtt && s.extras.tags_mqtt.suelo === `finca/sector${n}/suelo`
            && sonda.extras && sonda.extras.tag_mqtt === `finca/sector${n}/suelo`
            && valvula.extras && valvula.extras.tag_mqtt === `finca/sector${n}/riego`;
        comprobar(!!bien, `sector${n} (${s && s.extras ? s.extras.cultivo : '?'}): cuelga de la finca, con SUT0000${n} y AIRR0000${n} y sus tags MQTT`);
    }
    const sinNombre = N.filter(n => !n.name && (n.children || []).length).length;
    console.log(`  nodos: ${N.length} · con nombre propio: ${N.filter(n => n.name).length} · agrupadores sin nombre: ${sinNombre}`);
    console.log(fallos ? `PRU-21: ${fallos} comprobaciones fallan` : 'PRU-21: maqueta glTF válida y vinculada a los tags');
    process.exit(fallos ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
