// Pruebas de las funciones del flujo de Node-RED (PRU-02 a PRU-05). Ejecutar: node --test pruebas/
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { cargar, salidas } = require('./nodo_red');

const TS = '2025-08-13 07:10:00';
const mas = (ts, min) => {                   // suma minutos a un ts 'AAAA-MM-DD HH:MM:SS' (hora de la finca)
    const d = new Date(ts.replace(' ', 'T') + 'Z');
    return new Date(d.getTime() + min * 60000).toISOString().slice(0, 19).replace('T', ' ');
};

// ---------------------------------------------------------------- PRU-02 · validación y cuarentena
test('PRU-02 · una lectura dentro de rango pasa entera y no va a cuarentena', () => {
    const { funciones } = cargar();
    const [validas, cuarentena] = salidas(funciones['Validar sonda']({ topic: 'finca/sector4/suelo', payload: { ts: TS, humedad: 50, ec: 1200, ph: 6.5 } }));
    assert.deepEqual(validas[0].payload, { ts: TS, sector: 'sector4', humedad: 50, ec: 1200, ph: 6.5 });
    assert.equal(cuarentena.length, 0);
});

test('PRU-02 · los límites del rango son válidos y un paso fuera va a cuarentena con su motivo', () => {
    const { funciones } = cargar();
    const v = p => salidas(funciones['Validar sonda']({ topic: 'finca/sector5/suelo', payload: { ts: TS, ...p } }));
    for (const p of [{ humedad: 0 }, { humedad: 100 }, { ec: 0 }, { ec: 5000 }, { ph: 3 }, { ph: 9 }]) {
        const [validas, cuarentena] = v(p);
        assert.equal(cuarentena.length, 0, JSON.stringify(p));
        assert.equal(validas.length, 1, JSON.stringify(p));
    }
    const casos = [[{ humedad: -1 }, 'humedad_fuera_de_rango'], [{ humedad: 101 }, 'humedad_fuera_de_rango'],
                   [{ ec: 5001 }, 'codigo_error_ec'], [{ ec: -1 }, 'codigo_error_ec'],
                   [{ ph: 2.9 }, 'ph_imposible'], [{ ph: 9.1 }, 'ph_imposible']];
    for (const [p, motivo] of casos) {
        const [validas, cuarentena] = v(p);
        assert.equal(validas.length, 0, `${JSON.stringify(p)}: un campo malo y ninguno bueno no debe salir como válido`);
        assert.equal(cuarentena.length, 1);
        assert.equal(cuarentena[0].motivo, motivo);
        assert.equal(cuarentena[0].valor, Object.values(p)[0]);
        assert.equal(cuarentena[0].sector, 'sector5');
    }
});

test('PRU-02 · un campo malo no tira los buenos y solo una humedad válida actualiza la última lectura', () => {
    const { funciones, global } = cargar();
    const [validas, cuarentena] = salidas(funciones['Validar sonda']({ topic: 'finca/sector5/suelo', payload: { ts: TS, humedad: 104, ec: 900, ph: 6 } }));
    assert.equal(validas[0].payload.humedad, null);
    assert.equal(validas[0].payload.ec, 900);
    assert.equal(cuarentena.length, 1);
    assert.equal((global.get('ultimaLectura') || {}).sector5, undefined, 'una humedad descartada no cuenta como lectura');
    funciones['Validar sonda']({ topic: 'finca/sector5/suelo', payload: { ts: mas(TS, 10), humedad: 60 } });
    assert.equal(global.get('ultimaLectura').sector5, mas(TS, 10));
});

test('PRU-02 · antes de validar, cada lectura se guarda en bruto con su hora de origen (lago de datos)', () => {
    const { funciones, global } = cargar();
    const guardar = p => salidas(funciones['Guardar en bruto (lago)']({ topic: 'finca/sector5/suelo', payload: p }));
    const [bruto] = guardar({ ts: TS, humedad: 104, ec: -32768, ph: 6 });          // lo que la validación va a apartar
    assert.equal(bruto[0].measurement, 'crudo');
    assert.deepEqual(bruto[0].payload, [{ humedad: 104, ec: -32768, ph: 6, ts_origen: TS }, { sector: 'sector5' }]);
    assert.equal(guardar({ ts: TS }).length, 0, 'un mensaje sin ninguna medida no se guarda');
    global.set('usarHoraOriginal', true);                                            // temporada completa: hora del dataset
    const [conHora] = guardar({ ts: TS, humedad: 60 });
    assert.ok(conHora[0].payload[0].time instanceof Date);
    assert.equal(conHora[0].payload[0].ts_origen, TS);
});

