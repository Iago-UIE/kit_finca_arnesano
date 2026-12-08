// Nombres, colores y formato (es-ES). Las horas son las de la finca, tal como vienen en los datos.
export const SECTORES = [1, 2, 3, 4, 5];
export const CULTIVO = { 1: 'Tomate en suelo', 2: 'Tomate en suelo', 3: 'Tomate en maceta', 4: 'Calabacín', 5: 'Arándano' };
export const ESTADOS = ['Peligro', 'Estrés', 'Óptimo', 'Exceso', 'Saturación'];
export const COLOR_ESTADO = ['#A4501B', '#D9925F', '#5E9E6E', '#8DB6E6', '#2B6CB0'];
export const TINTA_ESTADO = ['#FCFBF7', '#15211B', '#15211B', '#15211B', '#FCFBF7'];

export const TIPO = {
    regar: 'Regar', peligro: 'Bajo el punto de marchitez', riego_sin_efecto: 'Riego sin efecto',
    sonda_caida: 'Sonda caída', sonda_recuperada: 'La sonda vuelve a medir', sonda_congelada: 'Sonda congelada',
    sin_datos: 'Sin datos', datos_recuperados: 'Vuelven los datos', red_caida: 'Red caída', red_recuperada: 'Vuelve la red',
    gemelo_sube: 'Sube más de lo esperado', gemelo_baja: 'Baja más de lo esperado',
    gemelo_sube_1h: 'Subida brusca en 1 h', gemelo_baja_1h: 'Bajada brusca en 1 h',
};
export const NIVEL = { alarma: 'Alarma', aviso: 'Aviso', decision: 'Decisión', info: 'Info' };
export const COLOR_NIVEL = { alarma: '#C2410C', aviso: '#D9925F', decision: '#2B6CB0', info: '#7D877F' };

export const NOTA = {
    1: 'Sin riego desde julio: la humedad casi no cambia y ningún modelo mejora a «igual que ahora».',
    2: 'Sin riego desde julio: la humedad casi no cambia y ningún modelo mejora a «igual que ahora».',
    3: 'Sonda rota: marca 0 % todo el tiempo. Por eso no tiene gemelo; solo la vigilan las reglas.',
    4: 'El único sector cuyo riego registrado explica la humedad: el gemelo sabe cuánto sube con cada litro.',
    5: 'Recibe riegos por pulsos que no están en el registro de riego: el gemelo los ve como subidas sin causa.',
};

// Las mismas notas para la finca simulada con riego automático (python/finca_simulada.py): no son datos de la finca
export const NOTA_SIM = {
    1: 'Simulación. La válvula se abre cuando la sonda lleva 30 min por debajo del 40 % y se cierra al 55 %. Parte del 24 % real del 25 de julio.',
    2: 'Simulación. La válvula se abre cuando la sonda lleva 30 min por debajo del 40 % y se cierra al 55 %. Parte del 20 % real del 25 de julio.',
    3: 'Simulación. Aquí la sonda funciona. La maceta tiene poco sustrato: se seca en menos de un día y se riega a diario.',
    4: 'Simulación. Riega por debajo del 80 % y para al 87,5 %. Gasta unos 60 L al día, como la finca real en agosto.',
    5: 'Simulación. Riega al entrar en estrés (70 %), no al 50 % del dataset. Es el único sector al que le llega la lluvia.',
};
export const ROTULO_SIM = 'Simulación · riego automático ficticio. No son datos de la finca.';

const nf = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 });
const nf0 = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0 });
const nf2 = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const num = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v)) ? '—' : (d === 0 ? nf0 : d === 2 ? nf2 : nf).format(v).replace('-', '−');

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const DIAS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
export function partes(ts) {
    const [f, h = '00:00:00'] = String(ts).split(' ');
    const [y, m, d] = f.split('-').map(Number);
    const [hh, mm] = h.split(':').map(Number);
    return { y, m, d, hh, mm };
}
export const hora = ts => String(ts).slice(11, 16);
export function fecha(ts) {
    const p = partes(ts);
    const dow = new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay();
    return `${DIAS[dow]}, ${p.d} de ${MESES[p.m - 1]} de ${p.y}`;
}
export const fechaCorta = ts => { const p = partes(ts); return `${p.d} ${MESES[p.m - 1]}`; };

export function horasTexto(hh) {
    if (hh === null || hh === undefined) return '—';
    if (hh < 0) return 'más de 72 h';
    if (hh < 0.5) return 'ya';
    return `≈ ${num(hh, 0)} h`;
}
export const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
