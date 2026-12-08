// PRU-16 · Pruebas de la maqueta 3D (visor/gemelo_3d.html) en un Chromium sin pantalla.
//   1. Tres anchos (1440, 760 y 400 px) en claro y oscuro: carga sin errores, sin desbordar y en el instante inicial.
//   2. Interacción: clic en una etiqueta, cursor sobre la gráfica, reproducir, teclado y estados especiales.
//      Y el modo «Simulación con riego»: siempre rotulado, con el riego automático a la vista y sin mezclarse con el real.
//   3. Directo (con --directo): un broker MQTT local (TCP 1883 + WebSocket 9001) reproduce un trozo de la
//      grabación como si fuera el kit, y el visor tiene que pintarlo.
// Uso:  cd visor/pruebas && npm install && npx playwright install chromium && node probar_visor.js [--directo]
// (CHROMIUM=/ruta/a/chrome usa un Chromium ya instalado)
'use strict';
const path = require('node:path');
const fs = require('node:fs');
const { chromium } = require('playwright');

const VISOR = 'file://' + path.join(__dirname, '..', 'gemelo_3d.html');
const ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
let fallos = 0;
const comprobar = (cond, texto) => { console.log(`${cond ? 'ok   ' : 'FALLA'} · ${texto}`); if (!cond) fallos++; };
const errores = pag => {
    const e = [];
    pag.on('pageerror', x => e.push(x.message));
    pag.on('console', m => { if (m.type() === 'error' && !/ERR_(TUNNEL|NAME|INTERNET|CONNECTION)|fonts\.g/.test(m.text())) e.push(m.text()); });
    return e;
};
const listo = pag => pag.waitForFunction(() => window.__visor && document.querySelector('.etq'), null, { timeout: 30000 });

async function anchos(nav) {
    for (const [nombre, w, h, tema] of [['escritorio', 1440, 900, 'light'], ['tableta', 760, 900, 'dark'], ['móvil', 400, 860, 'light']]) {
        const pag = await nav.newPage({ viewport: { width: w, height: h }, colorScheme: tema });
        const e = errores(pag);
        await pag.goto(VISOR); await listo(pag); await pag.waitForTimeout(1500);
        const r = await pag.evaluate(() => ({ i: window.__visor.i, sel: window.__visor.sel, gl: !!document.querySelector('#escena canvas'),
            desborda: document.documentElement.scrollWidth > window.innerWidth, etiquetas: document.querySelectorAll('.etq').length,
            hora: document.querySelector('.r-hora').textContent }));
        comprobar(e.length === 0, `${nombre} (${w} px, ${tema}): sin errores${e.length ? ' → ' + e.join(' | ') : ''}`);
        comprobar(!r.desborda, `${nombre}: no desborda a lo ancho`);
        comprobar(r.gl && r.etiquetas === 5, `${nombre}: maqueta dibujada con 5 etiquetas`);
        comprobar(r.i === 2779 && r.sel === 4 && r.hora === '07:10', `${nombre}: empieza el 13-ago a las 07:10 con S4`);
        await pag.click('.modo button[data-modo="simulacion"]'); await pag.waitForTimeout(500);
        const s = await pag.evaluate(() => ({ desborda: document.documentElement.scrollWidth > window.innerWidth,
            rotulo: document.querySelector('.rotulo-sim'), visible: !document.querySelector('.rotulo-sim').hidden && document.querySelector('.rotulo-sim').getBoundingClientRect().width > 0,
            texto: document.querySelector('.rotulo-sim').textContent }));
        comprobar(s.visible && /Simulación/.test(s.texto) && /No son datos de la finca/.test(s.texto) && !s.desborda, `${nombre}: la simulación se ve rotulada y no desborda`);
        await pag.close();
    }
}

