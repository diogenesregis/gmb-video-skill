# folha rapida: um unico passe do ffmpeg, quadros nos tempos pedidos. uso: python src/folha.py video saida.jpg colunas t1 t2 ...
import sys, subprocess, numpy as np
sys.path.insert(0, 'src'); import comum
from PIL import Image, ImageDraw
src, out, col = sys.argv[1], sys.argv[2], int(sys.argv[3]); ts = [float(x) for x in sys.argv[4:]]; F = 30000 / 1001
ns = [int(round(t * F)) for t in ts]; w, h = 270, 480
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', "select='" + '+'.join(f'eq(n\\,{n})' for n in sorted(set(ns))) + f"',scale={w}:{h}", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
Q = dict(zip(sorted(set(ns)), np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)))
S = Image.new('RGB', (w * col, (h + 18) * ((len(ns) + col - 1) // col)))
for i, (t, n) in enumerate(zip(ts, ns)):
    if n in Q: S.paste(Image.fromarray(Q[n]), ((i % col) * w, (i // col) * (h + 18) + 18)); ImageDraw.Draw(S).text(((i % col) * w + 3, (i // col) * (h + 18) + 3), f'{t:.2f}s', fill=(255, 220, 0))
S.save(out, quality=86)