// ---------------------------------------------------------------- PRU-03 · clase agronómica
test('PRU-03 · la clase cambia exactamente en los cuatro umbrales de cada cultivo y el estado sale retenido', () => {
    const { funciones, global } = cargar();
    const S = global.get('sectores');
    assert.equal(Object.keys(S).length, 5);
    const ETIQ = ['Peligro', 'Estrés', 'Óptimo', 'Exceso', 'Saturación'];
    for (const [sector, u] of Object.entries(S)) {
        const casos = [[u.pwp - 1, 0], [u.pwp, 1], [u.madp - 1, 1], [u.madp, 2], [u.fc - 1, 2], [u.fc, 3], [u.sp - 1, 3], [u.sp, 4], [100, 4]];
        for (const [h, clase] of casos) {
            const [punto, estado, reglas] = salidas(funciones['Estado agronómico']({ payload: { ts: TS, sector, humedad: h, ec: null, ph: null } }));
            assert.equal(punto[0].measurement, 'suelo');
            assert.equal(punto[0].payload[0].clase, clase, `${sector} con ${h} %`);
            assert.equal(estado[0].topic, `finca/${sector}/estado`);
            assert.equal(estado[0].retain, true);
            assert.equal(estado[0].payload.etiqueta, ETIQ[clase]);
            assert.equal(reglas[0].payload.clase, clase);
        }
    }
});

test('PRU-03 · sin humedad se guarda el punto pero no se publica estado ni se evalúan reglas', () => {
    const { funciones } = cargar();
    const [punto, estado, reglas] = salidas(funciones['Estado agronómico']({ payload: { ts: TS, sector: 'sector4', humedad: null, ec: 1500, ph: 6.8 } }));
    assert.equal(punto[0].payload[0].ec, 1500);
    assert.equal(punto[0].payload[0].clase, undefined);
    assert.equal(estado.length + reglas.length, 0);
});

// ---------------------------------------------------------------- PRU-04 · reglas de alerta
function reglas() {
    const ctx = cargar();
    let ts = TS;
    const leer = (sector, h) => {
        ts = mas(ts, 10);
        const [mq] = salidas(ctx.funciones['Reglas de alerta']({ payload: { ts, sector, humedad: h } }));
        return (mq || []).map(m => m.payload.tipo);
    };
    const valvula = (sector, abierta, minAcum = 0, inicioTs = 'riego-1') => {
        const R = ctx.global.get('riego') || {};
        R[sector] = { abierta, minAcum, inicioTs };
        ctx.global.set('riego', R);
    };
    return { ...ctx, leer, valvula };
}

test('PRU-04 · regar: a la tercera lectura bajo el umbral con la válvula cerrada, una sola vez y con histéresis', () => {
    const r = reglas();                                  // sector4: umbral de inicio 80 %
    assert.deepEqual(r.leer('sector4', 79), []);
    assert.deepEqual(r.leer('sector4', 79), []);
    assert.deepEqual(r.leer('sector4', 79), ['regar']);
    assert.deepEqual(r.leer('sector4', 78), [], 'no se repite mientras dura el episodio');
    assert.deepEqual(r.leer('sector4', 81), [], 'subir 1 punto no rearma (hace falta umbral + 2)');
    assert.deepEqual(r.leer('sector4', 79), []);
    assert.deepEqual(r.leer('sector4', 82), [], 'umbral + 2: se rearma');
    r.leer('sector4', 79); r.leer('sector4', 79);
    assert.deepEqual(r.leer('sector4', 79), ['regar'], 'nuevo episodio, nueva recomendación');
});

test('PRU-04 · regar: con la válvula abierta no se recomienda regar', () => {
    const r = reglas();
    r.valvula('sector4', true, 10);
    for (let i = 0; i < 5; i++) assert.ok(!r.leer('sector4', 79).includes('regar'));
});

