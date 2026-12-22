# MODELO "ENTREVISTA": alguem fora de quadro pergunta, o advogado responde. Os numeros sao os do Reels aprovado; nomes e textos sao de exemplo.
# Copiado pra edit/src/edl.py pelo projeto_novo.py: troque bruto, trechos, tomadas, perguntas, ênfases e textos pelos do projeto novo.
# Rodar sempre de dentro de edit/:   python src/planos_par.py      (o modo da pergunta e a linha VAR, la embaixo)
#
# MODELO (entrevista com uma câmera só, entrevistador fora de quadro):
#   TRECHOS   = a fala é a espinha: pedaços do bruto (tempo do arquivo), pausas longas cortadas NO MEIO DO SILÊNCIO,
#               tudo acelerado em VEL (1,12x, atempo, sem mudar o tom). 'E' = entrevistador, 'L' = advogado.
#   PERGUNTAS = modo da pergunta: VAR=A voz real (trechos 'E') | VAR=B tipografia em tela cheia | VAR=C voz de IA (aprovado).
#   TOMADAS   = o que aparece em cada pedaço: bruto com zoom 1,2-1,8 (BR) ou imagem de banco do Magnific (SB), corte seco.
#   ENFASE    = 1-2 frases dele em CAIXA ALTA branca digitada; NOME; NOTIF (aviso de celular sem ícone); LOGO no fim.
#   SFX/MUSICA = banco grátis do Magnific, discretos (nada de pop, ding, impacto).
import os, sys, json
sys.path.insert(0, 'src')
FPS = 30000 / 1001
VAR = os.environ.get('VAR', 'C')   # modo da pergunta do entrevistador: A voz real | B texto na tela | C voz de IA (aprovado)
VERSAO = 'P1' + VAR
VEL = 1.12
RAW = 'trechos/T0001_0_75.mov'
RAW_COR = (3.0, 72.0)   # trecho do take usado pra medir a cor (LUT unica do take)
COR_PELE = None         # a pele de quem responde, se ela ja estiver na tabela (references/identidade-visual.md, Cor); None = pela cor do quadro
PALAVRAS_FORCA = {'A24': [[31.60, 31.94, 'irregular.']]}   # palavra embolada: tempo pela energia
PALAVRAS_ANTES = {'A50': [[50.98, 51.14, 'Isso.']]}       # "Isso." baixinho logo depois do entrevistador
def f(t): return int(round(t * FPS))
def q(t): return f(t) / FPS

# ---------------- 1) FALA
# (id, a, b, quem, [pausas cortadas (a, b)])   quem: 'E' entrevistador (fora de quadro), 'L' advogado
TRECHOS = [
    ('Q',  1.52, 14.80, 'E', [(12.34, 12.90)]),                                      # entrevistador: a pergunta que abre o video
    ('A1', 14.86, 17.74, 'L', []),                                                   # resposta: a duvida e importante
    ('A2', 17.74, 32.06, 'L', [(20.34, 20.52), (25.31, 25.62), (26.83, 26.98), (30.95, 31.48)]), # caso 1: o problema foi com o passageiro
    ('A3', 32.30, 43.86, 'L', [(34.06, 34.28)]),                                     # caso 2: o erro foi da empresa
    ('A4', 44.12, 45.50, 'L', []),                                                   # a conclusao, seca (vira enfase)
    ('I',  46.66, 50.96, 'E', [(48.46, 48.95)]),                                     # entrevistador: a segunda pergunta
    ('A5', 50.96, 59.72, 'L', [(56.03, 56.47)]),                                     # resposta: ate onde vai a responsabilidade
    ('A6', 60.56, 65.52, 'L', []),                                                   # ressalva
    ('A7', 65.52, 69.74, 'L', []),                                                   # o que a empresa tem que fazer
    ('A8', 69.74, 74.00, 'L', [(72.45, 72.62)]),                                     # fecho
]
# CARTOES pretos com o numero (vocabulario do Reels de referencia da GMB): depois do trecho indicado, antes do seguinte
CARTOES = {}   # vazio de proposito: numero grande em tela preta foi reprovado (corte direto entre os casos)

