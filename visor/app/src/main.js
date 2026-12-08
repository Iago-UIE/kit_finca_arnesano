// Arranque del visor: carga la grabación, monta la escena y el panel, y mueve el tiempo
// (reproducción de agosto o mensajes en directo del broker del kit).
import { Grabacion, EnDirecto } from './datos.js';
import { conectarMQTT } from './mqtt.js';
import { crearEscena } from './escena.js';
import { crearPanel, edadTexto } from './panel.js';
import { vista, indexarAlertas } from './estado.js';
import { TIPO, COLOR_NIVEL, ROTULO_SIM, num, hora, fecha, fechaCorta } from './textos.js';

const $ = q => document.querySelector(q);
const INICIO = { i: 2779, s: 4 };                 // 13 de agosto, 07:10: el calabacín sube más de lo esperado
const INICIO_SIM = { i: 0, s: 1 };                // la simulación se ve desde el principio: el tomate parte del 25 % real
const GRABADOS = ['grabacion', 'simulacion'];     // los dos modos con barra de tiempo (el tercero es el directo)
const VELOCIDADES = { lenta: 60, normal: 20, rapida: 5 };   // segundos de pantalla por cada día de datos
const PUEDE_DIRECTO = location.protocol === 'file:' || ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);

async function cargar(id = 'datos', fichero = 'datos_visor.json') {
    const nodo = document.getElementById(id);
    if (nodo && nodo.textContent.trim().length > 2) return JSON.parse(nodo.textContent);
    const r = await fetch(fichero);
    if (!r.ok) throw new Error(`No se pudo leer ${fichero} (${r.status})`);
    return r.json();
}

function leerHash() {
    const m = new URLSearchParams(location.hash.slice(1));
    const i = m.has('paso') ? Number(m.get('paso')) : NaN, s = m.has('sector') ? Number(m.get('sector')) : NaN;
    return { i: Number.isInteger(i) && i >= 0 ? i : null, s: Number.isInteger(s) && s >= 1 && s <= 5 ? s : null,
             modo: m.get('modo') === 'simulacion' ? 'simulacion' : 'grabacion' };
}

