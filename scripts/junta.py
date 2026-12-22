# junta os pedacos de um trecho num audio so (1x), com fusao de 8 ms em cada emenda SEM encurtar (cada lado empresta 4 ms do bruto).
import subprocess, numpy as np
SR = 48000; _c = {}
def bruto(src):
    if src not in _c:
        _c[src] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-map', '0:a:0', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).reshape(-1, 2)
    return _c[src]
def trecho(pecas, xf=0.008):
    h = int(xf / 2 * SR); out = None
    for k, pc in enumerate(pecas):
        x = bruto(pc['src']); a, b = int(round(pc['a'] * SR)), int(round(pc['b'] * SR))
        s = x[a - (h if k else 0):b + (h if k < len(pecas) - 1 else 0)].copy()
        if out is None: out = s; continue
        n = 2 * h; r = np.linspace(0, np.pi / 2, n, dtype=np.float32)[:, None]
        out[-n:] = out[-n:] * np.cos(r) + s[:n] * np.sin(r); out = np.concatenate([out, s[n:]])
    return out