# VARIANTE da pergunta do entrevistador:  VAR=A voz real dele | VAR=B tipografia em tela cheia (sem voz) | VAR=C voz de IA natural
VOZ_IA_SRC = 'audio/voz_ia/pergunta.mp3'   # Larissa Melo (Magnific 461, eleven_v4), as duas perguntas numa geracao so
PERGUNTAS = {   # no lugar dos trechos Q e I (variantes B e C), antes do trecho indicado
    'Q': dict(antes='A1', ia=(0.0, 6.62), tipo=[
        (0.00, 2.75, [('Minha mala não chegou', 'l'), ('na esteira do', 'l'), ('aeroporto.', 'G')]),
        (2.75, 5.70, [('Quem tem que', 'l'), ('resolver é a', 'l'), ('companhia', 'G'), ('aérea?', 'G')])]),
    'I': dict(antes='A5', ia=(6.80, 10.62), tipo=[
        (0.00, 3.40, [('E se ninguém', 'l'), ('achar a mala, eu', 'l'), ('recebo?', 'G')])]),
}
if VAR != 'A':
    TRECHOS = [t for t in TRECHOS if t[0] not in PERGUNTAS]
INSERCOES = {}

PECAS = []   # pedaços contínuos da fala: dict(id, a, b, quem, T=inicio na saida)
_T = 0.0
for tid, a, b, quem, cortes in TRECHOS:
    for pid, pg in PERGUNTAS.items():
        if VAR != 'A' and pg['antes'] == tid:
            dur = (pg['ia'][1] - pg['ia'][0]) if VAR == 'C' else pg['tipo'][-1][1]
            INSERCOES[pid] = dict(T=_T, dur=dur, **pg); _T += dur
    pts = [a]
    for x, y in cortes: pts += [x, y]
    pts.append(b)
    for k in range(0, len(pts), 2):
        pa, pb = pts[k], pts[k + 1]
        PECAS.append(dict(id=f'{tid}{k // 2}', trecho=tid, a=pa, b=pb, quem=quem, T=_T))
        _T += (pb - pa) / VEL
    if tid in CARTOES:
        CARTOES[tid] = dict(num=CARTOES[tid][0], T=_T, dur=CARTOES[tid][1])
        _T += CARTOES[tid]['dur']
FIM_FALA = _T

def saida(t, lado='ini'):
    """tempo do arquivo -> tempo de saida. Num trecho cortado, cola no pedaco seguinte (ini) ou no anterior (fim)."""
    for p in PECAS:   # numa fronteira entre dois pedacos: 'ini' fica com o pedaco que comeca ali, 'fim' com o que acaba ali
        dentro = (p['a'] - 1e-6 <= t < p['b'] - 1e-6) if lado == 'ini' else (p['a'] + 1e-6 < t <= p['b'] + 1e-6)
        if dentro:
            return p['T'] + (t - p['a']) / VEL
    if lado == 'ini':
        nxt = [p for p in PECAS if p['a'] > t]
        return nxt[0]['T'] if nxt else FIM_FALA
    prv = [p for p in PECAS if p['b'] < t]
    return prv[-1]['T'] + (prv[-1]['b'] - prv[-1]['a']) / VEL if prv else 0.0

