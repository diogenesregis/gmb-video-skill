# TODOS os planos do video: 1o quadro, meio e ultimo quadro de cada um (3 linhas), em folhas de 13 colunas. uso: python src/folha_planos.py video saida_base
# (o select do ffmpeg aceita no maximo ~100 termos: cada folha le os seus quadros, 3 leituras em paralelo; se faltar quadro, para com erro)
import sys, subprocess, numpy as np
sys.path.insert(0, 'src'); from PIL import Image, ImageDraw; from edl import PLANOS, f, FPS; import comum; from concurrent.futures import ThreadPoolExecutor
src, base = sys.argv[1], sys.argv[2]; w, h = 180, 320
T = [(p['id'].split('_', 1)[1], f(p['ini']), (f(p['ini']) + f(p['fim']) - 1) // 2, f(p['fim']) - 1) for p in PLANOS]
def folha(k):
    G = T[k:k + 13]; ns = sorted({n for t in G for n in t[1:]}); a = max(0, ns[0] - 60)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', f"trim=start_frame={a}:end_frame={ns[-1] + 1},select='" + '+'.join(f'eq(n\\,{n - a})' for n in ns) + f"',scale={w}:{h}", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    Q = np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w, 3)
    if len(Q) != len(ns): raise SystemExit(f'FALTOU QUADRO: {len(Q)} de {len(ns)} {r.stderr[-300:]}')
    Q = dict(zip(ns, Q)); S = Image.new('RGB', (w * 13, h * 3 + 18)); d = ImageDraw.Draw(S)
    for c, t in enumerate(G):
        d.text((c * w + 3, 3), f'{t[0]} {t[1] / FPS:.1f}', fill=(255, 220, 0))
        for r_, n in enumerate(t[1:]): S.paste(Image.fromarray(Q[n]), (c * w, 18 + r_ * h))
    S.save(f'{base}_{k // 13 + 1}.jpg', quality=86); return len(ns)
with ThreadPoolExecutor(3) as ex: print(len(T), 'planos,', sum(ex.map(folha, range(0, len(T), 13))), 'quadros')
