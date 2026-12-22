# revisao obrigatoria antes de entregar: emendas, fluidez (quadro repetido), varredura, cartelas, audio e legenda x re-transcricao
# uso: python src/revisa.py cache/final/render_v1.mp4   (depois: python src/retranscreve.py cache/final/render_v1.mp4)
import sys
sys.path.insert(0, 'src')
import os, subprocess, json
from comum import fonte_qa, TXT
import numpy as np
from PIL import Image, ImageDraw
from edl import PLANOS, LETREIROS, LEGENDAS, FPS, f, FIM, VERSAO
src = sys.argv[1]
w, h = 270, 480
pares = [(f(p['ini']), PLANOS[k - 1]['id'], p['id']) for k, p in enumerate(PLANOS) if k > 0]; ts = np.arange(0.5, FIM, 2.0)
quero = {q - 1 for q, _, _ in pares} | {q for q, _, _ in pares} | {f(t) for t in ts}      # so esses quadros ficam na memoria
pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=10 ** 7)
Q, g, N = {}, [], 0
while True:
    x = pr.stdout.read(w * h * 3)
    if len(x) < w * h * 3: break
    x = np.frombuffer(x, np.uint8).reshape(h, w, 3); g.append(x[::4, ::4].mean(2).astype(np.float32)); ult = x
    if N in quero: Q[N] = x
    N += 1
pr.wait(); quadro = lambda n: Image.fromarray(Q.get(n, ult))
fnt = fonte_qa(15)
print(f'{VERSAO}: {N} quadros ({N / FPS:.2f} s), esperado {f(FIM)}')
# 1) emendas: ultimo quadro que sai | primeiro que entra
S = Image.new('RGB', (w * 4, (h + 22) * ((len(pares) + 1) // 2)))
for k, (q, a, b) in enumerate(pares):
    x, y = (k % 2) * 2 * w, (k // 2) * (h + 22)
    S.paste(quadro(q - 1), (x, y + 22)); S.paste(quadro(q), (x + w, y + 22))
    ImageDraw.Draw(S).text((x + 3, y + 3), f'{q / FPS:.2f}s  {a[3:]} | {b[3:]}', font=fnt, fill=(255, 220, 0))
S.save(f'verify/emendas_{VERSAO}.jpg', quality=82)
# 2) fluidez: quadro igual ao anterior dentro do mesmo plano
d = np.array([np.abs(b - a).mean() for a, b in zip(g, g[1:])])
for p in PLANOS:
    i0, i1 = f(p['ini']), f(p['fim'])
    dd = d[i0:i1 - 1]
    rep = int((dd < 0.15).sum())
    print(f"  {p['id']:<24} quadros {i1 - i0:4d}  repetidos {rep:3d}  mov. medio {dd.mean():5.2f}{'   <<< CONFERIR' if rep > 1 and not p.get('foto') else ''}")
# 3) varredura a cada 2 s
V = Image.new('RGB', (w * 6, (h + 22) * ((len(ts) + 5) // 6)))
for k, t in enumerate(ts):
    x, y = (k % 6) * w, (k // 6) * (h + 22)
    V.paste(quadro(f(t)), (x, y + 22)); ImageDraw.Draw(V).text((x + 3, y + 3), f'{t:.1f}s', font=fnt, fill=(255, 220, 0))
V.save(f'verify/varredura_{VERSAO}.jpg', quality=80)
# 4) cartelas (letreiro com 3+ palavras): tempo de leitura 1,6 s + 0,22 s/palavra, entre 3 e 4,2 s
for it in LETREIROS:
    pal = sum(len(l) for l in it[3])
    if pal >= 3:
        precisa = min(max(1.6 + 0.22 * pal, 3.0), 4.2)
        print(f"  cartela {it[0]:5.2f}-{it[1]:5.2f} ({it[1] - it[0]:.2f} s, {pal} palavras, pede {precisa:.2f} s){'  <<< CURTA' if it[1] - it[0] < precisa - 0.25 else ''}  {' / '.join(' '.join(w for w, _ in l) for l in it[3])}")
# 5) audio do arquivo final
m = subprocess.run(['ffmpeg', '-v', 'info', '-i', src, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, **TXT).stderr
print('  audio final:', ' '.join(l.strip() for l in m.splitlines() if l.strip().startswith(('I:', 'Peak:'))))
# 6) legenda pra conferir contra a re-transcricao (src/retranscreve.py, que confere a fala)
json.dump([l[:3] for l in LEGENDAS], open(f'verify/legendas_{VERSAO}.json', 'w', encoding='utf-8'), ensure_ascii=False)
