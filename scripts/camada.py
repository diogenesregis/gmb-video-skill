# camada RGBA por quadro no estilo do Reels de referencia da GMB (DfzhXM3hILy): sobrio, adulto, so branco.
#  - legenda do advogado: frase curta, Poppins Bold branco, sombra suave (sem contorno, sem cor, sem palavra destacada), no peito;
#  - fala do ENTREVISTADOR: italico serifado, digitado letra a letra conforme ele fala (como a citacao da referencia);
#  - ENFASE: caixa alta branca, digitada letra a letra, no lugar da legenda;
#  - cartao preto com o numero do cenario; aviso de celular (como os baloes da referencia); nome do advogado discreto.
# Area segura do Reels: nada abaixo de y 1536; legenda <= 780 px de largura.
# uso: python src/camada.py cache/camada_P1C          (se divide sozinha em varios processos)
import sys, os, subprocess
sys.path.insert(0, 'src')
from comum import italica
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from edl import PALAVRAS, SEM_LEGENDA, ENFASE, NOME, NOTIF, FLASH, FIM_TEXTOS, CARTOES, TIPOS, FPS, f, FIM, FIM_FALA_Q
W, H = 1080, 1920
BRANCO, GRAFITE = (255, 255, 255), (42, 49, 58)
POP = lambda peso: f'fontes/POPPINS-{peso}.TTF'
ITAL = italica()   # Bodoni da agencia se estiver em fontes/; senao a Instrument Serif, que vem na skill
_fc = {}
def fonte(path, tam):
    k = (path, tam)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, tam)
    return _fc[k]
def ease(x):
    x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def com_sombra(lay, xy, txt, fn, cor=BRANCO, alfa=1.0, anchor='ms', sombra=0.55):
    """texto branco com sombra suave (legivel em qualquer fundo, sem contorno de meme)"""
    if alfa <= 0 or not txt: return
    sm = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sm).text((xy[0] + 2, xy[1] + 4), txt, font=fn, fill=int(255 * sombra * alfa), anchor=anchor)
    sm = sm.filter(ImageFilter.GaussianBlur(6))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(sm); lay.alpha_composite(sh)
    ImageDraw.Draw(lay).text(xy, txt, font=fn, fill=cor + (int(255 * alfa),), anchor=anchor)
def halo(lay, xy, txt, fn, alfa=1.0):
    """legenda como a da referencia: branca, sem contorno, com um halo escuro difuso em volta das letras"""
    sm = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sm).text(xy, txt, font=fn, fill=255, anchor='ms', stroke_width=3, stroke_fill=255)
    sm = sm.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(min(255, v * 1.25) * 0.78 * alfa))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(sm); lay.alpha_composite(sh)
    ImageDraw.Draw(lay).text(xy, txt, font=fn, fill=BRANCO + (int(255 * alfa),), anchor='ms')
