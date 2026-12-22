# ABERTURA DE SUSPENSE: a cada batida a camera FECHA no rosto e uma luz do escritorio APAGA; no fim da frase apaga tudo (escuro + silencio);
# entao a luz VOLTA, a camera abre de uma vez e o video segue normal ("compressao" -> "descompressao").
#   plano 'tensao' (edl: abertura='tensao'): zoom por etapas + mascara da pessoa (src/visao.py) + luz por regiao;
#   plano 'alivio' (edl: abertura='alivio'): entra fechado e abre em ~10 quadros, com a luz acendendo.
# Tudo em subpixel (warpAffine), com borrao radial de verdade nos quadros rapidos (muitos zooms somados ao mesmo tempo).
# Sai em planos/<id>_cru.mov JA com a cor do take (LUT); por isso os dois planos levam sem_cor=True. Mudou a cor do take (COR_PELE)? Rode
# python src/cor_planos.py takes  e refaca estes dois planos.
# uso: python src/abertura.py tensao|alivio [--folha arq.jpg n1 n2 ...]   (com --folha so desenha esses quadros)
import sys, os, json, glob, hashlib, subprocess, math, numpy as np, cv2
sys.path.insert(0, 'src')
from concurrent.futures import ThreadPoolExecutor
from edl import PLANOS, TAKES, ABERTURA as AB, FPS, f, rosto
from comum import grava_img
import visao
cv2.setNumThreads(1)
FR = '30000/1001'; W, H, SW, SH = 1080, 1920, 2160, 3840
def plano(q): return [p for p in PLANOS if p.get('abertura') == q][0]
def take(p): return next(k for k, v in TAKES.items() if v == p['src'])
def lut(p):
    arq = f'luts/RAW_{take(p)}.cube'
    if not os.path.exists(arq): subprocess.run([sys.executable, 'src/cor_planos.py', 'takes'], check=True)      # a cor do take sai do proprio bruto
    return arq
TETO, MESA = AB.get('faixas', ((0.150, 0.205), (0.70, 0.78)))      # onde acaba o teto e onde comeca a mesa (fracao da altura do bruto, com a passagem suave)
def _larg():
    """largura do rosto dele (fracao da largura do bruto), medida pelo src/rosto.py: o tamanho da ultima luz, a que fica no rosto"""
    p = plano('tensao'); R = json.load(open(f"transcripts/rosto_{os.path.basename(p['src']).split('_')[0]}.json", encoding='utf-8'))
    return float(np.median([r[3] for r in R if p['t0'] <= r[0] <= p['t0'] + (p['fim'] - p['ini']) * p.get('vel', 1.0)] or [r[3] for r in R]))
LARG = AB.get('largura_rosto') or _larg()
def sm(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
# ---------------- leitura (com a cor do take) e escrita
def quadros(p, n):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f"{p['t0']:.3f}", '-i', p['src'], '-vf', f"setpts=(PTS-STARTPTS)/{p.get('vel', 1.0)},fps={FR},lut3d={lut(p)}:interp=tetrahedral,format=bgr24",
           '-frames:v', str(n), '-an', '-f', 'rawvideo', '-']
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=10 ** 8)
    for k in range(n):
        b = pr.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: break
        yield k, np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
    pr.stdout.close(); pr.wait()
def escreve(out):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', FR, '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p',
        '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '8', '-r', FR, '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)
# ---------------- camera
def anda(p, n):
    """o tripe assentando (ou esbarrado): quanto o FUNDO andou em cada quadro, em fracao do bruto, alisado; o recorte acompanha"""
    from planos import rastreia_fundo; from scipy.ndimage import gaussian_filter1d
    d, w = rastreia_fundo(p['src'], p['t0'], pre=[f"setpts=(PTS-STARTPTS)/{p.get('vel', 1.0)}", f'fps={FR}'], quadros=n)
    if len(d) < 3: return np.zeros((n, 2))
    d = np.vstack([d, np.repeat(d[-1:], max(0, n - len(d)), 0)])[:n] * (w / 1080); return gaussian_filter1d(d, 3, axis=0, mode='nearest') / np.array([SW, SH])