# ---------------- 2) TOMADAS (tempo do arquivo)
# bruto: dict(z=(z0,z1), cc=(cx,cy) centro do recorte no quadro vertical, pancada=zoom extra que assenta, tremor=px)
# banco: dict(src, t0, cx, zoom=(z0,z1), lento (24/25 qps -> 29,97 com quadros novos), cor)
BR = lambda z, cc=(0.62, 0.47), **kw: dict(tipo='raw', z=z, cc=cc, **kw)
SB = lambda i, t0, cx, zoom=(1.03, 1.08), lento=True, **kw: dict(tipo='stock', src=f'stock/{i}.mp4', t0=t0, cx=cx, zoom=zoom, lento=lento, blur=False, **kw)
COR_BANCO = dict(alvo_meio=0.33, alvo_alto=0.70, sat=0.22)
TOMADAS = [
    # --- pergunta do entrevistador (o advogado ouvindo)
    (1.52, 3.90, 'abre',      BR((1.20, 1.30), (0.60, 0.50))),                       # a pergunta comeca (o advogado ouvindo)
    (3.90, 5.76, 'policia',   SB(3808490, 2.0, 0.80, cor=COR_BANCO)),                # imagem do que ele pergunta
    (5.76, 7.78, 'atrasado',  SB(2421183, 0.6, 0.456, cor=COR_BANCO)),               # imagem do que ele pergunta
    (7.78, 10.12, 'ouve1',    BR((1.55, 1.60))),                                     # advogado ouvindo
    (10.12, 12.34, 'ouve2',   BR((1.78, 1.82), (0.64, 0.46))),                       # advogado ouvindo, mais perto
    (12.90, 14.80, 'ouve3',   BR((1.35, 1.40), (0.60, 0.50))),                       # fim da pergunta
    # --- resposta
    (14.86, 16.02, 'r_abre',  BR((1.22, 1.26), (0.60, 0.50))),                       # a resposta comeca: entra o nome
    (16.02, 17.74, 'r_anal',  BR((1.55, 1.58))),                                     # corte de zoom na 2a frase
    (17.74, 19.80, 'c1',      BR((1.76, 1.80), (0.64, 0.46))),                       # caso 1
    (19.80, 22.50, 'fiscal',  SB(3808894, 0.3, 0.427, cor=dict(alvo_meio=0.32, alvo_alto=0.70, sat=0.32, mistura=0.8))), # imagem do caso 1
    (22.50, 25.31, 'policia2', SB(2748662, 3.2, 0.614, cor=COR_BANCO)),              # imagem do caso 1
    (25.62, 26.83, 'c1b',     BR((1.30, 1.33), (0.60, 0.50))),                       # volta pra ele
    (26.98, 28.54, 'c1b2',    BR((1.55, 1.58))),                                     # corte de zoom
    (28.54, 30.95, 'c1c',     BR((1.76, 1.80), (0.64, 0.46))),                       # corte de zoom
    (31.48, 32.06, 'c1d',     BR((1.30, 1.32), (0.60, 0.50))),                       # a palavra final do caso 1
    (32.30, 34.06, 'c2a',     BR((1.52, 1.56))),                                     # caso 2 (enquadramento diferente do plano anterior)
    (34.28, 37.26, 'c2b',     BR((1.74, 1.78), (0.64, 0.46))),                       # corte de zoom
    (37.26, 39.90, 'guiche',  SB(1833533, 1.5, 0.456, cor=dict(alvo_meio=0.36, alvo_alto=0.70, sat=0.24, mistura=0.5))), # imagem do caso 2
    (39.90, 41.90, 'corredor', SB(7780356, 8.6, 0.50, cor=dict(alvo_meio=0.36, alvo_alto=0.72, sat=0.24, mistura=0.6))), # imagem do caso 2
    (41.90, 43.86, 'perdeu',  SB(3037772, 4.8, 0.675, lento=False, cor=dict(alvo_meio=0.30, alvo_alto=0.80, sat=0.20, mistura=0.35))), # imagem do caso 2 + aviso de celular
    (44.12, 45.50, 'culpa',   BR((1.76, 1.80), (0.64, 0.46))),                       # a conclusao, com a enfase na tela
    (46.66, 48.46, 'pergunta2', BR((1.22, 1.27), (0.60, 0.50))),                     # entrevistador: 2a pergunta (advogado ouvindo)
    (48.95, 50.96, 'pergunta2b', BR((1.60, 1.64))),                                  # entrevistador: corte de zoom
    (50.96, 54.48, 'resp',    BR((1.30, 1.36), (0.60, 0.50))),                       # resposta
    (54.48, 56.03, 'resp2',   BR((1.50, 1.54))),                                     # corte de zoom
    (56.47, 59.72, 'destino', BR((1.76, 1.80), (0.64, 0.46))),                       # 2a enfase
    (60.56, 62.50, 'raiox',   SB(922719, 4.0, 0.50, cor=dict(alvo_meio=0.40, alvo_alto=0.72, sat=0.22, mistura=0.45))), # imagem da ressalva
    (62.50, 65.52, 'neces',   BR((1.28, 1.33), (0.60, 0.50))),                       # volta pra ele
    (65.52, 67.66, 'instr',   BR((1.48, 1.52))),                                     # corte de zoom
    (67.66, 69.74, 'instr2',  BR((1.76, 1.80), (0.64, 0.46))),                       # corte de zoom
    (69.74, 72.45, 'fecho',   BR((1.30, 1.36), (0.60, 0.50))),                       # fecho
    (72.62, 74.00, 'responde', BR((1.74, 1.80), (0.64, 0.46))),                      # ultima frase, no fechado
]
LOGO = dict(src='stock/GMB_logo.mp4', t0=1.05, dur=3.10)

# ---------------- 3) PLANOS na saida (cada tomada do bruto vira um plano por pedaco de fala)
PLANOS = []
def _add(p): PLANOS.append(p); return p
_FORA = [(1.52, 14.80), (46.66, 50.96)] if VAR != 'A' else []   # trechos do entrevistador que sairam (B e C)
for a, b, nome, sp in TOMADAS:
    if any(x - 0.01 <= a and b <= y + 0.01 for x, y in _FORA): continue
    if sp['tipo'] == 'raw':
        for pc in PECAS:
            x, y = max(a, pc['a']), min(b, pc['b'])
            if y - x < 0.02: continue
            ini, fim = q(saida(x)), q(saida(y, 'fim'))
            _add(dict(id=f'{VERSAO}_{nome}_{pc["id"]}', tomada=nome, ini=ini, fim=fim, src=RAW, t0=x, vel=VEL, **sp))
    else:
        ini, fim = q(saida(a)), q(saida(b, 'fim'))
        _add(dict(id=f'{VERSAO}_{nome}', tomada=nome, ini=ini, fim=fim, **sp))