def _livre(t): return not any(a - 0.02 <= t < b for a, b in SEM_LEGENDA)
# ---------------- legenda do advogado
LEG = (POP('BOLD'), 49); LEG_Y, LEG_MAXW = 1240, 760
FUNCAO = {'a', 'o', 'as', 'os', 'da', 'de', 'do', 'das', 'dos', 'e', 'em', 'que', 'com', 'para', 'pela', 'pelo', 'no', 'na', 'um', 'uma', 'se', 'por', 'ao', 'é'}
from edl import PLANOS as _PL
import edl as _E
PUXA = getattr(_E, 'LEG_PUXA', [])   # [(ini, fim)]: palavras ditas no fim da enfase entram na legenda assim que ela sai (senao a frase fica com buraco)
CORTES_IMG = [p['ini'] for p in _PL]
def blocos(quem):
    pux = lambda w: next((b for a, b in PUXA if a <= (w[0] + w[1]) / 2 < b), None)
    ws = [w if pux(w) is None else (pux(w), pux(w) + 0.01) + tuple(w[2:]) for w in PALAVRAS if (w[3] != 'E' if quem == '*' else w[3] == quem) and (_livre((w[0] + w[1]) / 2) or pux(w) is not None)]
    fn = fonte(*LEG); esp = fn.getlength(' ')
    larg = lambda ps: sum(fn.getlength(p[2]) for p in ps) + esp * (len(ps) - 1)
    # 1) frases: acabam na pontuacao ou numa pausa; palavra curta com virgula ("Doutor,") segue com a frase
    frases, cur = [], []
    for w in ws:
        if cur and w[0] - cur[-1][1] > 0.30: frases.append(cur); cur = []
        cur.append(w)
        curta = len(cur) == 1 and w[2].endswith(',') and w[1] - w[0] < 0.45
        if w[2].endswith(('.', '?', '!', ',')) and not curta: frases.append(cur); cur = []
    if cur: frases.append(cur)
    # 2) cada frase quebrada pelo menor custo: ate 5 palavras e LEG_MAXW, sem palavra sozinha, sem acabar em palavra de ligacao, linhas parecidas
    def custo(ps, total):
        if len(ps) > 5 or larg(ps) > LEG_MAXW: return 1e9
        c = 0.9 + ((larg(ps) / LEG_MAXW) - 0.72) ** 2
        if len(ps) == 1 and total > 1: c += 4
        if len(ps) < total and ps[-1][2].lower() in FUNCAO and ps[-1] is not total_ult[0]: c += 2.5
        if ps[-1][1] - ps[0][0] < 0.45 and total > len(ps): c += 1.2
        if any(ps[0][0] + 0.12 < t < ps[-1][1] - 0.12 for t in CORTES_IMG): c += 1.3      # a linha troca junto com a imagem
        return c
    out = []
    for fr in frases:
        n = len(fr); total_ult = [fr[-1]]; best = [0.0] + [1e9] * n; ant = [0] * (n + 1)
        for b in range(1, n + 1):
            for a in range(max(0, b - 5), b):
                c = best[a] + custo(fr[a:b], n)
                if c < best[b]: best[b] = c; ant[b] = a
        if best[n] >= 1e9: out += [[w] for w in fr]; continue
        cs = []; b = n
        while b > 0: cs.append(fr[ant[b]:b]); b = ant[b]
        out += cs[::-1]
    res = []
    for k, bl in enumerate(out):
        ini = max(0.0, bl[0][0] - 0.05); fim = bl[-1][1] + 0.20
        if k + 1 < len(out): fim = min(fim, max(out[k + 1][0][0] - 0.05, ini + 0.25))
        for t in CORTES_IMG:   # a legenda troca JUNTO com a imagem: nao sobra uns quadros depois do corte nem pisca antes dele
            if t < fim and (bl[-1][1] - 0.12 <= t or fim - t < 0.22): fim = max(t, ini + 0.20)
            if ini < t <= ini + 0.13 and t < fim - 0.3: ini = t
        for a_e, b_e in SEM_LEGENDA:   # a legenda sai antes de a enfase ou a conversa do WhatsApp entrar (nunca as duas juntas)
            if ini < a_e < fim: fim = max(a_e - 0.03, ini + 0.20)
            if ini < b_e < fim: ini = b_e   # e so entra depois que a enfase saiu
        res.append([ini, min(fim, FIM_FALA_Q - 0.02), ' '.join(w[2] for w in bl)])   # nada de legenda sobre o logo
    # linha curta demais pra ler pega um pouco da seguinte (ate 0,12 s; ate 0,45 s logo depois de uma enfase, onde a imagem ja nao e a boca dele)
    for a, b in zip(res, res[1:]):
        falta = 0.25 + 0.032 * len(a[2]) - (a[1] - a[0]); folga = (b[1] - b[0]) - (0.25 + 0.032 * len(b[2])); lim = 0.45 if any(abs(a[0] - f_) < 0.02 for _, f_ in PUXA) else 0.12
        if falta > 0 and abs(b[0] - a[1]) < 0.06: d = min(falta, max(0.0, folga) if lim < 0.2 else 0.45, lim); d = min(d, max(0.0, min([t for t in CORTES_IMG if t >= a[1] - 0.02], default=1e9) - a[1])); a[1] += d; b[0] += d
    return [tuple(r) for r in res]