async function interaccion(nav) {
    const pag = await nav.newPage({ viewport: { width: 1440, height: 900 } });
    const e = errores(pag);
    await pag.goto(VISOR); await listo(pag); await pag.waitForTimeout(1000);
    await pag.click('.etq[data-s="5"]'); await pag.waitForTimeout(300);
    comprobar(await pag.evaluate(() => window.__visor.sel === 5 && document.querySelector('.p-s').textContent === 'S5'), 'clic en la etiqueta de S5 cambia el panel');
    const caja = await pag.locator('.g').boundingBox();
    await pag.mouse.move(caja.x + caja.width * 0.8, caja.y + caja.height * 0.4); await pag.waitForTimeout(300);
    comprobar(await pag.evaluate(() => !document.querySelector('.p-tip').hidden), 'el cursor sobre la gráfica muestra el detalle');
    const antes = await pag.evaluate(() => window.__visor.i);
    await pag.click('.play'); await pag.waitForTimeout(2500); await pag.click('.play');
    comprobar(await pag.evaluate(a => window.__visor.i > a, antes), 'reproducir avanza el tiempo');
    await pag.keyboard.press('2');
    comprobar(await pag.evaluate(() => window.__visor.sel === 2), 'la tecla 2 elige S2');
    await pag.evaluate(() => window.__visor.ir(2690));  // 12-ago 15:00: varios sectores sin datos
    await pag.waitForTimeout(300);
    comprobar(await pag.evaluate(() => !document.querySelector('.aviso-general').hidden), 'con la red caída aparece el aviso general');
    await pag.evaluate(() => { window.__visor.ir(2779); window.__visor.elegir(3); });
    await pag.waitForTimeout(300);
    comprobar(await pag.evaluate(() => document.querySelector('.p-pastilla').textContent === 'Sonda caída'), 'S3 se muestra como sonda caída, no como peligro');
    // ---- simulación con riego automático: aparte, rotulada y con el riego a la vista
    const etiquetas = () => pag.evaluate(() => [...document.querySelectorAll('.etq')].map(x => x.innerText.replace(/\s+/g, ' ')));
    await pag.evaluate(() => window.__visor.ir(2779));
    await pag.click('.modo button[data-modo="simulacion"]'); await pag.waitForTimeout(500);
    let s = await pag.evaluate(() => ({ modo: window.__visor.modo, origen: window.__visor.D.origen, i: window.__visor.i, hora: document.querySelector('.r-hora').textContent,
        rotulo: document.querySelector('.rotulo-sim').hidden ? '' : document.querySelector('.rotulo-sim').textContent, hash: location.hash, nota: document.querySelector('.p-nota').textContent }));
    comprobar(s.modo === 'simulacion' && s.origen === 'simulacion' && /Simulación · riego automático ficticio/.test(s.rotulo) && /^Simulación/.test(s.nota),
        'el modo «Simulación con riego» va rotulado en la maqueta y en la nota del sector');
    comprobar(s.i === 0 && s.hora === '06:00' && /modo=simulacion/.test(s.hash), `la simulación empieza al amanecer del 25-jul y la dirección guarda el modo (${s.hash})`);
    let et = await etiquetas();
    comprobar(et.filter(x => /Estrés/.test(x)).length === 4 && !et.some(x => /Sonda caída/.test(x)), 'simulación: parte con cuatro sectores en estrés y sin sonda caída');
    await pag.evaluate(() => window.__visor.ir(12)); await pag.waitForTimeout(300);
    et = await etiquetas();
    comprobar(et.filter(x => /Regando/.test(x)).length >= 3, `simulación: a las 08:00 el riego automático está regando (${et.filter(x => /Regando/.test(x)).length} sectores)`);
    await pag.evaluate(() => window.__visor.ir(30)); await pag.waitForTimeout(300);
    et = await etiquetas();
    comprobar(et.every(x => /Óptimo/.test(x)), 'simulación: a las 11:00 los cinco sectores están en «Óptimo»');
    await pag.keyboard.press('3'); await pag.waitForTimeout(300);
    s = await pag.evaluate(() => ({ e: document.querySelector('.p-e').textContent, hh: document.querySelector('.p-hh').textContent, pastilla: document.querySelector('.p-pastilla').textContent }));
    comprobar(/^\d+ %$/.test(s.e) && s.hh !== '—' && s.pastilla === 'Óptimo', `simulación: el S3 tiene sonda y gemelo (espera ${s.e}, regar en ${s.hh})`);
    await pag.click('.modo button[data-modo="grabacion"]'); await pag.waitForTimeout(400);
    s = await pag.evaluate(() => ({ modo: window.__visor.modo, origen: window.__visor.D.origen, i: window.__visor.i, oculto: document.querySelector('.rotulo-sim').hidden, hash: location.hash }));
    comprobar(s.modo === 'grabacion' && s.origen === 'registro' && s.i === 2779 && s.oculto && !/simulacion/.test(s.hash), 'al volver a la grabación real se quita el rótulo y sigue donde estaba');
    await pag.keyboard.press('3'); await pag.waitForTimeout(300);
    comprobar(await pag.evaluate(() => document.querySelector('.p-e').textContent === 'sin gemelo'), 'en el registro real el S3 sigue sin gemelo');
    comprobar(e.length === 0, `interacción sin errores${e.length ? ' → ' + e.join(' | ') : ''}`);
    await pag.close();
}

