// Compila src/ en ../juego.js y monta ../index.html con las fuentes dentro
import {build} from 'esbuild';
import {readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const aqui = f => fileURLToPath(new URL(f, import.meta.url));
const fuente = f => readFileSync(aqui('fuentes/' + f)).toString('base64');
await build({entryPoints: [aqui('src/main.js')], bundle: true, minify: true, format: 'iife', outfile: aqui('../juego.js')});
writeFileSync(aqui('../index.html'), readFileSync(aqui('src/pagina.html'), 'utf8').replace('@@RM', fuente('rm.woff2')).replace('@@IT', fuente('it.woff2')));
console.log('Listo: juego.js e index.html');