for tid, c in CARTOES.items():
    _add(dict(id=f'{VERSAO}_cartao{c["num"]}', tomada=f'cartao{c["num"]}', ini=q(c['T']), fim=q(c['T'] + c['dur']), tipo='preto', src=RAW))
# perguntas inseridas: B = fundo do proprio plano desfocado e escuro (a tipografia vem na camada); C = ele ouvindo + banco
OUVINDO = {'Q': [(1.52, 1.20), (10.12, 1.60)], 'I': [(46.66, 1.22), (48.95, 1.55)]}
for pid, ins in INSERCOES.items():
    T0, D = ins['T'], ins['dur']
    if VAR == 'B':
        _add(dict(id=f'{VERSAO}_tipo{pid}', tomada=f'tipo{pid}', ini=q(T0), fim=q(T0 + D), tipo='raw', src=RAW, t0=OUVINDO[pid][0][0],
                  vel=1.0, z=(1.25, 1.30), cc=(0.60, 0.50), desfoca=True, sem_cor=True))
    elif pid == 'Q':   # C: a pergunta em 4 planos (ele ouvindo / imagem / imagem / ele ouvindo), corte no comeco de cada pedaco da frase
        cortes = [0.0, 0.95, 2.40, 3.55, D]
        specs = [dict(tipo='raw', src=RAW, t0=1.52, vel=1.0, z=(1.20, 1.28), cc=(0.60, 0.50)),
                 SB(3808490, 2.0, 0.80, cor=COR_BANCO), SB(2421183, 0.6, 0.456, cor=COR_BANCO),
                 dict(tipo='raw', src=RAW, t0=10.12, vel=1.0, z=(1.60, 1.66), cc=(0.62, 0.47))]
        for k, sp in enumerate(specs):
            _add(dict(id=f'{VERSAO}_iaQ{k}', tomada=f'iaQ{k}', ini=q(T0 + cortes[k]), fim=q(T0 + cortes[k + 1]), **sp))
    else:              # C: a 2a pergunta, curta: 2 planos dele ouvindo
        meio = 1.90
        _add(dict(id=f'{VERSAO}_iaI0', tomada='iaI0', ini=q(T0), fim=q(T0 + meio), tipo='raw', src=RAW, t0=46.66, vel=1.0, z=(1.22, 1.27), cc=(0.60, 0.50)))
        _add(dict(id=f'{VERSAO}_iaI1', tomada='iaI1', ini=q(T0 + meio), fim=q(T0 + D), tipo='raw', src=RAW, t0=48.95, vel=1.0, z=(1.55, 1.60), cc=(0.62, 0.47)))
PLANOS.sort(key=lambda p: p['ini'])
# emenda: cada plano vai ate o inicio do seguinte (sem buraco de 1 quadro por arredondamento)
for k in range(len(PLANOS) - 1):
    PLANOS[k]['fim'] = PLANOS[k + 1]['ini']
FIM_FALA_Q = q(FIM_FALA)
_add(dict(id=f'{VERSAO}_logo', tomada='logo', ini=FIM_FALA_Q, fim=q(FIM_FALA_Q + LOGO['dur']), tipo='stock', src=LOGO['src'],
          t0=LOGO['t0'], cx=0.5, zoom=(1.0, 1.0), lento=True, blur=False, sem_cor=True))
FIM = PLANOS[-1]['fim']

def plano_de(nome):
    return [p for p in PLANOS if p['tomada'] == nome]
def ini_de(nome): return plano_de(nome)[0]['ini']
def fim_de(nome): return plano_de(nome)[-1]['fim']

# ---------------- 4) FALAS (pra trilha abaixar) e LEGENDA palavra a palavra
FALAS = []
for pc in PECAS:
    a, b = pc['T'], pc['T'] + (pc['b'] - pc['a']) / VEL
    if FALAS and a - FALAS[-1][1] < 0.35: FALAS[-1][1] = b
    else: FALAS.append([a, b])
PALAVRAS = []   # (ini, fim, palavra, quem) na saida; vem de transcripts/palavras_pecas.json (src/palavras.py)
_PW = 'transcripts/palavras_pecas.json'
if os.path.exists(_PW):
    _pw = json.load(open(_PW, encoding='utf-8'))
    for pc in PECAS:
        for x, y, w in _pw.get(pc['id'], []):
            PALAVRAS.append((pc['T'] + (x - pc['a']) / VEL, pc['T'] + (y - pc['a']) / VEL, w, pc['quem']))