test('PRU-04 · peligro: a la tercera lectura bajo el punto de marchitez', () => {
    const r = reglas();                                  // sector1: PMP 20 %, inicio 40 %
    r.leer('sector1', 19); r.leer('sector1', 19);
    const t = r.leer('sector1', 19);
    assert.ok(t.includes('peligro'));
    assert.ok(t.includes('regar'), 'por debajo de la marchitez también está por debajo del umbral de riego');
    assert.ok(!r.leer('sector1', 19).includes('peligro'));
});

test('PRU-04 · sonda caída a las 36 lecturas en 0 % y aviso de recuperación al volver a medir', () => {
    const r = reglas();
    for (let i = 1; i < 36; i++) assert.deepEqual(r.leer('sector3', 0), [], `lectura ${i}`);
    assert.deepEqual(r.leer('sector3', 0), ['sonda_caida']);
    assert.deepEqual(r.leer('sector3', 0), []);
    assert.deepEqual(r.leer('sector3', 65), ['sonda_recuperada']);
});

test('PRU-04 · sonda congelada: el mismo valor 288 veces después de la primera lectura (48 h)', () => {
    const r = reglas();                                  // sector2 en 50 %: dentro de su rango, sin otras alertas
    for (let i = 1; i <= 288; i++) assert.deepEqual(r.leer('sector2', 50), [], `lectura ${i}`);
    assert.deepEqual(r.leer('sector2', 50), ['sonda_congelada']);
    assert.deepEqual(r.leer('sector2', 50), [], 'una sola vez');
    assert.deepEqual(r.leer('sector2', 51), ['sonda_recuperada'], 'al cambiar de valor avisa de que vuelve a medir');
    assert.deepEqual(r.leer('sector2', 52), []);
});

test('PRU-04 · riego sin efecto: 30 min regando bajo capacidad de campo y la humedad sube menos de 2 puntos', () => {
    const r = reglas();                                  // sector4: capacidad de campo 90 %
    r.valvula('sector4', false);
    r.leer('sector4', 84);                               // última lectura antes de abrir
    r.valvula('sector4', true, 10, 'evento-A'); assert.deepEqual(r.leer('sector4', 84), []);
    r.valvula('sector4', true, 20, 'evento-A'); assert.deepEqual(r.leer('sector4', 85), []);
    r.valvula('sector4', true, 30, 'evento-A'); assert.deepEqual(r.leer('sector4', 85), ['riego_sin_efecto']);
    r.valvula('sector4', true, 40, 'evento-A'); assert.deepEqual(r.leer('sector4', 85), [], 'una vez por riego');
});

test('PRU-04 · riego sin efecto: no salta si la humedad sube 2 puntos o más', () => {
    const r = reglas();
    r.valvula('sector4', false);
    r.leer('sector4', 84);
    r.valvula('sector4', true, 10, 'evento-B'); r.leer('sector4', 85);
    r.valvula('sector4', true, 20, 'evento-B'); r.leer('sector4', 86);
    r.valvula('sector4', true, 30, 'evento-B'); assert.deepEqual(r.leer('sector4', 86), []);
});

test('PRU-04 · las alertas salen con QoS 1, sin retener y con los seis campos del contrato', () => {
    const r = reglas();
    let ts = TS, mq = [];
    for (let i = 0; i < 3; i++) { ts = mas(ts, 10); [mq] = salidas(r.funciones['Reglas de alerta']({ payload: { ts, sector: 'sector4', humedad: 70 } })); }
    const m = mq.find(x => x.payload.tipo === 'regar');
    assert.equal(m.topic, 'finca/alerta/regar/sector4');
    assert.equal(m.qos, 1);
    assert.equal(m.retain, false);
    for (const k of ['ts', 'sector', 'cultivo', 'tipo', 'nivel', 'mensaje']) assert.ok(m.payload[k] !== undefined, k);
    assert.equal(m.payload.nivel, 'decision');
});

