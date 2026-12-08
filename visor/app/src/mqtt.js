// Cliente MQTT 3.1.1 mínimo sobre WebSocket (solo suscribirse y recibir; QoS 0).
// Mosquitto del kit escucha WebSockets en el puerto 9001 (mosquitto.conf: listener 9001 / protocol websockets).
const enc = new TextEncoder();
const dec = new TextDecoder();
const cadena = s => { const b = enc.encode(s); return [b.length >> 8, b.length & 255, ...b]; };
const longitud = n => { const o = []; do { let d = n % 128; n = Math.floor(n / 128); if (n > 0) d |= 128; o.push(d); } while (n > 0); return o; };
const paquete = (cab, cuerpo) => new Uint8Array([cab, ...longitud(cuerpo.length), ...cuerpo]);

export function conectarMQTT(url, filtro, { alMensaje, alEstado }) {
    let ws;
    try { ws = new WebSocket(url, ['mqtt']); } catch (e) { alEstado('error', String(e.message || e)); return { cerrar() {} }; }
    ws.binaryType = 'arraybuffer';
    let buf = new Uint8Array(0);
    let latido = null;
    const enviar = b => { if (ws.readyState === 1) ws.send(b); };

    ws.onopen = () => {
        alEstado('conectando');
        const id = 'visor-' + Math.random().toString(16).slice(2, 10);
        enviar(paquete(0x10, [...cadena('MQTT'), 4, 2, 0, 60, ...cadena(id)]));   // CONNECT, sesión limpia, keepalive 60 s
    };
    ws.onmessage = ev => {
        const nuevo = new Uint8Array(ev.data);
        const junto = new Uint8Array(buf.length + nuevo.length);
        junto.set(buf); junto.set(nuevo, buf.length);
        buf = junto;
        for (;;) {
            if (buf.length < 2) break;
            let mult = 1, resto = 0, i = 1, b;
            do { if (i >= buf.length) return; b = buf[i++]; resto += (b & 127) * mult; mult *= 128; } while ((b & 128) && i < 5);
            if (buf.length < i + resto) break;
            const tipo = buf[0] >> 4, flags = buf[0] & 15;
            const cuerpo = buf.subarray(i, i + resto);
            if (tipo === 2) {                                   // CONNACK
                if (cuerpo[1] === 0) {
                    enviar(paquete(0x82, [0, 1, ...cadena(filtro), 0]));   // SUBSCRIBE con QoS 0
                    latido = setInterval(() => enviar(new Uint8Array([0xC0, 0])), 30000);
                    alEstado('conectado');
                } else alEstado('error', `el broker rechaza la conexión (código ${cuerpo[1]})`);
            } else if (tipo === 3) {                            // PUBLISH
                const qos = (flags >> 1) & 3;
                const lt = (cuerpo[0] << 8) | cuerpo[1];
                const topic = dec.decode(cuerpo.subarray(2, 2 + lt));
                const ini = 2 + lt + (qos > 0 ? 2 : 0);
                alMensaje(topic, dec.decode(cuerpo.subarray(ini)));
            }
            buf = buf.slice(i + resto);
        }
    };
    ws.onerror = () => alEstado('error', `no se puede conectar con ${url}`);
    ws.onclose = () => { clearInterval(latido); alEstado('desconectado'); };
    return {
        cerrar() { clearInterval(latido); try { enviar(new Uint8Array([0xE0, 0])); ws.close(); } catch { /* ya cerrado */ } },
    };
}
