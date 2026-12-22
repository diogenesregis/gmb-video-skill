# o que os scripts de fala repetem: normalizar palavra, envelope de som, silencio de verdade e o texto esperado de cada trecho.
import os, re, subprocess, unicodedata
import numpy as np
NUM = {'1': 'um', '2': 'dois', '3': 'tres', '1000': 'mil'}
def norm(w):
    w = re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if unicodedata.category(c) != 'Mn')); return NUM.get(w, w)
def envelope(src):
    """energia do som em dB, uma medida a cada 10 ms (canais juntos). Fica guardada em cache/"""
    arq = f"cache/env10ms_{os.path.basename(src).rsplit('.', 1)[0]}.npy"
    if os.path.exists(arq) and os.path.getmtime(arq) > os.path.getmtime(src): return np.load(arq)
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    e = db(x); os.makedirs('cache', exist_ok=True); np.save(arq, e); return e
def db(x, sr=48000):
    n = sr // 100; return 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
def pisos(src):
    """(abaixo disso e silencio, o pico de um pedaco tem que passar disso pra ser palavra), medidos na propria gravacao.
    edl.SILENCIO = {take: (dB, dB)} troca na mao se a sala for barulhenta"""
    import edl
    tk = next((k for k, v in getattr(edl, 'TAKES', {}).items() if v == src), None); fixo = getattr(edl, 'SILENCIO', {}).get(tk)
    if fixo: return fixo
    p8, p95 = np.percentile(envelope(src), (8, 95)); return max(p8 + 11, p95 - 45), p95 - 24
def vel(p):
    import edl
    return p.get('vel', edl.VEL)
def janela(tid):
    """(inicio, fim) do trecho na saida, em segundos"""
    import edl
    ps = [p for p in edl.PECAS if p['trecho'] == tid]; return ps[0]['T'], ps[-1]['T'] + (ps[-1]['b'] - ps[-1]['a']) / vel(ps[-1])
def texto(tid, tudo=True):
    """palavras do trecho: do texto revisado (edl.TEXTO), se houver; senao das palavras da legenda. tudo=False tira as marcadas com ~"""
    import edl
    if tid in getattr(edl, 'TEXTO', {}): ws = edl.TEXTO[tid].split(); return [w.lstrip('~') for w in ws if tudo or not w.startswith('~')]
    a, b = janela(tid); return [w[2] for w in edl.PALAVRAS if a - 0.05 <= w[0] < b]
