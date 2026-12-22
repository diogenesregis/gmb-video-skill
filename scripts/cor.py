# estatisticas de cor de um trecho, pra comparar com a referencia. uso: python src/cor.py VIDEO ini fim
import sys, subprocess, numpy as np, json
def quadros(src, ini, fim, n=5, w=270):
    out = []
    for k in range(n):
        t = ini + (fim - ini) * (k + 0.5) / n
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={w}:-2', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        h = len(raw) // (w * 3)
        out.append(np.frombuffer(raw[:w * h * 3], np.uint8).reshape(h, w, 3))
    return out
def stats(ims):
    f = np.concatenate([im.reshape(-1, 3) for im in ims]).astype(np.float32) / 255
    luma = f @ np.array([0.2126, 0.7152, 0.0722])
    mx, mn = f.max(1), f.min(1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    # balanco nas sombras/meios/luzes: media de (R-B) e (G-(R+B)/2) por faixa de luma
    faixas = {}
    for nome, a, b in (('sombras', 0.0, 0.25), ('meios', 0.25, 0.65), ('luzes', 0.65, 1.01)):
        m = (luma >= a) & (luma < b)
        if m.sum() > 50:
            c = f[m].mean(0); faixas[nome] = [round(float(c[0] - c[2]), 3), round(float(c[1] - (c[0] + c[2]) / 2), 3)]
    return {'luma': [round(float(np.percentile(luma, p)), 3) for p in (2, 10, 50, 90, 98)], 'sat': round(float(sat.mean()), 3),
            'rgb': [round(float(x), 3) for x in f.mean(0)], 'RmenosB_Gverde': faixas}
if __name__ == '__main__':
    src, ini, fim = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    print(json.dumps(stats(quadros(src, ini, fim))))
