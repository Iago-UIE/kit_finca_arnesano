// Panel lateral del sector elegido: estado en grande, humedad con la edad del dato, lo que espera el gemelo,
// gráfica de las últimas 48 h, los tres indicadores con su regla y los avisos recientes.
import { CULTIVO, ESTADOS, COLOR_ESTADO, TINTA_ESTADO, TIPO, NIVEL, COLOR_NIVEL, NOTA, NOTA_SIM, num, hora, fechaCorta, horasTexto, partes } from './textos.js';
import { indexarAlertas, hasta, EDAD_MAX } from './estado.js';

const NS = 'http://www.w3.org/2000/svg';
const VENT = 288;                     // 48 h de pasos de 10 min
const DIA3 = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb'];
function S(tag, at, padre) { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (padre) padre.appendChild(e); return e; }
function E(tag, cls, texto, padre) { const e = document.createElement(tag); if (cls) e.className = cls; if (texto !== undefined) e.textContent = texto; if (padre) padre.appendChild(e); return e; }
const dia3 = ts => { const p = partes(ts); return DIA3[new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay()]; };

export function edadTexto(min) {
    if (min === null || min === undefined) return 'todavía sin lecturas';
    if (min <= 0) return 'al día';
    if (min < 60) return `hace ${min} min`;
    const h = Math.floor(min / 60), m = min % 60;
    if (h >= 48) return `hace ${Math.round(h / 24)} días`;
    return m ? `hace ${h} h ${m} min` : `hace ${h} h`;
}

const ICONO = {
    0: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    1: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.2L14.6 13.6H1.4z" fill="currentColor"/><path d="M8 6.4v3.4M8 11.6v.2" stroke="var(--icono-tinta)" stroke-width="1.8" stroke-linecap="round"/></svg>',
    2: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 8h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
};
const PALABRA = { 0: 'Bien', 1: 'Aviso', 2: 'Sin dato' };
const MOTIVO = {
    1: 'Aún faltan previsiones con las que compararlo (hacen falta 24).',
    2: 'El sector apenas cambia en 24 h: no hay nada que prever.',
    3: 'Este sector no tiene gemelo.',
    4: 'No se ha podido calcular.',
};