// ---------------------------------------------------------------- PRU-04 · alarma de residuo (pestaña 4)
function residuo() {
    const ctx = cargar();
    let ts = TS;
    const leer = (r1h, extra = {}) => {
        ts = mas(ts, 10);
        const [mq] = salidas(ctx.funciones['Alarma de residuo']({ payload: { ts, sector: 'sector5', cultivo: 'arándano', medida: 60,
            residuo: 0, umbral_residuo: 2, residuo_1h: r1h, umbral_residuo_1h: 2, pico: false, ...extra } }));
        return (mq || []).map(m => m.payload.tipo);
    };
    return { ...ctx, leer };
}

test('PRU-04 · residuo a 1 h: tres lecturas seguidas fuera de la banda y con el mismo signo, una vez por episodio', () => {
    const r = residuo();
    assert.deepEqual(r.leer(5), []);
    assert.deepEqual(r.leer(6), []);
    assert.deepEqual(r.leer(7), ['gemelo_sube_1h']);
    assert.deepEqual(r.leer(8), [], 'no se repite mientras sigue fuera');
    assert.deepEqual(r.leer(0.5), [], 'vuelve a la banda: se rearma');
    r.leer(5); r.leer(5);
    assert.deepEqual(r.leer(5), ['gemelo_sube_1h']);
});

test('PRU-04 · residuo a 1 h: un cambio de signo sin pasar por la banda es un episodio nuevo', () => {
    const r = residuo();                                   // caso real del 3-dic: pulso justo después de una bajada
    r.leer(-8); r.leer(-6);
    assert.deepEqual(r.leer(-3), ['gemelo_baja_1h']);
    assert.deepEqual(r.leer(13, { pico: true }), [], 'la lectura marcada como pico no cuenta');
    assert.deepEqual(r.leer(13.6), []);
    assert.deepEqual(r.leer(14.5), []);
    assert.deepEqual(r.leer(13.4), ['gemelo_sube_1h'], 'antes de la corrección este aviso no salía');
});

// ---------------------------------------------------------------- PRU-05 · vigilante
function vigilante() {
    const ctx = cargar();
    const tick = ts => {
        const [mq] = salidas(ctx.funciones['Vigilante de sondas']({ payload: { ts } }));
        return (mq || []).map(m => [m.payload.tipo, m.payload.sector]);
    };
    const lectura = (sector, ts) => {
        const u = ctx.global.get('ultimaLectura') || {};
        u[sector] = ts;
        ctx.global.set('ultimaLectura', u);
    };
    return { ...ctx, tick, lectura };
}

test('PRU-05 · un sector callado más de 120 min da sin_datos (en ≤ 130 min) y luego datos_recuperados', () => {
    const v = vigilante();
    for (const s of ['sector1', 'sector2', 'sector3', 'sector4', 'sector5']) v.lectura(s, TS);
    v.tick(TS);
    for (let m = 10; m <= 120; m += 10) {
        for (const s of ['sector1', 'sector2', 'sector3', 'sector5']) v.lectura(s, mas(TS, m));
        assert.deepEqual(v.tick(mas(TS, m)), [], `${m} min`);
    }
    for (const s of ['sector1', 'sector2', 'sector3', 'sector5']) v.lectura(s, mas(TS, 130));
    assert.deepEqual(v.tick(mas(TS, 130)), [['sin_datos', 'sector4']]);
    v.lectura('sector4', mas(TS, 140));
    for (const s of ['sector1', 'sector2', 'sector3', 'sector5']) v.lectura(s, mas(TS, 140));
    assert.deepEqual(v.tick(mas(TS, 140)), [['datos_recuperados', 'sector4']]);
});

test('PRU-05 · tres sectores o más callados a la vez dan un único red_caida, y red_recuperada al volver', () => {
    const v = vigilante();
    for (const s of ['sector1', 'sector2', 'sector3', 'sector4', 'sector5']) v.lectura(s, TS);
    v.tick(TS);
    assert.deepEqual(v.tick(mas(TS, 120)), []);
    assert.deepEqual(v.tick(mas(TS, 130)), [['red_caida', 'todos']]);
    assert.deepEqual(v.tick(mas(TS, 140)), [], 'una sola alerta por corte');
    for (const s of ['sector1', 'sector2', 'sector3', 'sector4', 'sector5']) v.lectura(s, mas(TS, 150));
    assert.deepEqual(v.tick(mas(TS, 150)), [['red_recuperada', 'todos']]);
});

