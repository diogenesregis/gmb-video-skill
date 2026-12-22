# silaba repetida em seguida (gagueira de verdade: "de de"): compara o som de cada pedaco de 0,12-0,30 s com o que vem logo depois.
# lista os pares mais parecidos pra conferir no espectrograma. uso: python src/silaba_dupla.py
import sys, subprocess, numpy as np
sys.path.insert(0, 'src')
import edl
from scipy.fft import dct
from fala import vel
sr, hop = 16000, 160
def audio(src): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-map', '0:a:0', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
def mfcc(x, n=400, nm=40):
    """timbre a cada 10 ms (12 coeficientes) e o volume em dB"""
    q = np.lib.stride_tricks.sliding_window_view(np.pad(x, n // 2), n)[::hop]; P = np.abs(np.fft.rfft(q * np.hanning(n + 1)[:-1], axis=1)) ** 2
    mel = lambda f: 2595 * np.log10(1 + f / 700); c = 700 * (10 ** (np.linspace(0, mel(sr / 2), nm + 2) / 2595) - 1); f = np.arange(n // 2 + 1) * sr / n
    B = np.maximum(0, np.minimum((f - c[:-2, None]) / (c[1:-1] - c[:-2])[:, None], (c[2:, None] - f) / (c[2:] - c[1:-1])[:, None]))
    L = 10 * np.log10(np.maximum(P @ B.T, 1e-10)); L = np.maximum(L, L.max() - 80); return dct(L, axis=1, norm='ortho')[:, 1:13].T, 20 * np.log10(np.sqrt((q ** 2).mean(1)) + 1e-6)
res = []
for tk, src in getattr(edl, 'TAKES', {None: edl.RAW}).items():
    x = audio(src); m, db = mfcc(x); m = (m - m.mean(1, keepdims=True)) / m.std(1, keepdims=True); voz = db > np.percentile(db, 95) - 24
    for pc in edl.PECAS:
        if pc.get('take') != tk: continue
        i0, i1 = int(pc['a'] * 100), int(pc['b'] * 100)
        for L in (12, 16, 20, 26):
            for i in range(i0, i1 - 2 * L - 14, 2):
                if voz[i:i + L].mean() < 0.55: continue
                A = m[:, i:i + L]
                for gap in range(0, 14, 2):
                    j = i + L + gap; B = m[:, j:j + L]
                    if voz[j:j + L].mean() < 0.55: continue
                    s = float((A * B).sum() / (np.linalg.norm(A) * np.linalg.norm(B) + 1e-9))
                    res.append((s, pc['id'], i / 100, (i + L) / 100, j / 100, (j + L) / 100))
res.sort(reverse=True); vistos = []
for r in res:
    if any(r[1] == v[1] and abs(r[2] - v[2]) < 0.35 for v in vistos): continue
    vistos.append(r)
    if len(vistos) >= 22: break
for s, pid, a, b, c, d in vistos:
    pc = [p for p in edl.PECAS if p['id'] == pid][0]
    perto = ' '.join(w for x, y, w, q in edl.PALAVRAS if pc['T'] + (a - pc['a']) / vel(pc) - 0.45 <= x <= pc['T'] + (d - pc['a']) / vel(pc) + 0.1)
    print(f'{s:.2f} {pid} {a:7.2f}-{b:7.2f} ~ {c:7.2f}-{d:7.2f}  perto de: {perto}')