LEG_ABRE = list(getattr(_E, 'LEG_ABRE', [])); Y_ABRE = getattr(_E, 'LEG_Y_ABRE', LEG_Y)
BLOCOS = LEG_ABRE + blocos('*')   # todo mundo em quadro (o entrevistador fora de quadro 'E' vai em italico)
def legenda(lay, t):
    for ini, fim, txt in BLOCOS:
        if ini <= t < fim:
            halo(lay, (W / 2, Y_ABRE if (ini, fim, txt) in LEG_ABRE else LEG_Y), txt, fonte(*LEG)); return True
    return False
# ---------------- fala do entrevistador: italico digitado
ITF = (ITAL, 56); IT_Y0, IT_LH, IT_MAXW, IT_LINHAS = 1300, 64, 760, 3
def trechos_entrevistador():
    ws = [w for w in PALAVRAS if w[3] == 'E']
    fn = fonte(*ITF); grupos, cur = [], []
    for w in ws:
        if cur and w[0] - cur[-1][1] > 0.45: grupos.append(cur); cur = []
        cur.append(w)
    if cur: grupos.append(cur)
    # cada grupo vira "telas" de ate 3 linhas
    telas = []
    for g in grupos:
        linhas, linha = [], []
        for w in g:
            if linha and fn.getlength(' '.join(x[2] for x in linha + [w])) > IT_MAXW:
                linhas.append(linha); linha = []
            linha.append(w)
            if len(linhas) == IT_LINHAS: telas.append(linhas); linhas = []
        if linha: linhas.append(linha)
        if linhas: telas.append(linhas)
    out = []
    for k, tl in enumerate(telas):
        ini = tl[0][0][0] - 0.04
        prox = telas[k + 1][0][0][0] if k + 1 < len(telas) else 1e9
        fala_dele = min([w[0] for w in PALAVRAS if w[3] == 'L' and w[0] > tl[-1][-1][1]] or [1e9])
        fim = min(tl[-1][-1][1] + 0.45, prox - 0.04, fala_dele - 0.02)   # some antes de o advogado comecar a falar
        out.append((ini, fim, tl))
    return out
TELAS_E = trechos_entrevistador()
def entrevistador(lay, t):
    fn = fonte(*ITF)
    for ini, fim, linhas in TELAS_E:
        if not (ini <= t < fim): continue
        a = min(1.0, (fim - t) / 0.15)
        for li, linha in enumerate(linhas):
            txt_total = ' '.join(w[2] for w in linha)
            # quantas letras ja foram ditas: cada palavra se revela ao longo da sua duracao
            vis = ''
            for j, w in enumerate(linha):
                pre = (' ' if j else '')
                if t >= w[1]: vis += pre + w[2]
                elif t > w[0]:
                    n = max(1, int(len(w[2]) * (t - w[0]) / max(w[1] - w[0], 0.05)))
                    vis += pre + w[2][:n]; break
                else: break
            if not vis: break
            # alinha pela linha inteira (o texto nao escorrega enquanto e digitado)
            x0 = W / 2 - fn.getlength(txt_total) / 2
            com_sombra(lay, (x0, IT_Y0 + li * IT_LH), vis, fn, alfa=a, anchor='ls', sombra=0.6)
        return True
    return False
# ---------------- enfase: caixa alta branca digitada
ENF = (POP('EXTRABOLD'), 76)   # 'COMPANHIA AÉREA.' cabe em 780 px (faixa dos icones do Reels)
def enfase(lay, t):
    for ini, fim, linhas in ENFASE:
        if not (ini <= t < fim): continue
        fn = fonte(*ENF); tot = sum(len(l) for l in linhas)
        dur_dig = min(0.9, max(0.35, (fim - ini) * 0.55))
        n = int(tot * min(1.0, (t - ini) / dur_dig)) + 1
        a = min(1.0, (fim - t) / 0.12)
        y0 = 1200
        for li, l in enumerate(linhas):
            vis = l[:max(0, n)]; n -= len(l)
            if not vis: break
            x0 = W / 2 - fn.getlength(l) / 2
            com_sombra(lay, (x0, y0 + li * 100), vis, fn, alfa=a, anchor='ls', sombra=0.5)
        return True
    return False