def mascara(p, n):
    """mascara da pessoa nos n quadros do suspense. O nome leva a assinatura do trecho e da cor: mudou um, refaz"""
    m = f"cache/abre_masc_{hashlib.sha1(repr((p['src'], round(p['t0'], 4), n, p.get('vel', 1.0), visao.motor())).encode() + open(lut(p), 'rb').read()).hexdigest()[:10]}.raw"
    if os.path.exists(m) and os.path.getsize(m) >= n * W * H: return m
    for v in glob.glob('cache/abre_masc_*.raw'): os.remove(v)
    ent = 'cache/abre_masc_in.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{p['t0']:.3f}", '-i', p['src'], '-vf', f"setpts=(PTS-STARTPTS)/{p.get('vel', 1.0)},fps={FR},lut3d={lut(p)}:interp=tetrahedral,scale={W}:{H}:flags=area,format=yuv420p", '-frames:v', str(n), '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', ent], check=True)
    visao.mascara_video(ent, m, W, H); return m
def recorta(F, z, cx, cy, sup=1, marg=0.0, interp=cv2.INTER_CUBIC):
    """janela de zoom z centrada em (cx, cy) do bruto, em subpixel. sup=2: desenha em dobro e reduz (sem serrilhar a persiana)"""
    h, w = F.shape[:2]; cw, ch = int(W * sup * (1 + 2 * marg)), int(H * sup * (1 + 2 * marg)); k = w / (z * W * sup)
    A = np.array([[k, 0, cx * w - 0.5 - (cw / 2 - 0.5) * k], [0, k, cy * h - 0.5 - (ch / 2 - 0.5) * k]], np.float64)
    R = cv2.warpAffine(F, A, (cw, ch), flags=interp | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    return cv2.resize(R, (cw // sup, ch // sup), interpolation=cv2.INTER_AREA) if sup > 1 else R
def escala(I, d, fx, fy):
    s = math.exp(-d); return cv2.warpAffine(I, np.array([[s, 0, fx * (1 - s)], [0, s, fy * (1 - s)]], np.float64), (I.shape[1], I.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
def radial(I, L, fx, fy):
    """borrao de zoom: media de 2^m copias em zooms seguidos (extensao total L, em log), em volta do rosto"""
    if L * 1200 < 1.0: return I
    m = min(7, max(1, math.ceil(math.log2(L * 1200 / 2.5))))
    for i in range(m):
        s = L / 2 ** (i + 2); I = 0.5 * (escala(I, s, fx, fy) + escala(I, -s, fx, fy))
    return I
def nitidez(I, q):
    return I if q <= 0 else cv2.addWeighted(I, 1 + q, cv2.GaussianBlur(I, (0, 0), 1.6), -q, 0)
_rng = [np.random.default_rng(7 + k).normal(0, 1, (H // 1, W // 1)).astype(np.float32) for k in range(6)]
def grao(I, n, s):      # grao fino: o escuro em degrade nao vira faixa
    return I + (_rng[n % 6] if n % 12 < 6 else _rng[n % 6][::-1, ::-1])[..., None] * s
# ---------------- TENSAO
BAT = [f(t) for t in AB['batidas']]; APAGA = f(AB['apaga']); FIM_T = f(AB['volta'])
TAU = 0.050; YR = AB.get('y_rosto', (0.40, 0.385))
def _janelas():
    lim = [0] + BAT + [APAGA]; t0 = plano('tensao')['t0']; v = plano('tensao').get('vel', 1.0)
    return [rosto(take(plano('tensao')), t0 + a / FPS * v, t0 + b / FPS * v) for a, b in zip(lim, lim[1:])]
_ROS = None
def camera(t):
    """(log do zoom, x e y do rosto no bruto, y do rosto na tela) no tempo t (s)"""
    global _ROS
    if _ROS is None: _ROS = _janelas()
    lim = [0.0] + [b / FPS for b in BAT] + [APAGA / FPS]; k = max(0, min(len(lim) - 2, sum(t >= x for x in lim[1:-1])))
    def lenta(i, t): a, b = AB['zoom'][i]; u = (t - lim[i]) / (lim[i + 1] - lim[i]); return math.log(a) + (math.log(b) - math.log(a)) * max(0.0, u)
    z = lenta(k, t); x, y = _ROS[k]; yr = YR[0] + (YR[1] - YR[0]) * k / (len(lim) - 2)
    if k:
        e = math.exp(-(t - lim[k]) / TAU); z += (lenta(k - 1, lim[k]) - math.log(AB['zoom'][k][0])) * e; x += (_ROS[k - 1][0] - x) * e; y += (_ROS[k - 1][1] - y) * e
        yr += ((YR[0] + (YR[1] - YR[0]) * (k - 1) / (len(lim) - 2)) - yr) * e
    u = (t - (lim[-1] - AB['mergulho'][0])) / AB['mergulho'][0]
    if u > 0: z += AB['mergulho'][1] * u ** 3          # no fim da frase a camera mergulha no rosto
    return z, x, y, yr
PISCA = [0.18, 0.60, 0.05, 0.22, 0.0]                  # a luz falha antes de apagar (quadros depois da batida)
def luz(n):
    """niveis (teto, janela, mesa, corpo) no quadro n"""
    k = sum(n >= b for b in BAT); L = np.array(AB['luz'][k], float)
    if k:
        j = n - BAT[k - 1]
        if j < len(PISCA): L = L + (np.array(AB['luz'][k - 1], float) - L) * PISCA[j]
    return L, k
def tensao(n, F, M, dd=(0.0, 0.0)):
    z0, x, y, yr = camera(n / FPS); x += dd[0]; y += dd[1]; za, zb = camera(max(0, n - 0.5) / FPS)[0], camera((n + 0.5) / FPS)[0]
    z = math.exp(z0); D = abs(zb - za); cx, cy = x, y + (0.5 - yr) / z; mg = 0.10 if D > 0.004 else 0.0
    I = recorta(F, z, cx, cy, sup=2 if (z < 2.0 and D < 0.02) else 1, marg=mg).astype(np.float32); hh, ww = I.shape[:2]
    if n >= APAGA + 3: return np.zeros((H, W, 3), np.uint8)
    m = recorta(M, z, cx, cy, marg=mg, interp=cv2.INTER_LINEAR).astype(np.float32) / 255
    esp = max(3, int(2.2 * z) | 1); m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (esp, esp))); m = sm(cv2.GaussianBlur(m, (0, 0), 1.6 * z), 0.25, 0.95)
    (teto, janela, mesa, corpo), k = luz(n)
    # luz por regiao (coordenadas do bruto: camera no tripe, o escritorio nao sai do lugar)
    ys = cy + (np.arange(hh, dtype=np.float32) + 0.5 - hh / 2) / (z * H); fundo = (teto + (janela - teto) * sm(ys, *TETO) + (mesa - janela) * sm(ys, *MESA))[:, None]
    fx, fy = ww / 2, hh / 2 + (yr - 0.5) * H; fw = LARG * W * z
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); d = np.sqrt(((xx - fx) / (0.66 * fw)) ** 2 + ((yy - fy + 0.10 * fw) / (0.86 * fw)) ** 2)
    pessoa = corpo + (1 - corpo) * (1 - sm(d, 0.95, 1.75)); L = fundo * (1 - m) + pessoa * m
    I *= L[..., None]
    kk = k / len(BAT)                                   # quanto mais fundo no suspense, mais contraste e menos cor
    if kk > 0:
        g = I.mean(2, keepdims=True); I = g + (I - g) * (1 - 0.05 * kk); I = 255 * np.clip(I / 255, 0, 1) ** (1 + 0.14 * kk)
    I = nitidez(I, 0.0 if D > 0.01 else min(0.45, max(0.0, 0.28 * (z - 1.5))))
    I = radial(I, D, fx, fy)
    j = n - BAT[k - 1] if k else 99                     # "varios zooms ao mesmo tempo": ecos ampliados que somem em 5 quadros
    if j < 5:
        w = AB['eco'] * (1 - j / 5) ** 1.5; eco = I; atras = 1 - 0.95 * np.clip(radial(m, D, fx, fy), 0, 1)[..., None]   # o rastro fica ATRAS dele (por cima, a testa manchava o cabelo)
        for q in (1, 2, 3): eco = np.maximum(eco, radial(escala(I, 0.10 * q * (1 + 0.25 * j), fx, fy), 0.13, fx, fy) * (w / q ** 0.7) * atras)   # em rastro: ecos secos duplicavam as orelhas
        I = eco
    if n >= APAGA: I *= (0.30, 0.09, 0.025)[n - APAGA]  # a ultima luz esfria e some
    if mg: a, b = (hh - H) // 2, (ww - W) // 2; I = I[a:a + H, b:b + W]
    return np.clip(grao(I, n, 1.5) + 0.5, 0, 255).astype(np.uint8)
# ---------------- ALIVIO
def alivio(j, F, p, n, dd=(0.0, 0.0)):
    dur = n / FPS; (z0, z1), (cx, cy) = p['z'], p['cc']; cx += dd[0]; cy += dd[1]; AL = AB['alivio']
    def zl(t): return math.log(z0 + (z1 - z0) * min(1, max(0, t) / dur)) + math.log(AL['z'] / z0) * math.exp(-max(0.0, t + 0.5 / FPS) / AL['tau'])
    z = math.exp(zl(j / FPS)); D = abs(zl((j - 0.5) / FPS) - zl((j + 0.5) / FPS)) if j else abs(zl(0) - zl(1 / FPS)); mg = 0.10 if D > 0.004 else 0.0
    yr = 0.40; ry = cy - 0.10 / z0                      # rosto no bruto (o centro do plano foi calculado pro zoom z0)
    I = recorta(F, z, cx, ry + (0.5 - yr) / z, sup=2 if D < 0.02 else 1, marg=mg).astype(np.float32); hh, ww = I.shape[:2]
    I = nitidez(I, 0.0 if D > 0.01 else AL.get('nitidez', 0.0)); I = radial(I, D, ww / 2, hh / 2 + (yr - 0.5) * H)
    e = AL['luz'][j] if j < len(AL['luz']) else 0.0     # a luz volta passando um pouco do ponto e assenta
    if e > 0: I = 255 * (1 - (1 - np.clip(I / 255, 0, 1)) ** (1 + e)); I = np.maximum(I, 0) + cv2.GaussianBlur(I, (0, 0), 28) * 0.22 * e
    if mg: a, b = (hh - H) // 2, (ww - W) // 2; I = I[a:a + H, b:b + W]
    return np.clip(I + 0.5, 0, 255).astype(np.uint8)
# ---------------- roda
def faz(p, so=None):
    q = p['abertura']; n = f(p['fim']) - f(p['ini']); res = {}
    if q == 'tensao':
        lidos = min(n, APAGA + 3); M = np.memmap(mascara(p, APAGA), np.uint8, 'r').reshape(-1, H, W); D = anda(p, lidos)
        fn = lambda k, F: tensao(k, F, np.asarray(M[min(k, len(M) - 1)]), D[k])
    else:
        lidos = n; D = anda(p, n); fn = lambda k, F: alivio(k, F, p, n, D[k])
    out = None if so is not None else escreve(f"planos/{p['id']}_cru.mov"); feitos = 0
    with ThreadPoolExecutor(5) as ex:
        fila = []
        def solta():
            nonlocal feitos
            k, r = fila.pop(0); im = r.result()
            if out: out.stdin.write(im.tobytes())
            else: res[k] = im
            feitos += 1
        for k, F in quadros(p, lidos if so is None else max(so) + 1):
            if so is not None and k not in so: continue
            fila.append((k, ex.submit(fn, k, F)))
            if len(fila) >= 8: solta()
        while fila: solta()
    if out:
        for k in range(feitos, n): out.stdin.write(np.zeros((H, W, 3), np.uint8).tobytes()); feitos += 1
        out.stdin.close(); out.wait(); print(f"{p['id']} {q}: esperado {n} | obtido {feitos}")
    return res
if __name__ == '__main__':
    p = plano(sys.argv[1])
    if '--folha' in sys.argv:
        i = sys.argv.index('--folha'); ns = [int(x) for x in sys.argv[i + 2:]]; R = faz(p, set(ns))
        T = [cv2.resize(R[k], (360, 640), interpolation=cv2.INTER_AREA) for k in ns if k in R]
        for t, k in zip(T, [k for k in ns if k in R]): cv2.putText(t, f'{k}  {(k + f(p["ini"])) / FPS:.2f}s', (6, 22), 0, 0.6, (0, 230, 255), 2)
        c = 8; T += [np.zeros_like(T[0])] * (-len(T) % c); grava_img(sys.argv[i + 1], np.vstack([np.hstack(T[a:a + c]) for a in range(0, len(T), c)]), 88)
    else: faz(p)
