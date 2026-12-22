# envelope de energia (dB, janelas de 20 ms) em volta de uma fala, para achar vales de corte
# uso: python src/energia.py trechos/<take>.mov ini fim
import sys, subprocess, numpy as np
sys.path.insert(0, 'src'); import comum
def env(src, a, b, sr=16000):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', src, '-t', f'{b - a:.3f}', '-map', '0:a:0', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32); w = int(0.02 * sr)
    n = len(x) // w
    return [20 * np.log10(np.sqrt(np.mean(x[i * w:(i + 1) * w] ** 2)) + 1e-9) for i in range(n)]
src, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
e = env(src, a, b)
piso = np.percentile(e, 10)
print(f'{src} {a}-{b} piso {piso:.0f} dB')
linha = ''
for i, v in enumerate(e):
    t = a + i * 0.02
    if i % 50 == 0: linha += f"\n{t:7.2f} "
    linha += ('#' if v > piso + 24 else '+' if v > piso + 14 else '.' if v > piso + 6 else ' ')
print(linha)