async function arrancar() {
    let bruto;
    try { bruto = await cargar(); }
    catch (err) { $('.cargando').textContent = `No se han podido cargar los datos: ${err.message}`; return; }
    const grabacion = new Grabacion(bruto);
    // La finca simulada con riego automático va aparte y rotulada. Si no está, el visor funciona igual sin ese modo.
    let brutoSim = null;
    try { brutoSim = await cargar('datos-sim', 'datos_visor_simulada.json'); } catch { /* sin simulación */ }
    const grabaciones = { grabacion, simulacion: brutoSim ? new Grabacion(brutoSim) : null };
    const h = PUEDE_DIRECTO ? leerHash() : { i: null, s: null, modo: 'grabacion' };   // la dirección guarda el momento solo en el fichero del kit
    let modo = h.modo === 'simulacion' && grabaciones.simulacion ? 'simulacion' : 'grabacion';
    let D = grabaciones[modo];
    const ini = modo === 'simulacion' ? INICIO_SIM : INICIO;
    let i = Math.min(h.i ?? ini.i, D.n - 1), sel = h.s ?? ini.s;
    const pos = { grabacion: modo === 'grabacion' ? i : INICIO.i, simulacion: modo === 'simulacion' ? i : INICIO_SIM.i };   // dónde se dejó cada uno
    let jugando = false, acumulado = 0, velocidad = 'normal';
    let siguiendo = true, conexion = null, mensajes = 0, ultimoMensaje = 0;

    // ---------------------------------------------------------------- escena y panel
    let escena = null;
    const margenArriba = () => {
        const hud = $('.hud'), esc = $('#escena');
        if (!hud || !esc.clientHeight || getComputedStyle(hud).position !== 'absolute') return 0;
        return (hud.offsetTop + hud.offsetHeight) / esc.clientHeight;
    };
    try { escena = crearEscena($('#escena'), { alElegir: elegir, margenArriba }); }
    catch (err) {
        console.error(err);
        const p = $('.sin-3d'); p.hidden = false;
    }
    const panel = crearPanel($('#panel'), { alElegir: elegir });
    $('.cargando').remove();

    // ---------------------------------------------------------------- barra de tiempo
    const rango = $('#paso'), boton = $('.play'), marcas = $('.marcas'), fechas = $('.fechas');
    const selVel = $('#velocidad');
    function pintarMarcas() {
        const n = D.n;
        marcas.replaceChildren(); fechas.replaceChildren();
        if (n < 2) return;
        const IA = indexarAlertas(D);
        const NS = 'http://www.w3.org/2000/svg';
        const svg = document.createElementNS(NS, 'svg');
        svg.setAttribute('viewBox', '0 0 1000 10'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('aria-hidden', 'true');
        for (const lista of [IA.por[0], IA.por[sel]]) for (const a of lista) {
            if (a[3] === 'info') continue;
            const l = document.createElementNS(NS, 'rect');
            l.setAttribute('x', String(a[0] / (n - 1) * 1000 - 1.2)); l.setAttribute('width', '2.4');
            l.setAttribute('y', a[3] === 'alarma' ? '0' : '3'); l.setAttribute('height', a[3] === 'alarma' ? '10' : '7');
            l.setAttribute('fill', COLOR_NIVEL[a[3]] || '#7D877F');
            svg.appendChild(l);
        }
        marcas.appendChild(svg);
        // una fecha por semana (o por día si hay poco)
        const dias = [];
        for (let j = 0; j < n; j++) { const ts = D.ts(j); if (ts && ts.slice(11, 16) === '00:00') dias.push(j); }
        const cada = dias.length > 14 ? 7 : dias.length > 6 ? 2 : 1;
        dias.forEach((j, k) => {
            if (k % cada) return;
            const s = document.createElement('span');
            s.style.left = `${j / (n - 1) * 100}%`;
            s.textContent = fechaCorta(D.ts(j));
            fechas.appendChild(s);
        });
        $('.marcas-cap').textContent = `Marcas: avisos de S${sel} y de toda la finca`;
    }
    function pintarBoton() {
        boton.setAttribute('aria-label', jugando ? 'Pausar' : 'Reproducir');
        boton.innerHTML = jugando
            ? '<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="4.5" y="3.5" width="4" height="13" rx="1"/><rect x="11.5" y="3.5" width="4" height="13" rx="1"/></svg>'
            : '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6 3.6v12.8a.8.8 0 0 0 1.2.7l10-6.4a.8.8 0 0 0 0-1.4l-10-6.4A.8.8 0 0 0 6 3.6z"/></svg>';
    }
    boton.addEventListener('click', () => {
        if (modo === 'directo') return;
        if (!jugando && i >= D.n - 1) i = 0;
        jugando = !jugando; acumulado = 0; pintarBoton();
        if (!jugando) guardarHash();
    });
    rango.addEventListener('input', () => {
        i = Number(rango.value);
        if (modo === 'directo') { siguiendo = i >= D.n - 1; pintarDirecto(); }
        aplicar(true);
    });
    rango.addEventListener('change', guardarHash);
    selVel.addEventListener('change', () => { velocidad = selVel.value; });

    // ---------------------------------------------------------------- pintar un instante
    let ultimoPanel = 0, panelPendiente = false;
    function aplicar(forzarPanel = false) {
        if (D.n === 0) return;
        i = Math.min(Math.max(i, 0), D.n - 1);
        const v = vista(D, i);
        if (escena) escena.actualizar(v);
        const ahora = performance.now();
        if (forzarPanel || !jugando || ahora - ultimoPanel > 90) { panel.pintar(D, i, sel, v); ultimoPanel = ahora; panelPendiente = false; }
        else panelPendiente = true;
        pintarBarra(v);
        rango.max = String(Math.max(D.n - 1, 1)); rango.value = String(i);
        rango.setAttribute('aria-valuetext', `${fecha(v.ts)}, ${hora(v.ts)}`);
    }
    function pintarBarra(v) {
        $('.r-fecha').textContent = fecha(v.ts);
        $('.r-hora').textContent = hora(v.ts);
        const m = v.meteo;
        const pon = (k, t) => { $(`.tiempo [data-k="${k}"] .v`).textContent = t; };
        pon('temp', m.temp == null ? '—' : `${num(m.temp, 0)} °C`);
        pon('hr', m.hr == null ? '—' : `${num(m.hr, 0)} %`);
        pon('viento', m.viento == null ? '—' : `${num(m.viento, 0)} km/h`);
        pon('radiacion', m.radiacion == null ? '—' : `${num(m.radiacion, 0)} W/m²`);
        pon('lluvia', m.lluvia == null ? '—' : `${num(m.lluvia)} mm/h`);
        pon('et0', m.et0 == null ? '—' : `${num(m.et0, 2)} mm/h`);
        $('.tiempo [data-k="lluvia"]').classList.toggle('activo', (m.lluvia || 0) > 0);
        const ag = $('.aviso-general');
        const texto = v.redCaida ? 'Red caída: faltan lecturas de tres o más sectores a la vez'
            : v.avisoGeneral ? `${TIPO[v.avisoGeneral[2]] || v.avisoGeneral[2]}: ${v.avisoGeneral[4]}` : '';
        ag.hidden = !texto; ag.textContent = texto;
    }

    function elegir(n) {
        if (n === sel) return;
        sel = n;
        if (escena) escena.elegir(n);
        pintarMarcas();
        aplicar(true);
        guardarHash();
    }
    function guardarHash() {
        if (!GRABADOS.includes(modo) || !PUEDE_DIRECTO) return;
        try { history.replaceState(null, '', `#paso=${i}&sector=${sel}${modo === 'simulacion' ? '&modo=simulacion' : ''}`); } catch { /* sin historia (iframe) */ }
    }

    // ---------------------------------------------------------------- directo
    const cajaDirecto = $('.directo'), cajaLinea = $('.linea');
    function pintarDirecto(estado) {
        const p = $('.d-estado');
        if (estado) p.dataset.estado = estado;
        const e = p.dataset.estado || 'desconectado';
        const seg = ultimoMensaje ? Math.round((Date.now() - ultimoMensaje) / 1000) : null;
        p.textContent = e === 'conectado'
            ? (mensajes ? `Conectado · ${num(mensajes, 0)} mensajes · el último ${seg <= 1 ? 'ahora mismo' : `hace ${seg} s`}${seg > 10 ? ' (¿está parada la reproducción en Node-RED?)' : ''}` : 'Conectado. Esperando datos: arranca la reproducción en Node-RED (pestaña 1, «▶ Agosto»).')
            : e === 'conectando' ? 'Conectando…'
            : e === 'error' ? 'No se puede conectar. ¿Está Docker en marcha y el puerto 9001 abierto? Lo vuelvo a intentar cada 3 s.'
            : 'Sin conexión con el broker. Lo vuelvo a intentar cada 3 s.';
        $('.volver-directo').hidden = siguiendo || modo !== 'directo';
        // R4: el estado del servicio del gemelo (mensaje retenido y testamento MQTT), siempre a la vista en directo
        const g = $('.d-gemelo'), srv = modo === 'directo' && e === 'conectado' ? D.servicio : null;
        g.hidden = srv === null || srv === undefined;
        g.dataset.estado = srv ? 'ok' : 'caido';
        g.textContent = srv ? 'Gemelo en marcha' : 'Gemelo caído: sus previsiones no se actualizan';
        document.body.dataset.gemelo = srv === false ? 'caido' : '';
    }
    let repintado = null, ultimoRepintado = 0;
    function programarRepintado() {
        const ahora = performance.now();
        clearTimeout(repintado);
        const hacer = () => {
            ultimoRepintado = performance.now();
            if (siguiendo) i = D.n - 1;
            if (D.n) { $('.esperando').hidden = true; aplicar(true); }
            if (performance.now() - ultimaMarca > 1500) { ultimaMarca = performance.now(); pintarMarcas(); }
        };
        if (ahora - ultimoRepintado > 400) hacer(); else repintado = setTimeout(hacer, 80);
    }
    let ultimaMarca = 0;
    // Cada conexión tiene un número: lo que diga un socket viejo (por ejemplo, su cierre) ya no cuenta.
    let generacion = 0, reintento = null;
    function abrirSocket(url) {
        const g = ++generacion;
        clearTimeout(reintento);
        conexion = conectarMQTT(url, 'finca/#', {
            alMensaje: (t, p) => {
                if (g !== generacion) return;
                mensajes++; ultimoMensaje = Date.now();
                if (D.mensaje(t, p)) programarRepintado();
                if (t === 'finca/gemelo/estado') { pintarDirecto(); pintarRotulo(); }
                if (t === 'finca/origen') pintarRotulo();
            },
            alEstado: e => {
                if (g !== generacion) return;
                pintarDirecto(e);
                // Si el broker se cae (o todavía no ha arrancado), se vuelve a intentar sola cada 3 s, sin perder lo recibido
                if ((e === 'desconectado' || e === 'error') && modo === 'directo') {
                    clearTimeout(reintento);
                    reintento = setTimeout(() => { if (g === generacion && modo === 'directo') abrirSocket(url); }, 3000);
                }
            },
        });
    }
    function conectar() {
        if (conexion) { generacion++; conexion.cerrar(); }
        const url = $('#broker').value.trim() || 'ws://localhost:9001';
        D = new EnDirecto(grabacion.umbrales, grabaciones.simulacion ? grabaciones.simulacion.umbrales : null);
        pintarRotulo();
        mensajes = 0; ultimoMensaje = 0; siguiendo = true; i = 0;
        $('.esperando').hidden = false;
        pintarDirecto('conectando');
        abrirSocket(url);
    }
    // Lo simulado va siempre rotulado: el modo «Simulación con riego» y el directo cuando el reproductor manda la simulación
    function pintarRotulo() {
        const sim = D.origen === 'simulacion';
        const r = $('.rotulo-sim');
        r.hidden = !sim; r.textContent = sim ? ROTULO_SIM : '';
        document.body.dataset.origen = sim ? 'simulacion' : 'registro';
    }
    function ponerModo(m) {
        if (m === modo || (m === 'simulacion' && !grabaciones.simulacion)) return;
        const antes = modo;
        if (GRABADOS.includes(antes) && D === grabaciones[antes]) pos[antes] = i;
        modo = m;
        document.querySelectorAll('.modo button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.modo === m)));
        document.body.dataset.modo = m;
        jugando = false; pintarBoton();
        if (m === 'directo') {
            cajaDirecto.hidden = false;
            $('.d-local').hidden = !PUEDE_DIRECTO; $('.d-publicada').hidden = PUEDE_DIRECTO;
            if (PUEDE_DIRECTO) conectar();
        } else {
            generacion++; clearTimeout(reintento);
            if (conexion) { conexion.cerrar(); conexion = null; }
            cajaDirecto.hidden = true; $('.esperando').hidden = true; document.body.dataset.gemelo = '';
            D = grabaciones[m]; i = pos[m]; siguiendo = true;
            pintarMarcas(); aplicar(true); guardarHash();
        }
        pintarRotulo();
    }
    document.querySelectorAll('.modo button').forEach(b => b.addEventListener('click', () => ponerModo(b.dataset.modo)));
    $('#conectar').addEventListener('click', conectar);
    $('.volver-directo').addEventListener('click', () => { siguiendo = true; i = D.n - 1; aplicar(true); pintarDirecto(); });
    $('.volver-grabacion').addEventListener('click', () => ponerModo('grabacion'));
    setInterval(() => { if (modo === 'directo' && conexion) pintarDirecto(); }, 1000);

    // ---------------------------------------------------------------- teclado
    window.addEventListener('keydown', ev => {
        const t = ev.target;
        if (t && (t.tagName === 'INPUT' && t.type !== 'range' || t.tagName === 'SELECT' || t.tagName === 'TEXTAREA')) return;
        if (ev.key >= '1' && ev.key <= '5') { elegir(Number(ev.key)); return; }
        if (ev.key === ' ' && t.tagName !== 'BUTTON' && t.tagName !== 'SUMMARY') { ev.preventDefault(); boton.click(); return; }
        if ((ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') && t.type !== 'range') {
            ev.preventDefault();
            i += (ev.key === 'ArrowRight' ? 1 : -1) * (ev.shiftKey ? 6 : 1);
            if (modo === 'directo') siguiendo = i >= D.n - 1;
            aplicar(true); guardarHash();
        }
    });

    // ---------------------------------------------------------------- bucle
    let antes = performance.now(), t = 0;
    function bucle(ahora) {
        const real = Math.min(0.5, (ahora - antes) / 1000), dt = Math.min(0.1, real); antes = ahora; t += dt;
        if (jugando && GRABADOS.includes(modo)) {
            acumulado += real * 144 / VELOCIDADES[velocidad];      // tiempo real: en un ordenador lento salta pasos, no se retrasa
            const pasos = Math.floor(acumulado);
            if (pasos > 0) {
                acumulado -= pasos;
                i = Math.min(i + pasos, D.n - 1);
                if (i >= D.n - 1) { jugando = false; pintarBoton(); guardarHash(); }
                aplicar();
            }
        }
        if (panelPendiente && performance.now() - ultimoPanel > 90) aplicar(true);
        if (escena) escena.tick(dt, t);
        requestAnimationFrame(bucle);
    }

    pintarBoton();
    if (escena) escena.elegir(sel);
    if (!grabaciones.simulacion) $('.modo button[data-modo="simulacion"]').hidden = true;
    document.querySelectorAll('.modo button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.modo === modo)));
    document.body.dataset.modo = modo;
    pintarRotulo();
    pintarMarcas();
    aplicar(true);
    requestAnimationFrame(bucle);
    // Exportar la maqueta a glTF (solo desde el fichero del kit: una página publicada no puede iniciar descargas)
    const botonExportar = $('.exportar');
    if (botonExportar && escena && PUEDE_DIRECTO) {
        botonExportar.hidden = false;
        botonExportar.addEventListener('click', async () => {
            botonExportar.disabled = true;
            try {
                const url = URL.createObjectURL(new Blob([await escena.exportar()], { type: 'model/gltf-binary' }));
                const a = document.createElement('a');
                a.href = url; a.download = 'finca_arnesano.glb';
                document.body.appendChild(a); a.click(); a.remove();
                setTimeout(() => URL.revokeObjectURL(url), 5000);
            } catch (err) { console.error(err); botonExportar.textContent = 'No se pudo exportar'; }
            botonExportar.disabled = false;
        });
    }
    const aBase64 = buf => { const b = new Uint8Array(buf); let s = ''; for (let k = 0; k < b.length; k += 0x8000) s += String.fromCharCode.apply(null, b.subarray(k, k + 0x8000)); return btoa(s); };
    window.__visor = { get i() { return i; }, get sel() { return sel; }, get D() { return D; }, get modo() { return modo; }, ir: k => { i = k; aplicar(true); }, elegir, ponerModo,
        exportarGLTF: async () => aBase64(await escena.exportar()) };
}

arrancar();
