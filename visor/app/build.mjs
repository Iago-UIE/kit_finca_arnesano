// Construye el visor:
//   ../gemelo_3d.html            → un solo fichero con todo dentro (código, estilo, la grabación de agosto y la finca simulada): kit-finca/visor/
//   dist/kit/gemelo_3d.html      → copia del anterior
//   dist/artefacto/index.html    → la misma página, con visor.js y datos_visor.json al lado (para publicarla)
import { build } from 'esbuild';
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const DATOS = process.env.DATOS_VISOR || join(AQUI, '..', 'herramientas', 'datos_visor.json');
const DATOS_SIM = process.env.DATOS_VISOR_SIM || join(AQUI, '..', 'herramientas', 'datos_visor_simulada.json');   // finca simulada con riego automático

const r = await build({
    entryPoints: [join(AQUI, 'src', 'main.js')], bundle: true, minify: true, format: 'iife',
    target: ['es2020'], write: false, legalComments: 'none', charset: 'utf8',
});
const js = r.outputFiles[0].text;
const css = readFileSync(join(AQUI, 'src', 'estilo.css'), 'utf8');
const plantilla = readFileSync(join(AQUI, 'src', 'plantilla.html'), 'utf8');
const datos = readFileSync(DATOS, 'utf8');
JSON.parse(datos);   // que no viaje un JSON roto
const datosSim = readFileSync(DATOS_SIM, 'utf8');
if (JSON.parse(datosSim).origen !== 'simulacion') throw new Error('datos_visor_simulada.json no viene marcado como simulación');

// sustituciones con función: así un «$» dentro del código no se interpreta como patrón
const conEstilo = plantilla.replace('/*ESTILO*/', () => css);
const scriptSeguro = s => s.replace(/<\/script/gi, '<\\/script');

mkdirSync(join(AQUI, 'dist', 'kit'), { recursive: true });
mkdirSync(join(AQUI, 'dist', 'artefacto'), { recursive: true });

const kit = conEstilo
    .replace('<!--DATOS-->', () => `<script id="datos" type="application/json">${datos.replace(/</g, '\\u003c')}</script>\n`
        + `<script id="datos-sim" type="application/json">${datosSim.replace(/</g, '\\u003c')}</script>`)
    .replace('/*VISOR*/', () => scriptSeguro(js));
writeFileSync(join(AQUI, 'dist', 'kit', 'gemelo_3d.html'), kit);
writeFileSync(join(AQUI, '..', 'gemelo_3d.html'), kit);          // dentro del kit: visor/gemelo_3d.html

const artefacto = conEstilo
    .replace('<!--DATOS-->', () => '')
    .replace('<script>\n/*VISOR*/\n</script>', () => '<script src="visor.js"></script>');
writeFileSync(join(AQUI, 'dist', 'artefacto', 'index.html'), artefacto);
writeFileSync(join(AQUI, 'dist', 'artefacto', 'visor.js'), js);
copyFileSync(DATOS, join(AQUI, 'dist', 'artefacto', 'datos_visor.json'));
copyFileSync(DATOS_SIM, join(AQUI, 'dist', 'artefacto', 'datos_visor_simulada.json'));

const kb = n => `${(n / 1024).toFixed(0)} KB`;
console.log(`visor.js ${kb(js.length)} · gemelo_3d.html ${kb(Buffer.byteLength(kit))} · datos ${kb(datos.length)} · simulación ${kb(datosSim.length)}`);
