# posicao do rosto ao longo do take (o recorte precisa saber onde ele esta).
# Amostra a cada 0,2 s em 540x960, acha o rosto (src/visao.py: Vision no Mac, YuNet no Windows), fica com o maior, suaviza e preenche buracos.
# Grava transcripts/rosto_<take>.json = [[t, x, y, largura], ...] normalizados (0-1) no quadro vertical.
# uso: python src/rosto.py trechos/T0001_0_40.mov [ini fim]
import sys, os, json, subprocess
sys.path.insert(0, 'src')
import numpy as np
from visao import rostos
src = sys.argv[1]
ini = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
fim = float(sys.argv[3]) if len(sys.argv) > 3 else None
W, H, PASSO = 540, 960, 0.2
cmd = ['ffmpeg', '-v', 'error', '-ss', f'{ini:.3f}', '-i', src]
if fim: cmd += ['-t', f'{fim - ini:.3f}']
cmd += ['-vf', f'fps={1 / PASSO},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
Q = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.uint8).reshape(-1, H, W)
achados = rostos(list(Q))
# suaviza (mediana de 5) e preenche buracos por interpolacao
arr = np.array([[ini + k * PASSO] + (list(p) if p else [np.nan] * 3) for k, p in enumerate(achados)], float)
for c in (1, 2, 3):
    v = arr[:, c]; ok = ~np.isnan(v)
    if ok.sum() >= 2: v[~ok] = np.interp(arr[~ok, 0], arr[ok, 0], v[ok])
    arr[:, c] = np.array([np.nanmedian(v[max(0, i - 2):i + 3]) for i in range(len(v))])
nome = os.path.basename(src).split('_')[0]
os.makedirs('transcripts', exist_ok=True); out = f'transcripts/rosto_{nome}.json'
json.dump([[round(float(a), 2), round(float(b), 4), round(float(c), 4), round(float(d), 4)] for a, b, c, d in arr], open(out, 'w', encoding='utf-8'))
print(out, len(arr), 'amostras,', sum(p is not None for p in achados), 'com rosto detectado;', 'x de %.2f a %.2f, y de %.2f a %.2f, largura %.3f' % (np.nanmin(arr[:, 1]), np.nanmax(arr[:, 1]), np.nanmin(arr[:, 2]), np.nanmax(arr[:, 2]), np.nanmedian(arr[:, 3])))
