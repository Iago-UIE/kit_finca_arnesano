// La maqueta 3D de la finca: cinco sectores en fila, su tierra se oscurece con la humedad, el aro y la
// etiqueta llevan el color del estado, las plantas amarillean con el estrés, el gotero se ilumina al regar,
// el sol sigue la hora y la radiación, llueve cuando llueve y un haz de luz marca cada aviso.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/examples/jsm/renderers/CSS2DRenderer.js';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import { CULTIVO, ESTADOS, COLOR_ESTADO, TINTA_ESTADO, COLOR_NIVEL, TIPO, num } from './textos.js';

const C = hex => new THREE.Color(hex);
const SUELO_SECO = C('#A47C52'), SUELO_MOJADO = C('#3A2616'), SUELO_SIN = C('#8E8F86');
const HOJA = [C('#8B6B3A'), C('#B9A443'), C('#4E8A3C'), C('#3F7A35'), C('#356D31')];
const HOJA_SIN = C('#7D8A6E');
const CIELO_LUZ_DIA = C('#e4f0fb'), CIELO_LUZ_NOCHE = C('#5d74a3'), SUELO_LUZ_DIA = C('#8a7a5c'), SUELO_LUZ_NOCHE = C('#2a3040');
const CIELO_NOCHE = C('#0E1A26'), CIELO_DIA = C('#9EC4E0'), CIELO_ALBA = C('#E2B48A'), CIELO_LLUVIA = C('#7E8C97');
// Dos disposiciones: los cinco bancales en fila (pantallas anchas) o en dos filas (pantallas estrechas).
// No es el plano real de la finca (el dataset no lo da): es una maqueta para leer los cinco sectores de un vistazo.
const DISPOSICION = {
    fila: { pos: [[-13, 0], [-6.5, 0], [0, 0], [6.5, 0], [13, 0]], caseta: [17.9, -4.4], camino: 6.4, x: [-15.8, 19.4], z: [-5.6, 4.6] },
    dos: { pos: [[-6.5, 5.4], [0, 5.4], [6.5, 5.4], [-3.25, -5.4], [3.25, -5.4]], caseta: [9.4, -6.2], camino: 11.4, x: [-9.3, 10.9], z: [-10.0, 10.0] },
};
const W = 4.4, L = 8, H = 0.45;
const CORTO = { 1: 'Tomate', 2: 'Tomate', 3: 'Tomate en maceta', 4: 'Calabacín', 5: 'Arándano' };
const rnd = (() => { let s = 20250813; return () => (s = s * 16807 % 2147483647) / 2147483647; })();

function marco(w, l, grosor, alto, mat) {
    const s = new THREE.Shape();
    s.moveTo(-w / 2, -l / 2); s.lineTo(w / 2, -l / 2); s.lineTo(w / 2, l / 2); s.lineTo(-w / 2, l / 2); s.lineTo(-w / 2, -l / 2);
    const a = w / 2 - grosor, b = l / 2 - grosor, h = new THREE.Path();
    h.moveTo(-a, -b); h.lineTo(-a, b); h.lineTo(a, b); h.lineTo(a, -b); h.lineTo(-a, -b);
    s.holes.push(h);
    const g = new THREE.ExtrudeGeometry(s, { depth: alto, bevelEnabled: false });
    g.rotateX(-Math.PI / 2);
    return new THREE.Mesh(g, mat);
}