export function crearPanel(raiz, { alElegir }) {
    raiz.innerHTML = `
    <header class="p-cab">
      <div class="p-id">
        <h2 class="p-titulo"><span class="p-s"></span><span class="p-cultivo"></span></h2>
        <p class="p-pastilla"></p>
      </div>
      <nav class="p-sectores" aria-label="Elegir sector">
        ${[1, 2, 3, 4, 5].map(n => `<button type="button" data-s="${n}" aria-pressed="false">S${n}</button>`).join('')}
      </nav>
    </header>
    <p class="p-aviso-sensor" hidden></p>
    <section class="p-ahora" aria-label="Ahora">
      <div class="p-grande">
        <p class="p-rot">Humedad del suelo</p>
        <p class="p-valor"><span class="p-h">—</span><span class="p-u">%</span></p>
        <p class="p-edad"><span class="p-edad-t"></span></p>
      </div>
      <dl class="p-cifras">
        <div><dt>El gemelo esperaba</dt><dd class="p-e">—</dd></div>
        <div><dt>Regar en</dt><dd class="p-hh">—</dd></div>
        <div><dt>Dentro de 24 h</dt><dd class="p-p24">—</dd></div>
      </dl>
    </section>
    <section class="p-graf" aria-label="Últimas 48 horas">
      <div class="p-graf-cab">
        <h3>Últimas 48 horas</h3>
        <ul class="leyenda">
          <li><svg viewBox="0 0 22 8" aria-hidden="true"><path d="M1 4h20" class="l-med"/></svg>Medida</li>
          <li><svg viewBox="0 0 22 8" aria-hidden="true"><path d="M1 4h20" class="l-esp"/></svg>Esperada por el gemelo</li>
          <li class="l-umbral-li"><svg viewBox="0 0 22 8" aria-hidden="true"><path d="M1 4h20" class="l-umb"/></svg><span class="l-umbral-t">Umbral de riego</span></li>
          <li><svg viewBox="0 0 10 10" aria-hidden="true"><rect x="2" y="1" width="6" height="8" rx="1" class="l-rie"/></svg>Riego</li>
          <li><svg viewBox="0 0 10 10" aria-hidden="true"><circle cx="5" cy="5" r="3.5" class="l-avi"/></svg>Aviso</li>
        </ul>
      </div>
      <div class="p-lienzo"><svg class="g" role="img" aria-label="Humedad medida y esperada en las últimas 48 horas"></svg><div class="p-tip" hidden></div></div>
      <details class="p-tabla"><summary>Ver las últimas 12 h en tabla</summary><div class="p-tabla-c"></div></details>
    </section>
    <section class="p-kpi" aria-label="Indicadores">
      <div class="p-sec-cab"><h3>Indicadores</h3><p class="p-kpi-hora"></p></div>
      <div class="p-tiles">
        <div class="tile" data-k="0"><p class="t-rot">Horas de estrés en 24 h</p><p class="t-val"></p><p class="t-est"></p><p class="t-regla">Umbral: 6 h o más</p></div>
        <div class="tile" data-k="1"><p class="t-rot">Datos que llegan en 24 h</p><p class="t-val"></p><p class="t-est"></p><p class="t-regla">Umbral: menos del 90 %</p></div>
        <div class="tile" data-k="2"><p class="t-rot">Habilidad del gemelo en 7 días</p><p class="t-val"></p><p class="t-est"></p><p class="t-regla">Umbral: menos de 0,10</p></div>
      </div>
      <p class="p-hab"></p>
    </section>
    <section class="p-avisos" aria-label="Avisos recientes">
      <div class="p-sec-cab"><h3>Avisos recientes</h3><p class="p-avisos-n"></p></div>
      <ol class="lista-avisos"></ol>
    </section>
    <p class="p-nota"></p>`;

    const $ = q => raiz.querySelector(q);
    const botones = [...raiz.querySelectorAll('.p-sectores button')];
    botones.forEach(b => b.addEventListener('click', () => alElegir(Number(b.dataset.s))));
    const lienzo = $('.p-lienzo'), svg = $('.g'), tip = $('.p-tip'), tabla = $('.p-tabla');
    let ultimo = null, hoverPx = null;

    svg.addEventListener('pointermove', ev => { const r = svg.getBoundingClientRect(); hoverPx = (ev.clientX - r.left) * (svg.viewBox.baseVal.width / r.width); if (ultimo) pintarHover(); });
    svg.addEventListener('pointerleave', () => { hoverPx = null; tip.hidden = true; const c = svg.querySelector('.g-cruz'); if (c) c.remove(); });
    tabla.addEventListener('toggle', () => { if (tabla.open && ultimo) pintarTabla(); });
    new ResizeObserver(() => { if (ultimo) pintarGrafica(); }).observe(lienzo);

    // ---------------------------------------------------------------- gráfica
    let G = null;  // geometría de la última gráfica, para el cursor
    function pintarGrafica() {
        const { D, i, n } = ultimo;
        const U = D.umbrales[n];
        const W = Math.max(260, Math.round(lienzo.clientWidth || 352)), H = 220;
        svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('width', W); svg.setAttribute('height', H);
        svg.replaceChildren();
        const L = 30, R = 6, YA = 7, Y0 = 18, Y1 = H - 66, RG0 = H - 54, RG1 = H - 22, XL = H - 6;
        const a = i - VENT + 1;
        const x = j => L + (j - a) / (VENT - 1) * (W - L - R);
        const h = D.serie(n, 'h'), c = D.serie(n, 'c'), e = D.serie(n, 'e'), l = D.serie(n, 'l');
        let mn = U.pmp;
        for (let j = Math.max(0, a); j <= i; j++) {
            if (c[j] != null && h[j] != null) mn = Math.min(mn, h[j]);
            if (e[j] != null) mn = Math.min(mn, e[j]);
        }
        const lo = Math.max(0, Math.floor((mn - 6) / 10) * 10);
        const y = v => Y1 - (Math.min(Math.max(v, lo), 100) - lo) / (100 - lo) * (Y1 - Y0);
        // bandas de estado del cultivo, con su nombre si caben
        const lim = [lo, U.pmp, U.madp, U.cc, U.sat, 100];
        for (let k = 0; k < 5; k++) {
            const v0 = Math.max(lim[k], lo), v1 = lim[k + 1];
            if (v1 <= lo) continue;
            S('rect', { x: L, y: y(v1), width: W - L - R, height: Math.max(0, y(v0) - y(v1)), fill: COLOR_ESTADO[k], class: 'g-banda' }, svg);
            if (y(v0) - y(v1) >= 14) { const t = S('text', { x: L + 5, y: (y(v0) + y(v1)) / 2 + 4, class: 'g-banda-t' }, svg); t.textContent = ESTADOS[k]; }
        }
        // rejilla
        const paso = (100 - lo) <= 50 ? 10 : 20;
        for (let v = Math.ceil(lo / paso) * paso; v <= 100; v += paso) {
            S('line', { x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'g-rej' }, svg);
            const t = S('text', { x: L - 5, y: y(v) + 4, class: 'g-eje', 'text-anchor': 'end' }, svg); t.textContent = String(v);
        }
        const tu = S('text', { x: L - 5, y: Y0 - 6, class: 'g-eje', 'text-anchor': 'end' }, svg); tu.textContent = '%';
        // medianoches
        for (let j = Math.max(0, a); j <= i; j++) {
            const ts = D.ts(j);
            if (ts && ts.slice(11, 16) === '00:00') {
                S('line', { x1: x(j), x2: x(j), y1: Y0, y2: RG1, class: 'g-dia' }, svg);
                const xx = Math.min(Math.max(x(j), L + 22), W - R - 22);
                const t = S('text', { x: xx, y: XL, class: 'g-eje', 'text-anchor': 'middle' }, svg); t.textContent = fechaCorta(ts);
            }
        }
        // umbral de riego (su rótulo va en la leyenda)
        S('line', { x1: L, x2: W - R, y1: y(U.inicio), y2: y(U.inicio), class: 'g-umbral' }, svg);
        raiz.querySelector('.l-umbral-t').textContent = `Regar por debajo de ${U.inicio} %`;
        // series: lo que esperaba el gemelo (discontinua) y lo medido (continua)
        const camino = (vals, ok) => {
            let d = '', boli = false; const sueltos = [];
            for (let j = Math.max(0, a); j <= i; j++) {
                const v = vals[j];
                if (v == null || !ok(j)) { boli = false; continue; }
                const sigue = j < i && vals[j + 1] != null && ok(j + 1);
                if (!boli && !sigue) sueltos.push(j);
                d += (boli ? 'L' : 'M') + x(j).toFixed(1) + ' ' + y(v).toFixed(1);
                boli = true;
            }
            return { d, sueltos };
        };
        const ce = camino(e, () => true);
        if (ce.d) S('path', { d: ce.d, class: 'g-esp' }, svg);
        const cm = camino(h, j => c[j] != null);
        if (cm.d) S('path', { d: cm.d, class: 'g-med' }, svg);
        for (const j of cm.sueltos) S('circle', { cx: x(j), cy: y(h[j]), r: 2, class: 'g-med-p' }, svg);
        // riego (franja propia, con su escala en litros)
        let maxL = 0;
        for (let j = Math.max(0, a); j <= i; j++) maxL = Math.max(maxL, l[j] || 0);
        S('line', { x1: L, x2: W - R, y1: RG1, y2: RG1, class: 'g-base' }, svg);
        const tl = S('text', { x: L - 5, y: RG1 - 2, class: 'g-eje', 'text-anchor': 'end' }, svg); tl.textContent = 'L';
        if (maxL > 0) {
            const bw = Math.max(1.6, (W - L - R) / VENT * 0.9);
            for (let j = Math.max(0, a); j <= i; j++) if (l[j] > 0) {
                const hh = Math.max(2, (l[j] / maxL) * (RG1 - RG0 - 12));
                S('rect', { x: x(j) - bw / 2, y: RG1 - hh, width: bw, height: hh, rx: Math.min(1, bw / 2), class: 'g-rie' }, svg);
            }
            const t = S('text', { x: L + 4, y: RG0 + 6, class: 'g-rie-t' }, svg); t.textContent = `Riego apuntado · máx. ${num(maxL)} L cada 10 min`;
        } else {
            const t = S('text', { x: L + 4, y: RG1 - 8, class: 'g-rie-t' }, svg); t.textContent = 'Sin riego apuntado en estas 48 h';
        }
        // avisos del sector y de toda la finca
        const IA = indexarAlertas(D);
        for (const lista of [IA.por[0], IA.por[n]]) {
            for (let k = hasta(lista, i); k >= 0 && lista[k][0] >= Math.max(0, a); k--) {
                const al = lista[k];
                S('circle', { cx: x(al[0]), cy: YA, r: al[3] === 'info' ? 2.5 : 3.5, fill: COLOR_NIVEL[al[3]] || '#7D877F', class: 'g-avi' }, svg);
            }
        }
        G = { W, H, L, R, a, x, y, Y0, Y1, RG1, D, i, n };
        if (hoverPx !== null) pintarHover();
    }

    function pintarHover() {
        if (!G) return;
        const { L, R, W, a, x, y, Y0, RG1, D, i, n } = G;
        const c0 = svg.querySelector('.g-cruz'); if (c0) c0.remove();
        if (hoverPx < L - 4 || hoverPx > W) { tip.hidden = true; return; }
        let j = Math.round(a + (hoverPx - L) / (W - L - R) * (VENT - 1));
        j = Math.min(Math.max(j, Math.max(0, a)), i);
        const g = S('g', { class: 'g-cruz' }, svg);
        S('line', { x1: x(j), x2: x(j), y1: Y0, y2: RG1, class: 'g-cruz-l' }, g);
        const h = D.serie(n, 'h')[j], c = D.serie(n, 'c')[j], e = D.serie(n, 'e')[j], l = D.serie(n, 'l')[j];
        if (e != null) S('circle', { cx: x(j), cy: y(e), r: 4, class: 'g-cruz-e' }, g);
        if (h != null && c != null) S('circle', { cx: x(j), cy: y(h), r: 4, class: 'g-cruz-m' }, g);
        const ts = D.ts(j);
        tip.replaceChildren();
        E('p', 't-cuando', `${dia3(ts)} ${fechaCorta(ts)} · ${hora(ts)}`, tip);
        E('p', null, h == null ? 'Medida: sin lectura' : c == null ? `Medida: ${num(h)} % (descartada)` : `Medida: ${num(h)} %`, tip);
        if (e != null) E('p', null, `Esperada: ${num(e)} %`, tip);
        if (l > 0) E('p', null, `Riego: ${num(l)} L`, tip);
        const IA = indexarAlertas(D);
        for (const lista of [IA.por[n], IA.por[0]]) for (let k = hasta(lista, j); k >= 0 && lista[k][0] === j; k--) {
            const al = lista[k];
            const p = E('p', 't-aviso', `${NIVEL[al[3]] || al[3]}: ${TIPO[al[2]] || al[2]}`, tip);
            p.style.setProperty('--c', COLOR_NIVEL[al[3]] || '#7D877F');
        }
        tip.hidden = false;
        const ancho = tip.offsetWidth || 170;
        const px = x(j) * (lienzo.clientWidth / W);
        tip.style.left = `${Math.max(0, Math.min(px > lienzo.clientWidth / 2 ? px - ancho - 12 : px + 12, lienzo.clientWidth - ancho))}px`;
    }

    function pintarTabla() {
        const { D, i, n } = ultimo;
        const caja = raiz.querySelector('.p-tabla-c');
        const t = E('table');
        const cab = E('tr', null, undefined, E('thead', null, undefined, t));
        for (const h of ['Hora', 'Medida', 'Esperada', 'Riego']) E('th', null, h, cab).scope = 'col';
        const cuerpo = E('tbody', null, undefined, t);
        const h = D.serie(n, 'h'), c = D.serie(n, 'c'), e = D.serie(n, 'e'), l = D.serie(n, 'l');
        for (let j = i; j > i - 72 && j >= 0; j--) {
            const f = E('tr', null, undefined, cuerpo);
            E('th', null, `${fechaCorta(D.ts(j))} ${hora(D.ts(j))}`, f).scope = 'row';
            E('td', null, h[j] == null ? 'sin lectura' : `${num(h[j])} %${c[j] == null ? ' (descartada)' : ''}`, f);
            E('td', null, e[j] == null ? '—' : `${num(e[j])} %`, f);
            E('td', null, l[j] > 0 ? `${num(l[j])} L` : '—', f);
        }
        caja.replaceChildren(t);
    }

    // ---------------------------------------------------------------- todo el panel
    function pintar(D, i, n, v) {
        ultimo = { D, i, n };
        const e = v.sectores[n];
        botones.forEach(b => b.setAttribute('aria-pressed', String(Number(b.dataset.s) === n)));
        $('.p-s').textContent = `S${n}`;
        $('.p-cultivo').textContent = CULTIVO[n];
        const pas = $('.p-pastilla');
        const valida = e.c != null && !e.sondaCaida && !e.sinDatos;
        if (e.sondaCaida) { pas.textContent = e.sondaCongelada ? 'Sonda congelada' : 'Sonda caída'; pas.style.background = '#5E6660'; pas.style.color = '#FCFBF7'; }
        else if (e.sinDatos) { pas.textContent = 'Sin datos'; pas.style.background = '#5E6660'; pas.style.color = '#FCFBF7'; }
        else if (valida) { pas.textContent = ESTADOS[e.c]; pas.style.background = COLOR_ESTADO[e.c]; pas.style.color = TINTA_ESTADO[e.c]; }
        else if (e.ultima !== null) {
            const c = D.serie(n, 'c')[e.ultima];
            pas.textContent = ESTADOS[c]; pas.style.background = COLOR_ESTADO[c]; pas.style.color = TINTA_ESTADO[c];
        } else { pas.textContent = 'Sin datos'; pas.style.background = '#5E6660'; pas.style.color = '#FCFBF7'; }

        const sensor = $('.p-aviso-sensor');
        const textoSensor = e.sondaCongelada ? 'La sonda repite el mismo valor desde hace 48 h: probablemente está atascada. Es un fallo del aparato, no del cultivo: no decidas con este dato.'
            : e.sondaCaida ? 'La sonda está averiada (marca 0 % todo el rato). Es un fallo del aparato, no del cultivo: los números de abajo no describen el suelo.'
            : e.sinDatos ? `No llega humedad válida desde hace más de 2 h. Lo que ves abajo es el último dato bueno, ${edadTexto(e.edad)}.`
            : v.redCaida ? 'Faltan lecturas de tres o más sectores a la vez: probablemente se ha caído la pasarela o el wifi de la finca.' : '';
        sensor.hidden = !textoSensor; sensor.textContent = textoSensor;

        // cifras del último dato válido, con su edad al lado
        const u = e.ultima;
        const base = u === null ? null : D.sector(n, u);
        $('.p-h').textContent = base ? num(base.h, 0) : '—';
        const edad = $('.p-edad');
        const caducado = e.edad !== null && e.edad > EDAD_MAX;
        edad.classList.toggle('caducado', caducado);
        edad.querySelector('.p-edad-t').textContent = u === null ? 'todavía sin lecturas'
            : `${e.edad <= 0 ? 'medida' : 'último dato bueno'} a las ${hora(D.ts(u))} · ${edadTexto(e.edad)}${caducado ? ' · caducado' : ''}`;
        // en la finca real el S3 no tiene gemelo (su sonda está caída); en la finca simulada, sí
        const sinGemelo = n === 3 && D.origen !== 'simulacion';
        $('.p-e').textContent = sinGemelo ? 'sin gemelo' : (base && base.e != null ? `${num(base.e, 0)} %` : '—');
        $('.p-hh').textContent = sinGemelo ? '—' : (base ? horasTexto(base.hh) : '—');
        $('.p-p24').textContent = sinGemelo ? '—' : (base && base.p24 != null ? `${num(base.p24, 0)} %` : '—');
        raiz.classList.toggle('dato-viejo', caducado || e.sondaCaida);

        pintarGrafica();
        if (tabla.open) pintarTabla();

        // indicadores
        const K = D.kpi(n, i);
        const tiles = raiz.querySelectorAll('.tile');
        const valores = K ? [K[1] == null ? '—' : `${num(K[1], 0)} h`, K[2] == null ? '—' : `${num(K[2], 0)} %`, K[3] == null ? '—' : num(K[3], 2)] : ['—', '—', '—'];
        const estados = K ? [K[4], K[5], K[6]] : [2, 2, 2];
        tiles.forEach((t, k) => {
            t.dataset.estado = String(estados[k]);
            t.querySelector('.t-val').textContent = valores[k];
            t.querySelector('.t-est').innerHTML = `${ICONO[estados[k]]}<span></span>`;
            t.querySelector('.t-est span').textContent = PALABRA[estados[k]];
        });
        $('.p-kpi-hora').textContent = K ? `calculados a las ${hora(D.ts(K[0]))}` : 'aún sin calcular (salen cada hora)';
        const hab = $('.p-hab');
        if (!K) hab.textContent = '';
        else if (K[3] == null) hab.textContent = `Habilidad: ${MOTIVO[K[9]] || MOTIVO[4]}`;
        else if (K[10] != null && K[11] != null) {
            hab.textContent = `Habilidad, en 7 días: el error típico del gemelo es de ${num(K[10])} puntos; el de suponer que la humedad «se queda igual que ahora», de ${num(K[11])}. `
                + (K[3] >= 0.1 ? 'El gemelo acierta más que esa suposición.' : K[3] > 0 ? 'El gemelo apenas mejora esa suposición.' : 'Por ahora el gemelo no mejora esa suposición.');
        } else hab.textContent = '';

        // avisos recientes (sector + toda la finca), del más nuevo al más viejo
        const IA = indexarAlertas(D);
        const L1 = IA.por[n], L0 = IA.por[0];
        let k1 = hasta(L1, i), k0 = hasta(L0, i);
        const ol = $('.lista-avisos');
        ol.replaceChildren();
        let total = 0;
        while (total < 5 && (k1 >= 0 || k0 >= 0)) {
            const usar1 = k0 < 0 || (k1 >= 0 && L1[k1][0] >= L0[k0][0]);
            const al = usar1 ? L1[k1--] : L0[k0--];
            const li = E('li', 'aviso', undefined, ol);
            li.style.setProperty('--c', COLOR_NIVEL[al[3]] || '#7D877F');
            const cab = E('p', 'a-cab', undefined, li);
            E('span', 'a-nivel', NIVEL[al[3]] || al[3], cab);
            E('span', 'a-tipo', TIPO[al[2]] || al[2], cab);
            E('span', 'a-cuando', `${al[1] === 0 ? 'Toda la finca · ' : ''}${fechaCorta(D.ts(al[0]))} ${hora(D.ts(al[0]))}`, cab);
            E('p', 'a-msg', al[4], li);
            total++;
        }
        if (!total) E('li', 'aviso-vacio', 'Ningún aviso todavía.', ol);
        const n24 = (() => { let c = 0; for (const lista of [L1, L0]) for (let k = hasta(lista, i); k >= 0 && lista[k][0] > i - 144; k--) if (lista[k][3] !== 'info') c++; return c; })();
        $('.p-avisos-n').textContent = n24 === 1 ? '1 en las últimas 24 h' : `${n24} en las últimas 24 h`;
        $('.p-nota').textContent = (D.origen === 'simulacion' ? NOTA_SIM : NOTA)[n];
    }

    return { pintar };
}