test('PRU-05 · la red vuelve para cuatro sectores y uno sigue callado: se avisa de ese sector a los 30 min', () => {
    const v = vigilante();                               // caso real del 3-dic: sonda desconectada durante un corte de red
    const todos = ['sector1', 'sector2', 'sector3', 'sector4', 'sector5'], cuatro = todos.filter(s => s !== 'sector4');
    for (const s of todos) v.lectura(s, TS);
    v.tick(TS);
    assert.deepEqual(v.tick(mas(TS, 130)), [['red_caida', 'todos']]);
    for (const s of cuatro) v.lectura(s, mas(TS, 140));
    assert.deepEqual(v.tick(mas(TS, 140)), [['red_recuperada', 'todos']]);
    for (const s of cuatro) v.lectura(s, mas(TS, 150));
    assert.deepEqual(v.tick(mas(TS, 150)), [], 'margen: aún puede ser que la sonda tarde en volver');
    for (const s of cuatro) v.lectura(s, mas(TS, 160));
    assert.deepEqual(v.tick(mas(TS, 160)), [['sin_datos', 'sector4']]);
    for (const s of cuatro) v.lectura(s, mas(TS, 170));
    assert.deepEqual(v.tick(mas(TS, 170)), [], 'una sola vez');
    for (const s of todos) v.lectura(s, mas(TS, 180));
    assert.deepEqual(v.tick(mas(TS, 180)), [['datos_recuperados', 'sector4']]);
});

test('PRU-05 · si tras el corte de red siguen callados tres sectores o más, sigue siendo la red: sin avisos sueltos', () => {
    const v = vigilante();
    const todos = ['sector1', 'sector2', 'sector3', 'sector4', 'sector5'];
    for (const s of todos) v.lectura(s, TS);
    v.tick(TS);
    assert.deepEqual(v.tick(mas(TS, 130)), [['red_caida', 'todos']]);
    for (let m = 140; m <= 200; m += 10) {
        for (const s of ['sector1', 'sector2']) v.lectura(s, mas(TS, m));
        const r = v.tick(mas(TS, m));
        assert.deepEqual(r, m === 140 ? [['datos_recuperados', 'sector1'], ['datos_recuperados', 'sector2']] : [], `${m} min`);
    }
});

// ---------------------------------------------------------------- PRU-18 · fallos provocados (parte automática)
function fila(ts, h = { 1: 30, 2: 31, 3: 0, 4: 82, 5: 60 }) {
    const r = { ts, temp: 26, hr: 60, lluvia: 0, viento: 8, radiacion: 300, presion: 1013 };
    for (let n = 1; n <= 5; n++) Object.assign(r, { [`s${n}_humedad`]: h[n], [`s${n}_ec`]: 900, [`s${n}_ph`]: 6.5, [`s${n}_riego_min`]: 0, [`s${n}_litros`]: 0 });
    return r;
}
const suelos = msgs => Object.fromEntries(msgs.filter(m => m.topic.endsWith('/suelo')).map(m => [m.topic.split('/')[1], m.payload.humedad]));
// Una reproducción en marcha, como al pulsar ▶: «Publicar como sensores» solo saca las filas de la reproducción vigente
// (msg.reproduccion). Devuelve la función que publica una fila de esa reproducción.
function enMarcha(ctx, boton = {}) {
    ctx.funciones['Configurar reproducción']({ payload: boton });
    const id = ctx.global.get('reproduccion').id;
    return f => salidas(ctx.funciones['Publicar como sensores']({ payload: f, reproduccion: id }));
}

test('PRU-18 · sonda desconectada: el reproductor deja de mandar ese sector y el resto sigue igual', () => {
    const ctx = cargar(), { funciones } = ctx, publicar = enMarcha(ctx);
    funciones['Fallos provocados']({ payload: { tipo: 'desconectada', sector: 'sector4' } });
    const [msgs] = publicar(fila(TS));
    const s = suelos(msgs);
    assert.equal(s.sector4, undefined);
    assert.deepEqual(Object.keys(s).sort(), ['sector1', 'sector2', 'sector3', 'sector5']);
    assert.ok(msgs.some(m => m.topic === 'finca/meteo'));
    funciones['Fallos provocados']({ payload: { tipo: 'quitar' } });
    assert.equal(suelos(publicar(fila(mas(TS, 10)))[0]).sector4, 82);
});