function brokerLocal() {
    const aedes = require('aedes')();
    const net = require('node:net'), http = require('node:http'), ws = require('websocket-stream');
    const tcp = net.createServer(aedes.handle).listen(1883);
    const web = http.createServer(); ws.createServer({ server: web }, aedes.handle); web.listen(9001);
    const publicar = (topic, payload, qos = 0, retain = false) => aedes.publish({ topic, payload: JSON.stringify(payload), qos, retain }, () => {});
    const parar = () => new Promise(r => { tcp.close(); web.close(); aedes.close(r); });
    return { publicar, parar };
}

async function directo(nav) {
    let broker = brokerLocal();
    const grabacion = path.join(__dirname, '..', 'herramientas', 'grabacion.jsonl');
    if (!fs.existsSync(grabacion)) { console.log('(falta herramientas/grabacion.jsonl: node herramientas/grabar.js)'); fallos++; return; }
    const filas = []; let fila = null;
    for (const l of fs.readFileSync(grabacion, 'utf8').split('\n')) {
        if (!l) continue;
        const [t, p] = JSON.parse(l);
        if (t === 'finca/meteo') { if (p.ts >= '2025-08-13 08:00:00') break; fila = p.ts >= '2025-08-12 18:00:00' ? [] : null; if (fila) filas.push(fila); }
        if (fila) fila.push([t, p]);
    }
    const pag = await nav.newPage({ viewport: { width: 1440, height: 900 } });
    const e = errores(pag);
    await pag.goto(VISOR); await listo(pag);
    await pag.click('.modo button[data-modo="directo"]');
    await pag.waitForTimeout(1500);
    for (const f of filas) { for (const [t, p] of f) broker.publicar(t, p); await new Promise(r => setTimeout(r, 60)); }
    await pag.waitForTimeout(1500);
    const r = await pag.evaluate(() => ({ n: window.__visor.D.n, hora: document.querySelector('.r-hora').textContent, estado: document.querySelector('.d-estado').textContent }));
    comprobar(r.n === filas.length, `directo: ${r.n} de ${filas.length} pasos recibidos`);
    comprobar(r.hora === '07:50' && /Conectado/.test(r.estado), `directo: muestra el último paso (${r.hora}) y el estado de la conexión`);
    // R4: el estado del servicio del gemelo (mensaje retenido) y su testamento MQTT se ven en la maqueta
    broker.publicar('finca/gemelo/estado', { en_marcha: true }, 1, true); await pag.waitForTimeout(400);
    comprobar(await pag.evaluate(() => { const g = document.querySelector('.d-gemelo'); return !g.hidden && /en marcha/.test(g.textContent); }),
        'directo: dice que el servicio del gemelo está en marcha');
    broker.publicar('finca/gemelo/estado', { en_marcha: false }, 1, true); await pag.waitForTimeout(400);
    comprobar(await pag.evaluate(() => /caído/.test(document.querySelector('.d-gemelo').textContent) && document.body.dataset.gemelo === 'caido'),
        'directo: el testamento del gemelo se ve como «Gemelo caído»');
    // QoS 1 puede repetir un mensaje: el mismo aviso dos veces se apunta una sola
    const ultimoTs = filas[filas.length - 1][0][1].ts;
    const aviso = { ts: ultimoTs, sector: 'sector2', cultivo: 'tomate (suelo)', humedad: 19, tipo: 'peligro', nivel: 'alarma', mensaje: 'Peligro (aviso de prueba)' };
    const antes = await pag.evaluate(() => window.__visor.D.d.alertas.length);
    broker.publicar('finca/alerta/peligro/sector2', aviso, 1); broker.publicar('finca/alerta/peligro/sector2', aviso, 1);
    await pag.waitForTimeout(400);
    comprobar(await pag.evaluate(a => window.__visor.D.d.alertas.length === a + 1, antes), 'directo: un aviso que llega repetido se apunta una sola vez');
    // el broker se cae y vuelve: la maqueta lo dice y se reconecta sola sin perder lo que ya tenía
    await broker.parar(); await pag.waitForTimeout(1200);
    const caido = await pag.evaluate(() => document.querySelector('.d-estado').textContent);
    comprobar(/Sin conexión|No se puede conectar/.test(caido) && /intentar/.test(caido), `directo: con el broker caído lo dice («${caido.slice(0, 40)}…»)`);
    broker = brokerLocal();
    await pag.waitForFunction(() => /Conectado/.test(document.querySelector('.d-estado').textContent), null, { timeout: 15000 }).catch(() => {});
    const vuelta = await pag.evaluate(() => ({ estado: document.querySelector('.d-estado').textContent, n: window.__visor.D.n }));
    comprobar(/Conectado/.test(vuelta.estado) && vuelta.n === filas.length, `directo: al volver el broker se reconecta sola y conserva los ${vuelta.n} pasos`);
    // el reproductor dice de dónde salen los datos (finca/origen, retenido): lo simulado se rotula también en directo, y al
    // cambiar de finca la maqueta empieza de cero, como el gemelo («memoria vacía»): nunca mezcla las dos (PRU-35)
    broker.publicar('finca/origen', { origen: 'simulacion', simulacion: true, nombre: 'Finca simulada con riego automático' }, 1, true); await pag.waitForTimeout(400);
    comprobar(await pag.evaluate(() => !document.querySelector('.rotulo-sim').hidden && window.__visor.D.origen === 'simulacion' && window.__visor.D.umbrales[5].inicio === 70),
        'directo: si el reproductor manda la simulación, la maqueta lo rotula y usa sus umbrales');
    const sinMezcla = await pag.evaluate(() => [window.__visor.D.n, window.__visor.D.d.alertas.length]);
    for (const ts of ['2025-07-25 06:00:00', '2025-07-25 06:10:00']) broker.publicar('finca/meteo', { ts, temp: 24, hr: 60, lluvia: 0, viento: 5, radiacion: 10, presion: 1010 });
    await pag.waitForTimeout(400);
    const conSim = await pag.evaluate(() => window.__visor.D.n);
    broker.publicar('finca/origen', { origen: 'registro', simulacion: false, nombre: 'Registro real de la finca' }, 1, true); await pag.waitForTimeout(400);
    const vuelta2 = await pag.evaluate(() => ({ oculto: document.querySelector('.rotulo-sim').hidden, inicio: window.__visor.D.umbrales[5].inicio, n: window.__visor.D.n }));
    comprobar(vuelta2.oculto && vuelta2.inicio === 50, 'directo: al volver al registro real se quita el rótulo');
    comprobar(sinMezcla[0] === 0 && sinMezcla[1] === 0 && conSim === 2 && vuelta2.n === 0,
        `directo: al cambiar de finca empieza de cero y no mezcla las dos (real → simulación: ${sinMezcla[0]} pasos y ${sinMezcla[1]} avisos; 2 filas simuladas → ${conSim}; vuelta al registro → ${vuelta2.n})`);
    const e2 = e.filter(x => !/WebSocket|ws:\/\//.test(x));
    comprobar(e2.length === 0, `directo sin errores${e2.length ? ' → ' + e2.join(' | ') : ''}`);
    await pag.close();
    await broker.parar();
}

(async () => {
    const nav = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ARGS });
    await anchos(nav);
    await interaccion(nav);
    if (process.argv.includes('--directo')) await directo(nav);
    await nav.close();
    console.log(fallos ? `PRU-16: ${fallos} comprobaciones fallan` : 'PRU-16: todas las comprobaciones correctas');
    process.exit(fallos ? 1 : 0);
})().catch(err => { console.error(err); process.exit(1); });