# ---------------- tipografia em tela cheia (variante B)
DOURADO_A, DOURADO_B = (236, 208, 132), (184, 143, 70)
_cache_tipo = {}
def _palavra_img(txt, peso, tam, ouro):
    k = (txt, peso, tam, ouro)
    if k in _cache_tipo: return _cache_tipo[k]
    fn = fonte(POP(peso), tam)
    l, t, r, b = fn.getbbox(txt); pad = 30
    m = Image.new('L', (r - l + 2 * pad, b - t + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad - l, pad - t), txt, font=fn, fill=255)
    if ouro:   # degrade vertical dourado, como o metal do logo
        import numpy as np
        hh = m.height; g = np.linspace(0, 1, hh)[:, None]
        cor = np.stack([DOURADO_A[c] * (1 - g) + DOURADO_B[c] * g for c in range(3)], -1).repeat(m.width, 1).astype('uint8')
        im = Image.fromarray(cor, 'RGB').convert('RGBA'); im.putalpha(m)
    else:
        im = Image.new('RGBA', m.size, BRANCO + (0,)); im.putalpha(m)
    sm = m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55))
    out = Image.new('RGBA', m.size, (0, 0, 0, 0)); sh = Image.new('RGBA', m.size, (0, 0, 0, 0)); sh.putalpha(sm)
    out.alpha_composite(sh, (0, 0)); out.alpha_composite(im)
    _cache_tipo[k] = (out, pad - l, pad - t, fn.getlength(txt))
    return _cache_tipo[k]
def tipografia(lay, t):
    for ini, fim, linhas in TIPOS:
        if not (ini <= t < fim): continue
        # tamanhos: apoio 70 px light; grande 150 px bold dourado (encolhe pra caber ate x 990)
        estilo = []
        for txt, kind in linhas:
            tam = 150 if kind == 'G' else 70
            peso = 'BOLD' if kind == 'G' else 'LIGHT'
            while fonte(POP(peso), tam).getlength(txt) > 850 and tam > 40: tam -= 4   # x 80 + 850 = 930 (icones do Reels)
            estilo.append((txt, peso, tam, kind == 'G'))
        alturas = [int(tm * 1.14) for _, _, tm, _ in estilo]
        y = 880 - sum(alturas) / 2
        k = 0; tw = ini + 0.15
        a_fim = min(1.0, (fim - t) / 0.14)
        for (txt, peso, tam, ouro), hh in zip(estilo, alturas):
            x = 80
            fn = fonte(POP(peso), tam); esp = fn.getlength(' ')
            if ouro: tw += 0.12
            for w in txt.split():
                im, ox, oy, lw = _palavra_img(w, peso, tam, ouro)
                p = (t - tw) / (5 / FPS)
                if p > 0:
                    e = ease_back(p) if p < 1 else 1.0
                    a = min(1.0, p) * a_fim
                    dy = (1 - e) * 22
                    im2 = im if a >= 1 else _alfa(im, a)
                    lay.alpha_composite(im2, (int(x - ox), int(y + dy - oy + tam * 0.08)))
                x += lw + esp; tw += 0.17 if not ouro else 0.24; k += 1
            y += hh
        return True
    return False
def ease_back(x):
    x = min(max(x, 0.0), 1.0); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def _alfa(im, k):
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * k))); return im
# ---------------- cartao do numero
def cartao(lay, t):
    for c in CARTOES.values():
        if c['T'] - 1e-6 <= t < c['T'] + c['dur']:
            ImageDraw.Draw(lay).text((W / 2, 845), c['num'], font=fonte(POP('REGULAR'), 330), fill=BRANCO + (255,), anchor='mm')
            return True
    return False
