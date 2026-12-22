# capa no molde das capas da GMB: ele olhando pra camera, palavra grande dourada e translucida ATRAS dele, e a frase embaixo, branca,
# com as palavras-chave em dourado. Tudo dentro do recorte 3:4 do perfil. No src/edl.py:
#   TEMA = 'BOLETO FALSO'
#   CAPA = dict(take='D', t=14.2, palavra=['BOLETO', 'FALSO'], frase=[[('O detalhe que ', 0), ('quase todo mundo', 1)], [('ignora antes de pagar', 0)]])
#     take e t = o quadro (ou quadro='capa/foto.png'); 1 = dourado; opcionais: centro=(x, y) e largura do recorte, em fracao do quadro
# uso: python src/capa.py quadros 10 20  -> verify/capa_quadros.jpg, um a cada 0,4 s (escolha olho aberto e expressao boa)
#      python src/capa.py                -> capa/GMB - <TEMA> - CAPA (REELS).png + verify/capa.jpg
import sys, os, subprocess
sys.path.insert(0, 'src')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edl, visao
from comum import le_img, fonte_qa
if not hasattr(edl, 'CAPA'): raise SystemExit('ponha TEMA e CAPA no src/edl.py (o exemplo esta no comeco do src/capa.py)')
TAKES = getattr(edl, 'TAKES', None) or {'R': edl.RAW}
C = edl.CAPA; W, H = 1080, 1920; TK = C.get('take') or list(TAKES)[0]; LUT = f'luts/RAW_{TK}.cube'
F = lambda n, s: ImageFont.truetype(f'fontes/POPPINS-{n}.TTF', s)
def quadro(t, saida, vf='null'): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', TAKES[TK], '-frames:v', '1', '-vf', vf, saida], check=True)
if sys.argv[1:2] == ['quadros']:
    ts = np.arange(float(sys.argv[2]), float(sys.argv[3]), 0.4)[:40]; raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ts[0]:.3f}', '-i', TAKES[TK], '-t', f'{ts[-1] - ts[0] + 0.45:.2f}', '-vf', 'fps=2.5,scale=216:384', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    Q = np.frombuffer(raw, np.uint8).reshape(-1, 384, 216, 3); S = Image.new('RGB', (216 * 8, 384 * ((len(Q) + 7) // 8)))
    for k, im in enumerate(Q): S.paste(Image.fromarray(im), ((k % 8) * 216, (k // 8) * 384)); ImageDraw.Draw(S).text(((k % 8) * 216 + 4, (k // 8) * 384 + 4), f'{ts[0] + k * 0.4:.1f}s', font=fonte_qa(18), fill=(255, 220, 0))
    S.save('verify/capa_quadros.jpg', quality=85); print('verify/capa_quadros.jpg', len(Q), 'quadros'); sys.exit(0)
os.makedirs('capa', exist_ok=True); src = C.get('quadro')
if not src: src = 'capa/quadro.png'; quadro(C['t'], src)
if os.path.exists(LUT) and not C.get('sem_cor'):      # com a cor do video
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'lut3d={LUT}', 'capa/quadro_cor.png'], check=True); src = 'capa/quadro_cor.png'
im = le_img(src); QH, QW = im.shape[:2]; m = Image.fromarray(visao.mascara_imagem(im)); q = Image.fromarray(im[:, :, ::-1])
r = visao.rostos([im])[0]; fx, fy = C.get('centro') or ((r[0], r[1] - 0.009) if r else (0.5, 0.36))     # rosto em ~45% da altura do recorte
cw = int(C.get('largura', 0.694) * QW); ch = int(cw * H / W); x0 = min(max(0, int(fx * QW) - cw // 2), QW - cw); y0 = min(max(0, int(fy * QH - 0.45 * ch)), max(0, QH - ch)); box = (x0, y0, x0 + cw, y0 + ch)
fundo = q.crop(box).resize((W, H), Image.LANCZOS); pessoa = m.crop(box).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
# palavra grande dourada, translucida, atras da pessoa
txt = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt); linhas = C['palavra']; tam = 214
while max(d.textlength(l, font=F('EXTRABOLD', tam)) for l in linhas) > W - 70: tam -= 2
fb = F('EXTRABOLD', tam); ys = [262 + int(tam * 1.0) * k for k in range(len(linhas))]
for l, y in zip(linhas, ys): d.text(((W - d.textlength(l, font=fb)) / 2, y), l, font=fb, fill=(255, 255, 255, 255))
k = np.clip((np.arange(H) - ys[0]) / (ys[-1] + tam - ys[0]), 0, 1)[:, None, None]      # degrade dourado dentro das letras
ouro = Image.fromarray((np.array([226, 190, 104]) * (1 - k) + np.array([176, 136, 58]) * k).repeat(W, 1).astype(np.uint8)); ouro.putalpha(txt.split()[3].point(lambda v: int(v * 0.72)))
capa = fundo.convert('RGBA'); capa.alpha_composite(ouro); capa = Image.composite(fundo.convert('RGBA'), capa, pessoa)   # a pessoa fica na frente das letras
# sombra suave embaixo pra frase
a = (150 * np.clip((np.arange(H) - 1240) / 160, 0, 1) * 0.55 * (np.arange(H) < 1500)).astype(np.uint8)[:, None].repeat(W, 1)
preto = Image.new('RGBA', (W, H), (12, 14, 18, 255)); preto.putalpha(Image.fromarray(a)); capa.alpha_composite(preto)
tf = 64; y = 1345; d = ImageDraw.Draw(capa); PESO = ('MEDIUM', 'BOLD'); COR = ((255, 255, 255), (232, 188, 82)); larg = lambda ln: sum(d.textlength(t, font=F(PESO[g], tf)) for t, g in ln)
while max(larg(ln) for ln in C['frase']) > 940: tf -= 2
for ln in C['frase']:
    x = (W - larg(ln)) / 2
    for t, g in ln:
        fn = F(PESO[g], tf); hal = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(hal).text((x, y), t, font=fn, fill=(0, 0, 0, 150))
        capa.alpha_composite(hal.filter(ImageFilter.GaussianBlur(6))); ImageDraw.Draw(capa).text((x, y), t, font=fn, fill=COR[g]); x += d.textlength(t, font=fn)
    y += int(tf * 1.22)
out = f"capa/GMB - {getattr(edl, 'TEMA', 'TEMA')} - CAPA (REELS).png"; capa.convert('RGB').save(out)
v = capa.convert('RGB'); ImageDraw.Draw(v).rectangle((0, 240, W - 1, 1680), outline=(255, 0, 0), width=4)     # recorte 3:4 do perfil
v.resize((540, 960)).save('verify/capa.jpg', quality=88); print(out, '| confira em verify/capa.jpg (dentro do vermelho e o que aparece no perfil)')