test('PRU-18 · red caída: ningún sector manda humedad, pero llegan la meteorología y el riego', () => {
    const ctx = cargar(), { funciones } = ctx, publicar = enMarcha(ctx);
    funciones['Fallos provocados']({ payload: { tipo: 'red' } });
    const [msgs] = publicar(fila(TS));
    assert.deepEqual(suelos(msgs), {});
    assert.ok(msgs.some(m => m.topic === 'finca/meteo') && msgs.filter(m => m.topic.endsWith('/riego')).length === 5);
});

test('PRU-18 · sonda congelada repite su primer valor; el pulso suma 15 puntos durante 1 h y se apaga solo', () => {
    const ctx = cargar(), { funciones, global } = ctx, publicar = enMarcha(ctx);
    funciones['Fallos provocados']({ payload: { tipo: 'congelada', sector: 'sector2' } });
    funciones['Fallos provocados']({ payload: { tipo: 'pulso', sector: 'sector5' } });
    const vistos2 = [], vistos5 = [];
    for (let i = 0; i < 8; i++) {
        const s = suelos(publicar(fila(mas(TS, 10 * i), { 1: 30, 2: 31 + i, 3: 0, 4: 82, 5: 60 }))[0]);
        vistos2.push(s.sector2); vistos5.push(s.sector5);
    }
    assert.deepEqual(vistos2, [31, 31, 31, 31, 31, 31, 31, 31]);
    assert.deepEqual(vistos5, [75, 75, 75, 75, 75, 75, 60, 60]);
    assert.equal(global.get('fallos').sector5, undefined, 'el pulso se borra solo');
});

test('PRU-18 · de extremo a extremo en el flujo: desconectar S4 da sin_datos de S4 a los 130 min de datos', () => {
    const ctx = cargar(), { funciones } = ctx, publicar = enMarcha(ctx);
    const alertas = [];
    const paso = ts => {
        const [msgs] = publicar(fila(ts));
        for (const m of msgs) {
            if (m.topic.endsWith('/suelo')) funciones['Validar sonda'](m);
            if (m.topic === 'finca/meteo') for (const a of salidas(funciones['Vigilante de sondas']({ payload: m.payload }))[0] || []) alertas.push([ts, a.payload.tipo, a.payload.sector]);
        }
    };
    paso(TS);
    funciones['Fallos provocados']({ payload: { tipo: 'desconectada', sector: 'sector4' } });
    for (let m = 10; m <= 140; m += 10) paso(mas(TS, m));
    assert.deepEqual(alertas, [[mas(TS, 130), 'sin_datos', 'sector4']]);
    funciones['Fallos provocados']({ payload: { tipo: 'quitar' } });
    paso(mas(TS, 150));                  // la meteorología llega antes que la sonda en cada fila:
    paso(mas(TS, 160));                  // el aviso de vuelta sale con la fila siguiente
    assert.deepEqual(alertas.at(-1), [mas(TS, 160), 'datos_recuperados', 'sector4']);
});

// ---------------------------------------------------------------- PRU-32 · de dónde salen los datos: registro real o simulación
const BOTON_SIM = () => JSON.parse(cargar().nodos.find(n => n.id === 'injectSim').payload);

test('PRU-32 · el botón de la demo real reproduce el CSV de la finca y lo dice por finca/origen (retenido, QoS 1)', () => {
    const { funciones, global, nodos } = cargar();
    const boton = JSON.parse(nodos.find(n => n.id === 'inject002').payload);
    const [csv, origen] = salidas(funciones['Configurar reproducción']({ payload: boton }));
    assert.equal(csv[0].filename, '/data/datos/finca_arnesano_10min.csv');
    assert.equal(origen[0].topic, 'finca/origen');
    assert.equal(origen[0].retain, true);
    assert.equal(origen[0].qos, 1);
    assert.equal(origen[0].payload.origen, 'registro');
    assert.equal(origen[0].payload.simulacion, false);
    assert.equal(global.get('sectores').sector5.inicio, 50, 'umbrales del dataset');
});