# ---------------- aviso do celular (sem icone)
def notificacao(lay, t):
    ini, fim, tit, corpo = NOTIF[:4]; cab = NOTIF[4] if len(NOTIF) > 4 else ''   # 5o item: quem manda ('COMPANHIA AÉREA', 'LIGAÇÃO')
    if not (ini <= t < fim): return False
    p = ease((t - ini) / 0.30); a = 1.0 if len(NOTIF) > 5 else min(1.0, (fim - t) / 0.15)   # 6o item 'seco': sem apagar, o corte abre a conversa
    y = 200 - (1 - p) * 220
    card = Image.new('RGBA', (980, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, 979, 189), radius=44, fill=(242, 242, 245, int(236 * a)))
    d.text((44, 34), cab, font=fonte(POP('SEMIBOLD'), 24), fill=(120, 120, 128, int(255 * a)))
    d.text((936, 34), 'agora', font=fonte(POP('REGULAR'), 24), fill=(120, 120, 128, int(255 * a)), anchor='ra')
    d.text((44, 74), tit, font=fonte(POP('SEMIBOLD'), 38), fill=(20, 20, 24, int(255 * a)))
    d.text((44, 124), corpo, font=fonte(POP('REGULAR'), 32), fill=(60, 60, 66, int(255 * a)))
    sm = Image.new('L', (W, H), 0); ImageDraw.Draw(sm).rounded_rectangle((50, y + 10, 1030, y + 200), radius=44, fill=int(90 * a))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(sm.filter(ImageFilter.GaussianBlur(14))); lay.alpha_composite(sh)
    lay.alpha_composite(card, (50, int(y)))
    return True
# ---------------- nome
def nome(lay, t):
    ini, fim, n1, n2 = NOME
    if not (ini <= t < fim): return False
    a = min(1.0, (t - ini) / 0.25) * min(1.0, (fim - t) / 0.25)
    com_sombra(lay, (80, 1440), n1, fonte(POP('SEMIBOLD'), 48), alfa=a, anchor='ls')
    com_sombra(lay, (80, 1490), n2, fonte(POP('REGULAR'), 30), alfa=a * 0.85, anchor='ls')
    return True
# ---------------- entrada do logo e fim
def flash(lay, t):
    for t0 in FLASH:
        k = int(round((t - t0) * FPS))
        if 0 <= k < 3:
            lay.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * (0.55, 0.30, 0.12)[k]))))
            return True
    return False
def fim_textos(lay, t):
    ini, fim, a1, a2 = FIM_TEXTOS
    if not (ini <= t < fim): return False
    a = ease((t - ini) / 0.35); d = ImageDraw.Draw(lay)
    for txt, fn, y in ((a1, fonte(POP('SEMIBOLD'), 46), 1265), (a2, fonte(POP('MEDIUM'), 38), 1335)):
        d.text((W / 2, y + (1 - a) * 12), txt, font=fn, fill=GRAFITE + (int(255 * a),), anchor='ms')
    return True
def quadro_total(t):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    usou = False
    for fn in (tipografia, cartao, notificacao, nome, enfase, legenda, entrevistador, fim_textos, flash):
        usou |= fn(lay, t)
    return lay if usou else None
if __name__ == '__main__':
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    vazio = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    n = f(FIM); partes = min(6, max(1, (os.cpu_count() or 2) - 2))
    if len(sys.argv) < 4 and partes > 1:           # sem a parte: reparte os quadros em varios processos
        ps = [subprocess.Popen([sys.executable, 'src/camada.py', pasta, str(k), str(partes)]) for k in range(partes)]; r = max(p.wait() for p in ps)
        for arq in os.listdir(pasta):              # sobra de uma versao mais comprida
            if arq[:4].isdigit() and int(arq[:-4]) >= n: os.remove(f'{pasta}/{arq}')
        print('quadros', n, '| blocos de legenda', len(BLOCOS), '| telas do entrevistador', len(TELAS_E)); sys.exit(r)
    parte, partes = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
    for i in range(n * parte // partes, n * (parte + 1) // partes):
        (quadro_total(i / FPS) or vazio).save(f'{pasta}/{i:04d}.png', compress_level=1)
