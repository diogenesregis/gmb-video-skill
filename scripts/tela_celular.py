# troca a TELA de um celular numa imagem de banco (texto em ingles, '$') por uma tela em portugues desenhada aqui.
# rastreia a tela quadro a quadro (regiao clara e azulada dentro da moldura escura): as 4 bordas sao as 4 arestas
# mais longas do fecho convexo (atravessa o entalhe da camera e ignora os cantos arredondados); suaviza no tempo;
# desenha a tela nova em PIL e cola com homografia. Uso: python src/tela_celular.py teste | render
# Feito pro banco 6664432 (dois celulares, 'ONLINE BANKING / sending / receiving / $'). Pra outra imagem:
#   - SRC/T0/DUR: o arquivo e o trecho usado; OUT: a copia com a tela trocada (no edl, use OUT com t0 0);
#   - ROIS: uma caixa em volta de cada tela no 1o quadro (pixels do 4K); o nome da caixa vira o 'modo' da tela;
#   - detecta(): a mascara pega a cor da tela (aqui azul-petroleo, matiz 91-106 no HSV do OpenCV). Meça a cor antes;
#   - tela(): o desenho (cabecalho, R$, valor, 'enviando...'). Copie o jeito do app original, so que em portugues.
# Confira SEMPRE: 'teste' grava verify/tela/troca_teste.jpg; depois compare original x troca nos 4 cantos em varios quadros.
import sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
SRC, T0, DUR, FPS = 'stock/6664432n.mp4', 0.3, 4.3, 25
OUT = 'stock/6664432pt.mp4'
W, H = 3840, 2160
ROIS = {'envia': (1150, 600, 1900, 1600), 'recebe': (1780, 520, 2480, 1520)}   # caixa de busca inicial de cada celular
TW, TH = 700, 1450                                                                # tamanho da tela desenhada
FONTES = 'fontes/'

def quadros():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(T0), '-i', SRC, '-t', str(DUR), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

def detecta(fr, roi):
    x0, y0, x1, y1 = roi
    hsv = cv2.cvtColor(np.ascontiguousarray(fr[y0:y1, x0:x1]), cv2.COLOR_BGR2HSV).astype(np.int16)
    hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((hh >= 91) & (hh <= 106) & (ss > 48) & (vv > 78)).astype(np.uint8)   # tela azul-petroleo; moldura escura, fundo cinza/verde e pele ficam fora
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))   # sem 'fechar': fechar emendava a tela no aro claro por cima da moldura preta
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    i = 1 + int(np.argmax(st[1:, 4]))
    cs, _ = cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
    h = cv2.convexHull(c)[:, 0, :].astype(np.float64)
    sm, df = h.sum(1), h[:, 0] - h[:, 1]
    cant = [h[np.argmin(sm)], h[np.argmax(df)], h[np.argmax(sm)], h[np.argmin(df)]]   # tl, tr, br, bl (nos cantos arredondados)
    lados = []
    for k in range(4):   # cada lado: pontos do contorno perto do segmento entre dois cantos, sem as pontas; reta robusta
        a, b = cant[k], cant[(k + 1) % 4]; L = np.linalg.norm(b - a); u = (b - a) / L; nrm = np.array([-u[1], u[0]])
        rel = c - a; tt = rel @ u / L; dist = np.abs(rel @ nrm)
        sel = c[(tt > 0.12) & (tt < 0.88) & (dist < 18)]
        if len(sel) < 30: sel = c[(tt > 0.05) & (tt < 0.95) & (dist < 45)]
        if len(sel) < 10: raise ValueError('lado sem pontos')
        vx, vy, px, py = cv2.fitLine(sel, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lados.append((np.array([px, py], np.float64), np.array([vx, vy], np.float64)))
    def inter(l1, l2):
        (p1, d1), (p2, d2) = l1, l2
        t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1); return p1 + t[0] * d1
    q = np.array([inter(lados[k - 1], lados[k]) for k in range(4)])   # tl = topo x esquerda, tr, br, bl
    return q + [x0, y0]

def fonte(nome, tam): return ImageFont.truetype(FONTES + nome, tam)

def tela(modo, p, t, cores):
    """modo envia|recebe; p = progresso 0..1; t = tempo (s); cores = (cabecalho, corpo, escuro) amostradas do original"""
    cab, corpo, _ = cores
    esc = tuple(int(c * 0.82) for c in cab)   # texto, seta e tracos cheios: o petroleo escuro do cabecalho (o '$' original era assim)
    im = Image.new('RGB', (TW, TH), corpo); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, TW, 250), fill=cab); d.rectangle((0, TH - 190, TW, TH), fill=cab)
    fb, fr = fonte('Poppins-Bold.ttf', 66), fonte('Poppins-Regular.ttf', 66)
    a, b = 'BANCO ', 'DIGITAL'; la, lb = d.textlength(a, font=fb), d.textlength(b, font=fr)
    x = (TW - la - lb) / 2; d.text((x, 118), a, font=fb, fill=(236, 244, 246)); d.text((x + la, 118), b, font=fr, fill=(236, 244, 246))
    cx, cy, R = TW / 2, 650, 235
    n = 56
    for k in range(n):
        ang = -np.pi / 2 + 2 * np.pi * k / n
        cheio = k / n <= p
        r0, r1 = R - 62, R
        col = esc if cheio else tuple(int(c * 0.55 + e * 0.45) for c, e in zip(corpo, esc))
        d.line((cx + r0 * np.cos(ang), cy + r0 * np.sin(ang), cx + r1 * np.cos(ang), cy + r1 * np.sin(ang)), fill=col, width=10)
    fR = fonte('Poppins-Bold.ttf', 118)
    w = d.textlength('R$', font=fR); d.text((cx - w / 2, cy - 92), 'R$', font=fR, fill=esc)
    # seta: saindo (envia, para cima e direita) ou entrando (recebe, de cima e direita para o centro)
    a0, a1 = (np.array([cx + 120, cy - 150]), np.array([cx + 245, cy - 255])) if modo == 'envia' else (np.array([cx + 255, cy - 265]), np.array([cx + 130, cy - 160]))
    d.line((*a0, *a1), fill=esc, width=22)
    u = (a1 - a0) / np.linalg.norm(a1 - a0); nn = np.array([-u[1], u[0]])
    d.polygon([tuple(a1 + u * 34), tuple(a1 - u * 30 + nn * 40), tuple(a1 - u * 30 - nn * 40)], fill=esc)
    fv, fs = fonte('Poppins-SemiBold.ttf', 64), fonte('Poppins-Regular.ttf', 54)
    val = 'R$ 100.000,00'; w = d.textlength(val, font=fv); d.text((cx - w / 2, 960), val, font=fv, fill=esc)
    pontos = '.' * (1 + int(t * 3) % 3)
    st = ('enviando' if modo == 'envia' else 'recebendo'); w = d.textlength(st + '...', font=fs)
    d.text((cx - w / 2, 1060), st + pontos, font=fs, fill=esc)
    d.ellipse((cx - 20, -6, cx + 20, 34), fill=(22, 30, 34))   # entalhe da camera
    return im