test('PRU-32 · el botón de la simulación reproduce la finca simulada, lo rotula y riega el arándano al entrar en estrés', () => {
    const { funciones, global } = cargar();
    const boton = BOTON_SIM();
    assert.equal(boton.origen, 'simulacion');
    const [csv, origen] = salidas(funciones['Configurar reproducción']({ payload: boton }));
    assert.equal(csv[0].filename, '/data/datos/finca_simulada_riego_auto.csv');
    assert.deepEqual([origen[0].payload.origen, origen[0].payload.simulacion, origen[0].retain], ['simulacion', true, true]);
    assert.match(origen[0].payload.nombre, /simulada/);
    assert.equal(global.get('reproduccion').desde, '2025-07-25 06:00:00');
    assert.equal(global.get('sectores').sector5.inicio, 70);
    assert.equal(global.get('sectores').sector4.inicio, 80, 'los demás sectores, como en el dataset');
    // y al volver a la demo real, vuelven los umbrales del dataset
    funciones['Configurar reproducción']({ payload: { desde: '2025-07-25 00:00:00', hasta: '2025-09-01 00:00:00' } });
    assert.equal(global.get('sectores').sector5.inicio, 50);
    assert.equal(global.get('reproduccion').origen, 'registro');
});

test('PRU-32 · el fichero lo decide el origen: la finca simulada no se puede reproducir diciendo que es el registro', () => {
    const SIMULADA = '/data/datos/finca_simulada_riego_auto.csv', REAL = '/data/datos/finca_arnesano_10min.csv';
    for (const [payload, fichero, origen] of [
        [{ origen: 'registro', fichero: SIMULADA }, REAL, 'registro'],          // un botón retocado a mano no cuela la simulación
        [{ fichero: SIMULADA }, REAL, 'registro'],
        [{ origen: 'simulacion', fichero: REAL }, SIMULADA, 'simulacion'],
        [{ origen: 'otra cosa' }, REAL, 'registro']]) {
        const { funciones, global } = cargar();
        const [csv, aviso] = salidas(funciones['Configurar reproducción']({ payload }));
        assert.deepEqual([csv[0].filename, aviso[0].payload.origen, global.get('reproduccion').fichero], [fichero, origen, fichero], JSON.stringify(payload));
    }
});

test('PRU-32 · en la simulación la regla «regar» del arándano salta al 70 %; con el registro real, no', () => {
    const leer = (ctx, h) => { const [mq] = salidas(ctx.funciones['Reglas de alerta']({ payload: { ts: TS, sector: 'sector5', humedad: h } })); return (mq || []).map(m => m.payload.tipo); };
    const real = cargar();
    real.funciones['Configurar reproducción']({ payload: {} });
    assert.deepEqual([leer(real, 69), leer(real, 69), leer(real, 69)], [[], [], []]);
    const sim = cargar();
    sim.funciones['Configurar reproducción']({ payload: BOTON_SIM() });
    assert.deepEqual([leer(sim, 69), leer(sim, 69), leer(sim, 69)], [[], [], ['regar']]);
});

test('PRU-32 · el origen se guarda en InfluxDB para que los paneles digan si lo que enseñan es una simulación', () => {
    const { funciones, global } = cargar();
    const [sim] = salidas(funciones['Registrar origen']({ topic: 'finca/origen', payload: { origen: 'simulacion', nombre: 'Finca simulada con riego automático' } }));
    assert.equal(sim[0].measurement, 'origen');
    assert.deepEqual(sim[0].payload, [{ simulacion: 1, nombre: 'Finca simulada con riego automático' }, { origen: 'simulacion' }]);
    assert.equal(global.get('origen'), 'simulacion');
    const [real] = salidas(funciones['Registrar origen']({ topic: 'finca/origen', payload: { origen: 'registro', nombre: 'Registro real de la finca' } }));
    assert.deepEqual(real[0].payload, [{ simulacion: 0, nombre: 'Registro real de la finca' }, { origen: 'registro' }]);
});

