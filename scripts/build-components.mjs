import { build } from 'esbuild';
import { readFile,writeFile } from 'node:fs/promises';
await build({entryPoints:['components/maker-field.tsx'],outfile:'assets/js/eva-hex-field.js',bundle:true,minify:true,format:'iife',jsx:'automatic',define:{'process.env.NODE_ENV':'"production"'},legalComments:'linked'});
const source=await readFile('components/evangelion/styles/upstream-base.css','utf8');
const start=source.indexOf('/* 04 · Badge */'),end=source.indexOf('/* 07 · Checkbox');
await writeFile('assets/css/eva-components.css','/* Published EVA-UI badge, button and card styles. Soham Waychal — https://www.ff.bio/ui/evangelion */\n'+source.slice(start,end));
