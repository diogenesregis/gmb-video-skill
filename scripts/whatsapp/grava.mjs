// grava as telas do WhatsApp (chat.html) quadro a quadro, so quando a tela muda. uso: node src/whatsapp/grava.mjs cache/whatsapp.json [id] [--foto]
import { createRequire } from 'module'; import fs from 'fs'; import { execFileSync } from 'child_process'; import path from 'path'; import os from 'os';
const req = createRequire(os.homedir() + '/Developer/pw-captura/package.json'); const { chromium } = req('playwright');
const chats = JSON.parse(fs.readFileSync(process.argv[2])); const so = process.argv[3] && !process.argv[3].startsWith('--') ? process.argv[3] : null; const foto = process.argv.includes('--foto');
const FPS = 30000 / 1001, dir = path.dirname(new URL(import.meta.url).pathname); // usa o Chromium que ja esta no Mac (qualquer versao baixada pelo Playwright)
const base = os.homedir() + '/Library/Caches/ms-playwright'; const acha = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? acha(path.join(d, e.name)) : /^(chrome-)?headless[_-]shell$/.test(e.name) ? [path.join(d, e.name)] : []);
const exe = fs.readdirSync(base).filter(x => x.startsWith('chromium_headless_shell')).sort().reverse().flatMap(x => acha(path.join(base, x)))[0];
const nav = await chromium.launch({ executablePath: exe });
await Promise.all(chats.filter(c => !so || c.id === so).map(async c => {
  const p = await nav.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: foto ? 1 : 4 });
  await p.goto('file://' + decodeURI(dir) + '/chat.html'); await p.evaluate(x => monta(x), c);
  if (foto) { await p.evaluate(([x, t]) => quadro(x, t), [c, c.n / FPS]); await p.screenshot({ path: `verify/wpp_${c.id}.png` }); return; }
  const pasta = `cache/wpp_${c.id}`; fs.rmSync(pasta, { recursive: true, force: true }); fs.mkdirSync(pasta, { recursive: true });
  const ts = c.itens.map(i => i.t).filter(t => t != null); let ant = null, lista = '', q = 0;
  const chave = t => ts.map(a => Math.max(0, Math.min(1, (t - a) / .2)).toFixed(3)).join() + ts.some(a => t < a && t > a - (c.dig || .8));
  const grupos = []; for (let k = 0; k < c.n; k++) { const h = chave(k / FPS); if (h !== ant) { grupos.push([k, 1]); ant = h; } else grupos.at(-1)[1]++; }
  for (const [k, n] of grupos) { await p.evaluate(([x, t]) => quadro(x, t), [c, k / FPS]); const f = `${pasta}/${String(q++).padStart(4, '0')}.png`; await p.screenshot({ path: f }); for (let r = 0; r < n; r++) lista += `file '${path.resolve(f)}'\nduration ${(1 / FPS).toFixed(6)}\n`; }
  fs.writeFileSync(`${pasta}/lista.txt`, lista + `file '${path.resolve(`${pasta}/${String(q - 1).padStart(4, '0')}.png`)}'\n`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', `${pasta}/lista.txt`, '-vf', 'fps=30000/1001,scale=2160:3840,format=yuv420p', '-frames:v', String(c.n), '-c:v', 'libx264', '-crf', '10', '-preset', 'veryfast', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', `stock/wpp_${c.id}.mp4`]);
  console.log(c.id, c.n, 'quadros,', q, 'telas diferentes');
})); await nav.close();