export function crearEscena(contenedor, { alElegir, margenArriba = () => 0 }) {
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    contenedor.appendChild(renderer.domElement);
    const capa = new CSS2DRenderer();
    capa.domElement.className = 'capa-etiquetas';
    contenedor.appendChild(capa.domElement);

    const escena = new THREE.Scene();
    escena.background = CIELO_DIA.clone();
    escena.fog = new THREE.Fog(escena.background.clone(), 55, 140);
    const camara = new THREE.PerspectiveCamera(36, 1, 0.1, 500);
    camara.position.set(0, 17, 31);
    const controles = new OrbitControls(camara, renderer.domElement);
    const OBJETIVO = new THREE.Vector3(0, 1.1, 0);
    controles.target.copy(OBJETIVO);
    controles.enableDamping = true;
    controles.minDistance = 8;
    controles.maxDistance = 90;
    controles.maxPolarAngle = 1.36;

    // Luces: cielo, sol (con sombras) y una luna tenue para que de noche se lea
    const cielo = new THREE.HemisphereLight('#e4f0fb', '#8a7a5c', 1.1);
    const sol = new THREE.DirectionalLight('#fff1d2', 2.2);
    sol.castShadow = true;
    sol.shadow.mapSize.set(2048, 2048);
    Object.assign(sol.shadow.camera, { left: -24, right: 24, top: 16, bottom: -16, near: 1, far: 140 });
    sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.03;
    const luna = new THREE.DirectionalLight('#9db7e3', 0);
    luna.position.set(-25, 30, 18);
    escena.add(cielo, sol, sol.target, luna);

    // Terreno, camino y olivos (Arnesano está en Apulia)
    const campo = new THREE.Mesh(new THREE.CircleGeometry(110, 72), new THREE.MeshStandardMaterial({ color: '#CDBD93', roughness: 1 }));
    campo.rotation.x = -Math.PI / 2; campo.receiveShadow = true; escena.add(campo);
    const camino = new THREE.Mesh(new THREE.PlaneGeometry(40, 2.2), new THREE.MeshStandardMaterial({ color: '#E4D8B8', roughness: 1 }));
    camino.rotation.x = -Math.PI / 2; camino.position.set(0, 0.01, 6.2); camino.receiveShadow = true; escena.add(camino);
    const troncoMat = new THREE.MeshStandardMaterial({ color: '#6E5B45', roughness: 1 });
    const olivoMat = new THREE.MeshStandardMaterial({ color: '#7F9068', roughness: 0.9, flatShading: true });
    for (const [x, z, s] of [[-24, -14, 1.2], [-17, -19, 1], [-6, -21, 1.3], [7, -20, 1.1], [18, -18, 1.25], [26, -10, 1], [-27, -4, 0.9]]) {
        const o = new THREE.Group();
        const t = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.32, 1.8, 7), troncoMat); t.position.y = 0.9; t.castShadow = true;
        o.add(t);
        for (let k = 0; k < 4; k++) {
            const c = new THREE.Mesh(new THREE.IcosahedronGeometry(1 + rnd() * 0.5, 0), olivoMat);
            c.position.set((rnd() - 0.5) * 1.8, 2 + rnd() * 0.8, (rnd() - 0.5) * 1.6); c.castShadow = true; o.add(c);
        }
        o.position.set(x, 0, z); o.scale.setScalar(s); escena.add(o);
    }

    // Caseta con la pasarela (la antena por la que salen los datos)
    const caseta = new THREE.Group();
    const muro = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.8, 2.2), new THREE.MeshStandardMaterial({ color: '#ECE6D8', roughness: 0.9 }));
    muro.position.y = 0.9; muro.castShadow = muro.receiveShadow = true;
    const tejado = new THREE.Mesh(new THREE.ConeGeometry(2.05, 1, 4), new THREE.MeshStandardMaterial({ color: '#9A4A2C', roughness: 0.8 }));
    tejado.position.y = 2.3; tejado.rotation.y = Math.PI / 4; tejado.castShadow = true;
    const mastil = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 2.6, 6), new THREE.MeshStandardMaterial({ color: '#8E979C', metalness: 0.6, roughness: 0.4 }));
    mastil.position.set(0.8, 3.1, 0.6);
    const ledRed = new THREE.Mesh(new THREE.SphereGeometry(0.12, 12, 8), new THREE.MeshStandardMaterial({ color: '#3a3', emissive: '#2f9e44', emissiveIntensity: 1.5 }));
    ledRed.position.set(0.8, 4.45, 0.6);
    caseta.add(muro, tejado, mastil, ledRed);
    caseta.name = 'pasarela';
    caseta.userData = { tipo: 'pasarela IoT y antena (supuesta: el dataset no la describe)', avisos_mqtt: ['finca/alerta/red_caida/todos', 'finca/alerta/red_recuperada/todos'] };
    // Raíz de lo que es la finca (sectores y pasarela): es lo que se exporta a glTF. El terreno, los olivos,
    // la lluvia y las etiquetas acompañan en pantalla, pero no son equipos.
    const finca = new THREE.Group();
    finca.name = 'finca_arnesano';
    finca.userData = { lugar: 'Arnesano (Lecce, Apulia, Italia)', fuente: 'Soil Moisture, Irrigation Actuator and Weather Dataset (2025), CC BY 4.0',
        nota: 'Maqueta esquemática: el dataset no da el plano ni las medidas de la finca. 1 unidad = 1 m.',
        tiempo: { fuente: 'Open-Meteo (ERA5)', tag_mqtt: 'finca/meteo' },
        clima_invernadero: { equipos: ['STI00001', 'SUI00001', 'STE00001', 'SUE00001'], tag_mqtt: 'finca/invernadero' } };
    finca.add(caseta);
    escena.add(finca);

    // Lluvia
    const NLL = 2200;
    const lluviaPos = new Float32Array(NLL * 3);
    for (let i = 0; i < NLL; i++) { lluviaPos[i * 3] = (rnd() - 0.5) * 64; lluviaPos[i * 3 + 1] = rnd() * 24; lluviaPos[i * 3 + 2] = (rnd() - 0.5) * 44; }
    const lluviaGeo = new THREE.BufferGeometry(); lluviaGeo.setAttribute('position', new THREE.BufferAttribute(lluviaPos, 3));
    const lluviaMat = new THREE.PointsMaterial({ color: '#C2D6E8', size: 0.09, transparent: true, opacity: 0, depthWrite: false });
    const lluvia = new THREE.Points(lluviaGeo, lluviaMat); escena.add(lluvia);

    // Materiales compartidos
    const madera = new THREE.MeshStandardMaterial({ color: '#8C6A47', roughness: 0.9 });
    const tomateMat = new THREE.MeshStandardMaterial({ color: '#C8432B', roughness: 0.5 });
    const florMat = new THREE.MeshStandardMaterial({ color: '#E8B526', roughness: 0.6 });
    const calabacinMat = new THREE.MeshStandardMaterial({ color: '#2F5A2A', roughness: 0.6 });
    const bayaMat = new THREE.MeshStandardMaterial({ color: '#3C4D8C', roughness: 0.4 });
    const macetaMat = new THREE.MeshStandardMaterial({ color: '#B5633A', roughness: 0.85 });
    const sondaMat = new THREE.MeshStandardMaterial({ color: '#A3ABB0', metalness: 0.5, roughness: 0.4 });
    const tallo = new THREE.CylinderGeometry(0.03, 0.035, 0.5, 5);
    const bolaHoja = new THREE.IcosahedronGeometry(0.27, 0);
    const bolaArbusto = new THREE.IcosahedronGeometry(0.36, 1);
    const fruto = new THREE.SphereGeometry(0.075, 8, 6);
    const baya = new THREE.SphereGeometry(0.05, 6, 5);
    const hojaGrande = new THREE.SphereGeometry(0.44, 10, 6); hojaGrande.scale(1, 0.16, 0.72);

    function planta(cultivo, hojaMat) {
        const p = new THREE.Group();
        const add = (geo, mat, x, y, z, s = 1) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.scale.setScalar(s); m.castShadow = true; p.add(m); return m; };
        if (cultivo === 'tomate' || cultivo === 'maceta') {
            add(tallo, hojaMat, 0, 0.25, 0);
            for (let k = 0; k < 3; k++) add(bolaHoja, hojaMat, (rnd() - 0.5) * 0.32, 0.45 + k * 0.14, (rnd() - 0.5) * 0.32, 0.9 + rnd() * 0.3);
            for (let k = 0; k < 3; k++) add(fruto, tomateMat, (rnd() - 0.5) * 0.5, 0.32 + rnd() * 0.3, (rnd() - 0.5) * 0.5);
        } else if (cultivo === 'calabacin') {
            for (let k = 0; k < 5; k++) {
                const m = add(hojaGrande, hojaMat, Math.cos(k * 1.257) * 0.34, 0.2 + rnd() * 0.08, Math.sin(k * 1.257) * 0.34);
                m.rotation.set((rnd() - 0.5) * 0.4, -k * 1.257, 0.25);
            }
            add(new THREE.ConeGeometry(0.09, 0.18, 6), florMat, 0, 0.36, 0);
            const c = add(new THREE.CapsuleGeometry(0.06, 0.34, 4, 8), calabacinMat, 0.32, 0.08, 0.1); c.rotation.z = Math.PI / 2;
        } else {
            for (let k = 0; k < 3; k++) add(bolaArbusto, hojaMat, (rnd() - 0.5) * 0.25, 0.34 + k * 0.3, (rnd() - 0.5) * 0.25, 1 - k * 0.15);
            for (let k = 0; k < 9; k++) { const a = rnd() * 6.28, y = 0.3 + rnd() * 0.75; add(baya, bayaMat, Math.cos(a) * 0.36, y, Math.sin(a) * 0.36); }
        }
        p.fase = rnd() * 6.28;
        return p;
    }

    const elegibles = [];
    const sectores = {};
    for (let n = 1; n <= 5; n++) {
        const g = new THREE.Group();
        g.name = `sector${n}`;
        g.userData = { sector: n, cultivo: CULTIVO[n], modelo_de_suelo: ['TOMATO_SOIL', 'TOMATO_SOIL', 'TOMATO_POT', 'ZUCCHINI_SOIL', 'BLUEBERRY_SOIL'][n - 1],
            caudal_nominal_l_min: n === 5 ? 0.4 : 1.1,
            tags_mqtt: { suelo: `finca/sector${n}/suelo`, riego: `finca/sector${n}/riego`, estado: `finca/sector${n}/estado`,
                         gemelo: n === 3 ? null : `finca/gemelo/sector${n}`, kpi: `finca/gemelo/kpi/sector${n}`, avisos: `finca/alerta/+/sector${n}` } };
        const borde = (w, l, x, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, H, l), madera); m.position.set(x, H / 2, z); m.castShadow = m.receiveShadow = true; g.add(m); elegibles.push(m); };
        borde(W, 0.2, 0, -L / 2); borde(W, 0.2, 0, L / 2); borde(0.2, L, -W / 2, 0); borde(0.2, L, W / 2, 0);
        const cultivo = n <= 2 ? 'tomate' : n === 3 ? 'maceta' : n === 4 ? 'calabacin' : 'arandano';
        const tierraMat = new THREE.MeshStandardMaterial({ color: SUELO_SECO.clone(), roughness: 1 });
        const hojaMat = new THREE.MeshStandardMaterial({ color: HOJA[2].clone(), roughness: 0.85, flatShading: true });
        const plantas = new THREE.Group();
        if (cultivo === 'maceta') {
            const grava = new THREE.Mesh(new THREE.BoxGeometry(W - 0.4, H - 0.1, L - 0.4), new THREE.MeshStandardMaterial({ color: '#BDB6A8', roughness: 1 }));
            grava.position.y = (H - 0.1) / 2; grava.receiveShadow = true; g.add(grava); elegibles.push(grava);
            for (const x of [-0.95, 0.95]) for (let k = 0; k < 5; k++) {
                const z = -L / 2 + 1.0 + k * 1.5;
                const m = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.25, 0.5, 14), macetaMat); m.position.set(x, H + 0.2, z); m.castShadow = true; g.add(m); elegibles.push(m);
                const t = new THREE.Mesh(new THREE.CircleGeometry(0.3, 14), tierraMat); t.rotation.x = -Math.PI / 2; t.position.set(x, H + 0.44, z); g.add(t);
                const p = planta('maceta', hojaMat); p.position.set(x, H + 0.42, z); p.scale.setScalar(0.85); plantas.add(p);
            }
        } else {
            const tierra = new THREE.Mesh(new THREE.BoxGeometry(W - 0.4, H - 0.06, L - 0.4), tierraMat);
            tierra.position.y = (H - 0.06) / 2; tierra.receiveShadow = true; g.add(tierra); elegibles.push(tierra);
            const porFila = cultivo === 'tomate' ? 7 : 5, paso = (L - 1.6) / (porFila - 1);
            for (const x of [-0.95, 0.95]) for (let k = 0; k < porFila; k++) {
                const p = planta(cultivo, hojaMat); p.position.set(x + (rnd() - 0.5) * 0.12, H - 0.06, -L / 2 + 0.8 + k * paso); plantas.add(p);
            }
        }
        plantas.name = 'cultivo';
        g.add(plantas);
        plantas.traverse(o => { if (o.isMesh) elegibles.push(o); });

        // Gotero: dos tubos que se vuelven azules al regar, y gotas que saltan
        const tuboMat = new THREE.MeshStandardMaterial({ color: '#2A2F2C', emissive: '#000000', roughness: 0.6 });
        const gotero = new THREE.Group();
        gotero.name = `AIRR0000${n}`;
        gotero.userData = { tipo: 'válvula de riego y línea de goteo', tag_mqtt: `finca/sector${n}/riego`, campos: ['minutos', 'litros', 'valvula'],
            nota: 'los litros son minutos de válvula abierta × caudal nominal: no hay caudalímetro' };
        for (const x of [-0.95, 0.95]) {
            const t = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, L - 0.6, 6), tuboMat);
            t.rotation.x = Math.PI / 2; t.position.set(x + 0.28, cultivo === 'maceta' ? H + 0.47 : H - 0.02, 0); gotero.add(t);
        }
        g.add(gotero);
        const ND = 140, gotPos = new Float32Array(ND * 3), gotFase = new Float32Array(ND);
        for (let i = 0; i < ND; i++) { gotPos[i * 3] = (i % 2 ? 0.95 : -0.95) + 0.28; gotPos[i * 3 + 2] = (rnd() - 0.5) * (L - 1); gotFase[i] = rnd(); }
        const gotGeo = new THREE.BufferGeometry(); gotGeo.setAttribute('position', new THREE.BufferAttribute(gotPos, 3));
        const gotas = new THREE.Points(gotGeo, new THREE.PointsMaterial({ color: '#69ADF0', size: 0.11, transparent: true, opacity: 0, depthWrite: false }));
        g.add(gotas);

        // Charco cuando la tierra está saturada
        const charco = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.6, L - 0.8), new THREE.MeshStandardMaterial({ color: '#4F86C0', transparent: true, opacity: 0, roughness: 0.15, metalness: 0.1, depthWrite: false }));
        charco.rotation.x = -Math.PI / 2; charco.position.y = H - 0.05; g.add(charco);

        // Aro pintado con el color del estado, y marco de selección en el suelo
        const aroMat = new THREE.MeshStandardMaterial({ color: COLOR_ESTADO[2], emissive: '#000000', roughness: 0.5 });
        const aro = marco(W + 0.04, L + 0.04, 0.24, 0.07, aroMat); aro.position.y = H; g.add(aro);
        const selMat = new THREE.MeshBasicMaterial({ color: '#FCFBF7', transparent: true, opacity: 0 });
        const sel = marco(W + 1.1, L + 1.1, 0.16, 0.02, selMat); sel.position.y = 0.015; g.add(sel);

        // Sonda: un poste con su cabeza y un LED
        const poste = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.1, 6), sondaMat); poste.position.set(-W / 2 + 0.55, H + 0.4, L / 2 - 0.55);
        const cabeza = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.14), new THREE.MeshStandardMaterial({ color: '#F2F2EE', roughness: 0.5 }));
        cabeza.position.set(-W / 2 + 0.55, H + 0.98, L / 2 - 0.55);
        const ledMat = new THREE.MeshStandardMaterial({ color: '#2f9e44', emissive: '#2f9e44', emissiveIntensity: 1.4 });
        const led = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), ledMat); led.position.set(-W / 2 + 0.55, H + 1.0, L / 2 - 0.47);
        const sonda = new THREE.Group();
        sonda.name = `SUT0000${n}`;
        sonda.userData = { tipo: 'sonda de humedad del suelo (con CE y pH: SNPK0000' + n + ')', tag_mqtt: `finca/sector${n}/suelo`,
            campos: ['humedad', 'ec', 'ph'], unidades: ['% (0-100)', 'µS/cm', 'pH'] };
        sonda.add(poste, cabeza, led);
        g.add(sonda);

        // Haz de luz del aviso y onda de «subida sin riego apuntado»
        const hazMat = new THREE.MeshBasicMaterial({ color: '#C2410C', transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });
        const haz = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 7, 20, 1, true), hazMat); haz.position.y = H + 3.6; g.add(haz);
        const ondaMat = new THREE.MeshBasicMaterial({ color: '#7FB0E8', transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
        const onda = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.56, 40), ondaMat); onda.rotation.x = -Math.PI / 2; onda.position.y = H + 0.06; g.add(onda);

        // Etiqueta HTML
        const div = document.createElement('div');
        div.className = 'etq'; div.dataset.s = String(n); div.setAttribute('role', 'button'); div.tabIndex = -1;
        div.innerHTML = `<p class="etq-cab"><b>S${n}</b> <span class="etq-cultivo">${CORTO[n]}</span></p>
            <p class="etq-val"><span class="etq-h">—</span><span class="etq-chip">—</span></p>
            <p class="etq-edad" hidden></p>
            <p class="etq-aviso" hidden><span class="etq-punto"></span><span class="etq-aviso-t"></span></p>`;
        div.addEventListener('click', () => alElegir(n));
        const etq = new CSS2DObject(div); etq.center.set(0.5, 1); etq.position.set(0, H + 1.7, -L / 2 + 0.3); g.add(etq);

        finca.add(g);
        sectores[n] = {
            adornos: [gotas, charco, aro, sel, haz, onda, etq],          // se ven en pantalla, pero no son equipos: no se exportan
            g, plantas, tierraMat, hojaMat, tuboMat, gotas, gotFase, charco, aroMat, selMat, ledMat, hazMat, ondaMat, onda, div,
            obj: { suelo: SUELO_SECO.clone(), hoja: HOJA[2].clone(), aro: C(COLOR_ESTADO[2]), escalaY: 1, charco: 0, gotas: 0, haz: 0, sel: 0 },
            estado: {}, ondaT: 99,
        };
    }

    const ray = new THREE.Raycaster(), puntero = new THREE.Vector2();
    let abajo = null;
    renderer.domElement.addEventListener('pointerdown', e => { abajo = [e.clientX, e.clientY]; });
    renderer.domElement.addEventListener('pointerup', e => {
        if (!abajo || Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) > 6) return;
        const r = renderer.domElement.getBoundingClientRect();
        puntero.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
        ray.setFromCamera(puntero, camara);
        const hit = ray.intersectObjects(elegibles, false)[0];
        if (!hit) return;
        let o = hit.object; while (o && o.userData.sector === undefined) o = o.parent;
        if (o) alElegir(o.userData.sector);
    });

    // Encuadre: la fila de bancales entera, con hueco arriba para el reloj y las etiquetas.
    // Más cenital cuanto más estrecha es la pantalla, para que se vea el largo de cada bancal.
    let movida = false, disposicion = null;
    controles.addEventListener('start', () => { movida = true; });
    let caja = [];
    const pv = new THREE.Vector3();
    function colocar(nombre) {
        if (nombre === disposicion) return;
        disposicion = nombre; movida = false;
        const P = DISPOSICION[nombre];
        for (let n = 1; n <= 5; n++) sectores[n].g.position.set(P.pos[n - 1][0], 0, P.pos[n - 1][1]);
        caseta.position.set(P.caseta[0], 0, P.caseta[1]);
        camino.position.z = P.camino;
        OBJETIVO.set((P.x[0] + P.x[1]) / 2, 1.1, (P.z[0] + P.z[1]) / 2);
        caja = [];
        for (const x of P.x) for (const y of [0, 2.2]) for (const z of P.z) caja.push(new THREE.Vector3(x, y, z));
    }
    function encuadrar() {
        const w = contenedor.clientWidth, h = contenedor.clientHeight;
        if (!w || !h) return;
        renderer.setSize(w, h); capa.setSize(w, h);
        camara.aspect = w / h;
        colocar(camara.aspect < 1.15 ? 'dos' : 'fila');
        const etiq = (w < 760 ? 44 : 62) / h;                     // alto de las etiquetas, en fracción de pantalla
        const arriba = Math.max(0.2, 1 - 2 * (Math.min(margenArriba(), 0.35) + etiq) - 0.03);
        const abajo = -0.86, mitad = (arriba - abajo) / 2, centro = (arriba + abajo) / 2;
        camara.setViewOffset(w, h, 0, centro * h / 2, w, h);    // baja (o sube) la imagen para centrarla en el hueco libre
        camara.updateProjectionMatrix();
        if (movida) return;
        const t = THREE.MathUtils.clamp((camara.aspect - 1.15) / 0.8, 0, 1);
        const elev = THREE.MathUtils.degToRad(disposicion === 'dos' ? 54 : THREE.MathUtils.lerp(50, 36, t));
        const dir = new THREE.Vector3(0, Math.sin(elev), Math.cos(elev));
        const sinDesplazar = camara.view; camara.view = null; camara.updateProjectionMatrix();
        let lo = 4, hi = 260;
        for (let k = 0; k < 28; k++) {
            const d = (lo + hi) / 2;
            camara.position.copy(OBJETIVO).addScaledVector(dir, d); camara.lookAt(OBJETIVO); camara.updateMatrixWorld();
            let cabe = true;
            for (const p of caja) { pv.copy(p).project(camara); if (Math.abs(pv.x) > 0.94 || Math.abs(pv.y) > mitad || pv.z > 1) { cabe = false; break; } }
            if (cabe) hi = d; else lo = d;
        }
        camara.view = sinDesplazar; camara.updateProjectionMatrix();
        camara.position.copy(OBJETIVO).addScaledVector(dir, hi);
        controles.target.copy(OBJETIVO);
        controles.maxDistance = Math.max(90, hi * 1.5);
        controles.update();
    }
    const ro = new ResizeObserver(encuadrar); ro.observe(contenedor); encuadrar();

    // ------------------------------------------------------------------ estado que llega de los datos
    const ambiente = { luzDia: 1, lluvia: 0, viento: 0, redCaida: false, t: 0 };
    function actualizar(v) {
        const hf = v.hh + v.mm / 60;
        const t = (hf - 6.2) / 14.0;
        const elev = (t > 0 && t < 1) ? Math.sin(Math.PI * t) * THREE.MathUtils.degToRad(66) : -0.2;
        const phi = Math.PI * Math.min(Math.max(t, 0), 1);
        const dir = new THREE.Vector3(Math.cos(phi) * Math.cos(elev), Math.sin(elev), Math.sin(phi) * Math.cos(elev));
        sol.position.copy(controles.target).addScaledVector(dir, 70);
        sol.target.position.copy(controles.target);
        const rad = v.meteo.radiacion ?? (elev > 0 ? 400 : 0);
        const dia = elev > 0 ? Math.min(1, Math.sin(elev) / Math.sin(THREE.MathUtils.degToRad(22))) : 0;
        sol.intensity = elev > 0 ? 0.6 + 2.3 * Math.min(rad, 950) / 950 : 0;
        luna.intensity = 0.75 * (1 - dia);
        cielo.intensity = 0.6 + 0.75 * dia;
        cielo.color.copy(CIELO_LUZ_NOCHE).lerp(CIELO_LUZ_DIA, dia);          // de noche la luz se vuelve azulada
        cielo.groundColor.copy(SUELO_LUZ_NOCHE).lerp(SUELO_LUZ_DIA, dia);
        ambiente.luzDia = dia;
        ambiente.lluvia = Math.min(1, (v.meteo.lluvia || 0) * 0.45);
        ambiente.viento = Math.min(1, (v.meteo.viento || 0) / 45);
        const fondo = CIELO_NOCHE.clone().lerp(CIELO_DIA, dia);
        if (dia > 0 && dia < 0.55) fondo.lerp(CIELO_ALBA, 0.45 * (1 - Math.abs(dia - 0.27) / 0.28));
        fondo.lerp(CIELO_LLUVIA, ambiente.lluvia * 0.7 * Math.max(dia, 0.3));
        escena.background.copy(fondo); escena.fog.color.copy(fondo);
        ambiente.redCaida = !!v.redCaida;

        for (let n = 1; n <= 5; n++) {
            const S = sectores[n], e = v.sectores[n] || {};
            // se pinta el último dato válido mientras no esté caducado del todo (una fila suelta sin lectura no apaga el sector)
            const valida = e.cv !== null && e.cv !== undefined && !e.sondaCaida && !e.sinDatos;
            S.obj.suelo.copy(valida ? SUELO_SECO.clone().lerp(SUELO_MOJADO, Math.pow(Math.min(Math.max(e.hv / 100, 0), 1), 0.85)) : SUELO_SIN);
            S.obj.hoja.copy(valida ? HOJA[e.cv] : HOJA_SIN);
            S.obj.escalaY = valida ? [0.78, 0.9, 1, 1, 1][e.cv] : 0.92;
            S.obj.aro.set(valida ? COLOR_ESTADO[e.cv] : '#9AA19B');
            S.obj.charco = valida && e.cv === 4 ? 0.38 : 0;
            S.obj.gotas = e.l > 0 ? 1 : 0;
            S.obj.haz = e.alerta ? 1 : 0;
            if (e.alerta) S.hazMat.color.set(COLOR_NIVEL[e.alerta.nivel] || '#C2410C');
            if (e.pulso && !S.estado.pulso) S.ondaT = 0;
            S.estado = e;
            // etiqueta
            const d = S.div;
            d.querySelector('.etq-h').textContent = (e.hv === null || e.hv === undefined) ? '—' : `${num(e.hv, 0)} %`;
            const ed = d.querySelector('.etq-edad');                      // la edad del dato, solo si ya no es de este momento
            ed.hidden = !(valida && e.edad >= 20);
            ed.textContent = ed.hidden ? '' : `dato de hace ${e.edad} min`;
            const chip = d.querySelector('.etq-chip');
            if (e.sondaCaida) { chip.textContent = e.sondaCongelada ? 'Sonda congelada' : 'Sonda caída'; chip.style.background = '#5E6660'; chip.style.color = '#FCFBF7'; }
            else if (e.sinDatos || !valida) { chip.textContent = 'Sin datos'; chip.style.background = '#5E6660'; chip.style.color = '#FCFBF7'; }
            else { chip.textContent = ESTADOS[e.cv]; chip.style.background = COLOR_ESTADO[e.cv]; chip.style.color = TINTA_ESTADO[e.cv]; }
            d.classList.toggle('gris', !valida);
            const av = d.querySelector('.etq-aviso');
            const texto = e.alerta ? (TIPO[e.alerta.tipo] || e.alerta.tipo) : (e.pulso ? 'Sube sin riego apuntado' : (e.l > 0 ? `Regando · ${num(e.l)} L` : ''));
            av.hidden = !texto;
            av.querySelector('.etq-aviso-t').textContent = texto;
            av.querySelector('.etq-punto').style.background = e.alerta ? (COLOR_NIVEL[e.alerta.nivel] || '#C2410C') : '#2B6CB0';
            S.ledMat.emissive.set(e.sondaCaida || e.sinDatos ? '#d9480f' : '#2f9e44');
            S.ledMat.color.copy(S.ledMat.emissive);
        }
    }

    function elegir(n) {
        for (let k = 1; k <= 5; k++) { sectores[k].obj.sel = k === n ? 0.95 : 0; sectores[k].div.classList.toggle('activa', k === n); }
    }

    const tmp = new THREE.Color();
    function tick(dt, t) {
        controles.update();
        const a = Math.min(1, dt * 4);
        for (let n = 1; n <= 5; n++) {
            const S = sectores[n];
            S.tierraMat.color.lerp(S.obj.suelo, a);
            S.hojaMat.color.lerp(S.obj.hoja, a);
            S.aroMat.color.lerp(tmp.copy(S.obj.aro), a);
            S.aroMat.emissive.copy(S.aroMat.color).multiplyScalar(0.18 + 0.35 * (1 - ambiente.luzDia));
            S.charco.material.opacity += (S.obj.charco - S.charco.material.opacity) * a;
            S.selMat.opacity += (S.obj.sel - S.selMat.opacity) * a;
            S.plantas.scale.y += (S.obj.escalaY - S.plantas.scale.y) * a;
            const amp = 0.03 + 0.09 * ambiente.viento;
            for (const p of S.plantas.children) p.rotation.z = Math.sin(t * 1.9 + p.fase) * amp;
            // riego
            const gm = S.gotas.material;
            gm.opacity += (S.obj.gotas * 0.95 - gm.opacity) * Math.min(1, dt * 8);
            S.tuboMat.emissive.set(S.obj.gotas ? '#1d5fa8' : '#000000');
            if (gm.opacity > 0.02) {
                const pos = S.gotas.geometry.attributes.position;
                const base = n === 3 ? H + 0.47 : H - 0.02;
                for (let i = 0; i < pos.count; i++) {
                    const f = (t * 1.6 + S.gotFase[i]) % 1;
                    pos.setY(i, base + 4 * 0.32 * f * (1 - f));
                }
                pos.needsUpdate = true;
            }
            // aviso: haz que late
            const objetivo = S.obj.haz ? 0.22 + 0.16 * Math.sin(t * 5) : 0;
            S.hazMat.opacity += (objetivo - S.hazMat.opacity) * Math.min(1, dt * 6);
            S.hazMat.visible = S.hazMat.opacity > 0.01;
            // onda de «subida sin riego apuntado»
            S.ondaT += dt;
            const f = Math.min(S.ondaT / 1.4, 1);
            S.onda.scale.setScalar(1 + f * 6);
            S.ondaMat.opacity = f < 1 ? 0.85 * (1 - f) : 0;
            // LED de la sonda parpadea si falla
            if (S.estado.sondaCaida || S.estado.sinDatos) S.ledMat.emissiveIntensity = Math.sin(t * 8) > 0 ? 2 : 0.1;
            else S.ledMat.emissiveIntensity = 1.2;
        }
        // pasarela: parpadea en rojo si se cae la red
        ledRed.material.emissive.set(ambiente.redCaida ? '#d9480f' : '#2f9e44');
        ledRed.material.emissiveIntensity = ambiente.redCaida ? (Math.sin(t * 8) > 0 ? 2.2 : 0.1) : 1.4;
        // lluvia
        lluviaMat.opacity += (ambiente.lluvia * 0.8 - lluviaMat.opacity) * Math.min(1, dt * 3);
        if (lluviaMat.opacity > 0.01) {
            const p = lluviaGeo.attributes.position;
            for (let i = 0; i < NLL; i++) { let y = p.getY(i) - dt * 20; if (y < 0) y += 24; p.setY(i, y); }
            p.needsUpdate = true;
        }
        lluvia.visible = lluviaMat.opacity > 0.01;
        renderer.render(escena, camara);
        capa.render(escena, camara);
    }

    // Guarda la maqueta en glTF 2.0 binario (.glb): la jerarquía finca → sector → equipo, con el identificador
    // de cada equipo como nombre del nodo y sus tags MQTT en «extras». Es una foto del instante, no el gemelo.
    async function exportar() {
        const ocultos = [];
        for (let n = 1; n <= 5; n++) for (const o of sectores[n].adornos) if (o.visible) { o.visible = false; ocultos.push(o); }
        try {
            return await new GLTFExporter().parseAsync(finca, { binary: true, onlyVisible: true });
        } finally {
            for (const o of ocultos) o.visible = true;
        }
    }

    return { actualizar, elegir, tick, encuadrar, exportar, gl: renderer };
}