# ---------------- 5) TEXTO (no estilo do Reels de referencia da GMB: branco, sobrio, sem contorno, sem cor)
# legenda do advogado: frase curta em branco (Poppins Bold), no peito; legenda do ENTREVISTADOR: italico serifado digitado
# ENFASE: caixa alta branca, digitada letra a letra, no lugar da legenda (como no Reels de referencia)
ENFASE = [
    (ini_de('culpa'), fim_de('culpa') + 0.45, ['A EMPRESA', 'TEM QUE PAGAR.']),
    (q(saida(57.08)), fim_de('destino') + 0.20, ['GUARDE', 'O COMPROVANTE.']),
]
SEM_LEGENDA = [(a, b) for a, b, _ in ENFASE]
VOZ_IA = []   # (inicio na saida, src, a, b) — variante C
TIPOS = []    # (ini, fim, linhas) — variante B
if VAR == 'C':
    _lj = 'transcripts/pergunta_palavras.json'   # python src/ouvido.py audio/voz_ia/pergunta.mp3 grava este arquivo
    _lw = json.load(open(_lj, encoding='utf-8')) if os.path.exists(_lj) else []
    for pid, ins in INSERCOES.items():
        a0, b0 = ins['ia']
        VOZ_IA.append((ins['T'], VOZ_IA_SRC, a0, b0))
        FALAS.append([ins['T'], ins['T'] + b0 - a0])
        for x, y, w in _lw:
            if a0 - 0.02 <= x and y <= b0 + 0.05: PALAVRAS.append((ins['T'] + x - a0, ins['T'] + y - a0, w, 'E'))
    FALAS.sort(); PALAVRAS.sort()
if VAR == 'B':
    for pid, ins in INSERCOES.items():
        for x, y, linhas in ins['tipo']:
            TIPOS.append((ins['T'] + x, ins['T'] + y, linhas))
NOME = (ini_de('r_abre') + 0.25, fim_de('r_anal') - 0.10, 'Dr. Fulano de Tal', 'Direito do Viajante | GMB Advogados')
NOTIF = (ini_de('perdeu') + 0.25, fim_de('perdeu'), 'Embarque encerrado', 'O portão do seu voo foi fechado.', 'COMPANHIA AÉREA')   # aviso do celular, como os balões da referência
FLASH = [PLANOS[-1]['ini']]   # so a entrada do logo (cartao branco)
FIM_TEXTOS = (PLANOS[-1]['ini'] + 0.55, FIM, '@gmb.advogados', 'Salve e mande pra quem vai viajar')
LETREIROS = [(a, b, None, [[(w, None) for w in l.split()] for l in ls]) for a, b, ls in ENFASE]   # pra revisa.py medir o tempo de leitura

# ---------------- 6) SOM (banco grátis do Magnific) e TRILHA: discreto
M = 'audio/musica/5942.mp3'   # Luxury Trap, elegante; uma passada so
SFX = []
def sx(i, t, lufs, dur=None, a=0.0, **kw):
    SFX.append(dict(src=f'audio/sfx/{i}.mp3', t=t, a=a, dur=dur or 1.2, lufs=lufs, **kw))
for tid, c in CARTOES.items():
    sx(843, q(c['T']) - 0.25, -31, 1.2)                         # whoosh suave no cartao do numero
sx(5384, ini_de('fiscal'), -36, 1.9)                            # scanner do raio-x, la no fundo
sx(1349, ini_de('guiche'), -37, 4.6)                            # ambiente de aeroporto com aviso de embarque, la no fundo
sx(3421, NOTIF[0], -31, 1.2)                                    # som de notificacao no aviso do celular
MUSICA = [dict(src=M, m=12.0, ini=0.0, fim=FIM)]
LEGENDAS = []   # a legenda e conferida pela re-transcricao (src/retranscreve.py)

if __name__ == '__main__':
    for p in PLANOS:
        print(f"{p['id']:<26} {p['ini']:6.2f}-{p['fim']:6.2f} ({p['fim'] - p['ini']:4.2f}s) {p['tipo']:5} {p.get('src', '')[-14:]} t0={p.get('t0', 0):.2f} z={p.get('z', p.get('zoom'))}")
    print('fala acaba em', round(FIM_FALA, 2), '| fim', round(FIM, 2), '| pecas', len(PECAS), '| palavras', len(PALAVRAS))
