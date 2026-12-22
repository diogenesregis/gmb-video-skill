# conferencia de "tela tremendo": mede, plano a plano do video final, quanto o FUNDO anda de um quadro pro outro
# (faixa de cima do quadro; 3 pedacos e a mediana entre eles: um braco que passa mexe um pedaco so, tremor mexe os tres).
# Com zoom suave o passo e fracionario e constante. Degrau de 1-3 px a cada poucos quadros = tremedeira.
# (correlacao de fase acha bem o degrau; pra medir desvio lento de camera use planos.rastreia_fundo.)
# uso: python src/tremor.py cache/final/render.mp4
import sys, subprocess
sys.path.insert(0, 'src')
import numpy as np, cv2, comum
from edl import PLANOS, f
src = sys.argv[1]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', 'crop=1080:400:0:60,scale=540:200,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
Q = np.frombuffer(raw, np.uint8).reshape(-1, 200, 540); parte = lambda i, a: np.ascontiguousarray(Q[i][:, a:a + 180], np.float32)
pior, ruins = 0, []
for p in PLANOS:
    if p['tipo'] != 'raw' or p.get('abertura'): continue      # na abertura de suspense a camera fecha de proposito
    i0, i1 = f(p['ini']) + 1, min(f(p['fim']) - 1, len(Q) - 1)
    d = np.array([np.median([cv2.phaseCorrelate(parte(i, a), parte(i + 1, a))[0] for a in (0, 180, 360)], 0)
                  for i in range(i0, i1 - 1)]) * 2   # x2: medido em meia resolucao
    if not len(d): continue
    salto = float(np.abs(d).max()); degraus = int((np.abs(d).max(1) > 0.8).sum())
    pior = max(pior, salto)
    if degraus > 2: ruins.append(p['id'])
    print(f"{p['id']:26s} {len(d):3d} quadros | maior salto {salto:4.2f} px | quadros com degrau (>0,8 px): {degraus}{'   <<< TREME' if degraus > 2 else ''}")
print('maior salto do fundo no video:', round(pior, 2), 'px |', ('planos tremendo: ' + ', '.join(ruins)) if ruins else 'nenhum plano tremendo')