def cola(fr, quad, img):
    """cola a tela (PIL) no quadrilatero, com cantos arredondados e borda suave"""
    tex = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR).astype(np.float32)
    al = Image.new('L', (TW, TH), 0); ImageDraw.Draw(al).rounded_rectangle((0, 0, TW - 1, TH - 1), radius=58, fill=255)
    al = np.asarray(al).astype(np.float32) / 255
    src = np.float32([[0, 0], [TW, 0], [TW, TH], [0, TH]])
    M = cv2.getPerspectiveTransform(src, np.float32(quad))
    x0, y0 = np.floor(quad.min(0)).astype(int) - 6; x1, y1 = np.ceil(quad.max(0)).astype(int) + 6
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64) @ M
    tw = cv2.warpPerspective(tex, T, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR)
    aw = cv2.warpPerspective(al, T, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
    tw = cv2.GaussianBlur(tw, (0, 0), 1.3); aw = cv2.GaussianBlur(aw, (0, 0), 1.0)
    tw += np.random.default_rng(len(quad)).normal(0, 2.2, tw.shape).astype(np.float32)   # grao parecido com o da imagem
    reg = fr[y0:y1, x0:x1].astype(np.float32)
    out = fr.copy(); out[y0:y1, x0:x1] = np.clip(reg * (1 - aw[..., None]) + tw * aw[..., None], 0, 255).astype(np.uint8)
    return out

def amostra_cores(fr, quad):
    src = np.float32([[0, 0], [TW, 0], [TW, TH], [0, TH]])
    M = cv2.getPerspectiveTransform(np.float32(quad), src)
    u = cv2.warpPerspective(fr, M, (TW, TH))
    med = lambda r: tuple(int(v) for v in np.median(u[r[1]:r[3], r[0]:r[2]].reshape(-1, 3), 0)[::-1])
    return med((60, 40, 200, 90)), med((40, 300, 140, 420)), med((60, TH - 120, 200, TH - 60))

if __name__ == '__main__':
    modo = sys.argv[1]
    rois = dict(ROIS); quads = {k: [] for k in rois}; cores = {}
    for n, fr in enumerate(quadros()):
        for k in rois:
            try:
                q = detecta(fr, rois[k])
                if quads[k] and np.abs(q - quads[k][-1]).max() > 45: raise ValueError('salto')
            except Exception as e:
                print(f'quadro {n} {k}: {e} -> repete o anterior'); q = quads[k][-1].copy()
            quads[k].append(q)
            x0, y0 = q.min(0).astype(int) - 90; x1, y1 = q.max(0).astype(int) + 90
            rois[k] = (max(0, x0), max(0, y0), min(W, x1), min(H, y1))
            if n == 0: cores[k] = amostra_cores(fr, q)
        if modo == 'teste' and n == 0:
            vis = fr.copy()
            for k in quads: cv2.polylines(vis, [quads[k][0].astype(np.int32)], True, (0, 0, 255), 3)
            cv2.imwrite('verify/tela/quads.jpg', cv2.resize(vis[300:2160, 1000:3000], (1000, 930)))
            for k in quads:
                im = tela(k, 0.6, 0.5, cores[k]); fr2 = cola(fr, quads[k][0], im); fr = fr2
            cv2.imwrite('verify/tela/troca_teste.jpg', cv2.resize(fr[300:2160, 1000:3000], (1000, 930)))
            print('cores', cores); print({k: quads[k][0].round(1).tolist() for k in quads}); break
    if modo == 'render':
        from scipy.ndimage import uniform_filter1d
        lis = {k: uniform_filter1d(np.array(quads[k]), size=5, axis=0, mode='nearest') for k in quads}
        N = len(lis['envia']); print('quadros', N, 'salto max (px):', {k: float(np.abs(np.diff(np.array(quads[k]), axis=0)).max()) for k in quads})
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
        for n, fr in enumerate(quadros()):
            t = n / FPS
            for k in lis:
                p = min(1.0, 0.12 + (t - (0.0 if k == 'envia' else 0.45)) / (DUR - 0.6) * 0.86) if t > (0.0 if k == 'envia' else 0.45) else 0.08
                fr = cola(fr, lis[k][n], tela(k, p, t, cores[k]))
            enc.stdin.write(fr.tobytes())
        enc.stdin.close(); enc.wait(); print('ok', OUT)