test('PRU-32 · el nodo que lee el CSV toma el fichero del mensaje y el botón nuevo va al mismo reproductor', () => {
    const { nodos } = cargar();
    const N = Object.fromEntries(nodos.map(n => [n.id, n]));
    assert.deepEqual([N.filein006.filename, N.filein006.filenameType], ['filename', 'msg']);
    assert.deepEqual(N.injectSim.wires, [['functi005']]);
    assert.deepEqual(N.functi005.wires, [['filein006'], ['mqttou012'], ['delay009']]);
    assert.equal(N.mqttinOrigen.topic, 'finca/origen');
    assert.deepEqual(N.functiOrigen.wires, [['influx027']]);
});

// ---------------------------------------------------------------- PRU-35 · cambiar de demo sin «⏹ Parar»
// El 6-dic, en el PC del autor, la maqueta rotuló «Simulación» lecturas del registro real: se pulsó la simulación con
// agosto en marcha, el aviso finca/origen salió en el acto y las filas de agosto que quedaban en la cola siguieron saliendo.
test('PRU-35 · cada ▶ vacía la cola del Ritmo, como «⏹ Parar», y marca las filas de su reproducción', () => {
    const { funciones, global, nodos } = cargar();
    const N = Object.fromEntries(nodos.map(n => [n.id, n]));
    assert.equal(N.functi005.outputs, 3);
    assert.deepEqual(N.functi005.wires[2], ['delay009'], 'la salida 3 va al nodo Ritmo');
    assert.deepEqual(N.change010.wires, [['delay009']], '«⏹ Parar» va al mismo nodo');
    for (const boton of [{}, BOTON_SIM()]) {
        const [csv, , vaciar] = salidas(funciones['Configurar reproducción']({ payload: boton }));
        assert.deepEqual(vaciar.map(m => m.reset), [true]);
        assert.equal(csv[0].reproduccion, global.get('reproduccion').id);
    }
});

test('PRU-35 · al pasar de agosto a la simulación sin parar, una fila de agosto que quedaba no sale y las nuevas sí', () => {
    const ctx = cargar(), { funciones, global } = ctx;
    const [[leerAgosto]] = salidas(funciones['Configurar reproducción']({ payload: {} }));
    const agosto = leerAgosto.reproduccion;
    const filaAgosto = { payload: fila('2025-07-25 03:30:00', { 1: 30, 2: 31, 3: 0, 4: 82, 5: 60 }), reproduccion: agosto };
    assert.equal(salidas(funciones['Filtrar ventana'](filaAgosto)).length, 1, 'con agosto en marcha, su fila pasa');
    assert.ok(salidas(funciones['Publicar como sensores'](filaAgosto))[0].length > 0);
    const [[leerSim], [origen]] = salidas(funciones['Configurar reproducción']({ payload: BOTON_SIM() }));
    assert.equal(origen.payload.origen, 'simulacion');
    assert.notEqual(leerSim.reproduccion, agosto, 'dos ▶ seguidos, aunque sea en el mismo milisegundo, tienen marcas distintas');
    assert.ok(leerSim.reproduccion > agosto);
    // la fila de agosto que estaba en camino (antes del Ritmo) o en su cola (después) ya no sale
    assert.equal(salidas(funciones['Filtrar ventana']({ ...filaAgosto, payload: { ...filaAgosto.payload, ts: '2025-07-25 06:10:00' } })).length, 0);
    assert.equal(salidas(funciones['Publicar como sensores'](filaAgosto)).length, 0);
    // la primera fila de la simulación, sí
    const filaSim = { payload: fila('2025-07-25 06:00:00', { 1: 24.2, 2: 30, 3: 55, 4: 75, 5: 60 }), reproduccion: leerSim.reproduccion };
    assert.equal(salidas(funciones['Filtrar ventana'](filaSim)).length, 1);
    assert.equal(suelos(salidas(funciones['Publicar como sensores'](filaSim))[0]).sector3, 55);
    assert.equal(global.get('reproduccion').origen, 'simulacion');
});

test('PRU-35 · una fila sin marca de reproducción no se publica', () => {
    const ctx = cargar(), { funciones } = ctx;
    assert.equal(salidas(funciones['Publicar como sensores']({ payload: fila(TS) })).length, 0, 'sin ningún ▶ pulsado');
    funciones['Configurar reproducción']({ payload: {} });
    assert.equal(salidas(funciones['Publicar como sensores']({ payload: fila(TS) })).length, 0, 'con una reproducción en marcha, pero sin su marca');
});
