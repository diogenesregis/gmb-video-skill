# mede a PELE do rosto (luma, saturacao, RGB) em quadros de um video: acha o rosto (src/visao.py) e amostra testa/bochechas.
# uso: python src/pele.py VIDEO t1 t2 ...    (imprime a mediana de cada quadro e a media geral)
import sys, subprocess, numpy as np
sys.path.insert(0, 'src')
from visao import rostos
def quadro(src, t, w=540):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={w}:-2', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    h = len(raw) // (w * 3); return np.frombuffer(raw[:w * h * 3], np.uint8).reshape(h, w, 3)
def amostras(src, tempos):
    """[(t, quadro float (h,w,3), pixels da pele (n,3))] dos quadros em que achou rosto"""
    qs = [quadro(src, t) for t in tempos]; res = []
    for k, r in enumerate(rostos([q[:, :, ::-1] for q in qs])):
        if not r: continue
        q = qs[k].astype(np.float32) / 255; H, W = q.shape[:2]
        x, y, w = r; lado = w * W
        cx, cy = x * W, y * H - 0.02 * lado
        reg = q[int(cy - 0.22 * lado):int(cy + 0.12 * lado), int(cx - 0.28 * lado):int(cx + 0.28 * lado)].reshape(-1, 3)
        luma = reg @ np.array([0.2126, 0.7152, 0.0722])
        ok = (luma > np.percentile(luma, 25)) & (luma < np.percentile(luma, 97))   # so pele: sem sobrancelha/olho (escuro) nem brilho
        res.append((tempos[k], q, reg[ok]))
    return res
def mede(px):
    luma = px @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = px.max(1), px.min(1)
    return float(np.median(luma)), float(np.percentile(luma, 90)), float(((mx - mn) / np.maximum(mx, 1e-6)).mean()), px.mean(0)
def pele(src, tempos):
    return [(t,) + mede(px) for t, q, px in amostras(src, tempos)]
if __name__ == '__main__':
    src = sys.argv[1]; ts = [float(v) for v in sys.argv[2:]]
    R = pele(src, ts)
    for t, l, l90, s, rgb in R: print(f'  {t:7.2f}s  luma {l:.3f} (p90 {l90:.3f})  sat {s:.3f}  rgb {rgb.round(3)}  R/G {rgb[0]/rgb[1]:.3f} B/G {rgb[2]/rgb[1]:.3f}')
    if R:
        print(f'MEDIA luma {np.mean([r[1] for r in R]):.3f} p90 {np.mean([r[2] for r in R]):.3f} sat {np.mean([r[3] for r in R]):.3f} rgb {np.mean([r[4] for r in R], 0).round(3)}')
