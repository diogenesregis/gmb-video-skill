# MODELO "CONVERSA EM QUADRO": dois takes, as duas pessoas em quadro. Os numeros sao os do Reels aprovado; nomes e textos sao de exemplo.
# Um associado conta o caso no take dele (E); o advogado responde no outro (V).
# Diferente do modelo "entrevista" (edl_modelo.py, entrevistador fora de quadro):
#   - TAKES = {'E': ..., 'V': ...}; cada trecho diz de qual take vem: (id, take, a, b, quem, [pausas cortadas]);
#   - quem: 'L' advogado, 'L2' quem conta o caso -> os dois com a legenda normal (nada de italico: os dois aparecem falando);
#   - camera na mao: o recorte segue o rosto (rode antes: python src/rosto.py trechos/<take>.mov  -> transcripts/rosto_<take>.json);
#   - BR(z, desloca=(dx, dy)) empurra o recorte (ex.: tirar o ombro de quem esta em primeiro plano);
#   - reacoes de quem escuta: CUT(take, t0, z) num trecho CALADO de verdade (boca fechada, sem beber, sem rir);
#     NUNCA do fim da gravacao (a pessoa posando esperando o 'corta': reprovado);
#   - imagens de banco no Brasil: dinheiro em REAL e tela de app em PORTUGUES (src/tela_celular.py troca tela em ingles).
# Rodar de dentro de edit/:  python src/planos_par.py
import os, sys, json
sys.path.insert(0, 'src')
FPS = 30000 / 1001
VAR = os.environ.get('VAR', 'A')
VERSAO = 'P4' + VAR
VEL = 1.12
TAKES = {'E': 'trechos/T0001_0_44.mov', 'V': 'trechos/T0002_0_128.mov'}
RAW = TAKES['V']
RAW_COR = {'E': (11.5, 30.4), 'V': (1.5, 86.9)}   # trecho de cada take usado pra medir a cor (uma LUT por take)
COR_PELE = {'V': dict(luma=0.493, sat=0.303, rgb=(0.633, 0.454, 0.444), meio=1.3)}   # a pele do advogado dos videos de golpe; take fora daqui usa a cor do quadro (references/identidade-visual.md, Cor)
PALAVRAS_FORCA, PALAVRAS_ANTES = {}, {}
def f(t): return int(round(t * FPS))
def q(t): return f(t) / FPS

# ---------------- 1) FALA: (id, take, a, b, quem, [pausas cortadas])   quem: 'L' advogado, 'L2' quem conta o caso (os dois em quadro)
TRECHOS = [
    ('E1', 'E', 11.55, 30.45, 'L2', [(23.15, 23.90)]),                               # quem conta o caso: o que aconteceu com a cliente
    ('V1', 'V', 1.40, 2.85, 'L', []),                                                # advogado: a primeira reacao, curta
    ('V2', 'V', 5.86, 20.95, 'L', [(11.76, 11.98)]),                                 # como o golpe funciona
    ('V3', 'V', 24.10, 33.50, 'L', []),                                              # a 1a prova
    ('V5', 'V', 42.10, 55.06, 'L', []),                                              # a 2a prova
    ('V6', 'V', 61.60, 70.40, 'L', [(64.38, 64.68)]),                                # a 3a prova
    ('V7', 'V', 77.28, 87.10, 'L', []),                                              # fecho: o caso tem solucao
]
CARTOES, INSERCOES, PERGUNTAS = {}, {}, {}
PECAS = []
_T = 0.0
for tid, tk, a, b, quem, cortes in TRECHOS:
    pts = [a]
    for x, y in cortes: pts += [x, y]
    pts.append(b)
    for k in range(0, len(pts), 2):
        PECAS.append(dict(id=f'{tid}{k // 2}', trecho=tid, take=tk, src=TAKES[tk], a=pts[k], b=pts[k + 1], quem=quem, T=_T))
        _T += (pts[k + 1] - pts[k]) / VEL
FIM_FALA = _T

def saida(take, t, lado='ini'):
    """tempo do arquivo (de um take) -> tempo de saida; num trecho cortado cola no pedaco seguinte (ini) ou anterior (fim)"""
    ps = [p for p in PECAS if p['take'] == take]
    for p in ps:
        dentro = (p['a'] - 1e-6 <= t < p['b'] - 1e-6) if lado == 'ini' else (p['a'] + 1e-6 < t <= p['b'] + 1e-6)
        if dentro: return p['T'] + (t - p['a']) / VEL
    if lado == 'ini':
        nxt = [p for p in ps if p['a'] > t]
        return nxt[0]['T'] if nxt else FIM_FALA
    prv = [p for p in ps if p['b'] < t]
    return prv[-1]['T'] + (prv[-1]['b'] - prv[-1]['a']) / VEL if prv else 0.0

# ---------------- 2) ROSTO (camera na mao): centro do recorte no inicio e no fim de cada plano
_ROSTO = {}
def rosto(take, t0, t1):
    if take not in _ROSTO:
        nome = os.path.basename(TAKES[take]).split('_')[0]
        _ROSTO[take] = json.load(open(f'transcripts/rosto_{nome}.json', encoding='utf-8'))
    pts = [p for p in _ROSTO[take] if t0 - 0.1 <= p[0] <= t1 + 0.1 and p[1] == p[1]]
    if not pts: pts = [min(_ROSTO[take], key=lambda p: abs(p[0] - t0))]
    xs = sorted(p[1] for p in pts); ys = sorted(p[2] for p in pts)
    return xs[len(xs) // 2], ys[len(ys) // 2]
def centro(take, t0, t1, z):
    """rosto um pouco acima do centro (olhos no terço de cima); comeco e fim medidos em 0,6 s"""
    (x0, y0), (x1, y1) = rosto(take, t0, min(t1, t0 + 0.6)), rosto(take, max(t0, t1 - 0.6), t1)
    sobe = 0.10 / z
    return (round(x0, 4), round(y0 + sobe, 4)), (round(x1, 4), round(y1 + sobe, 4))

# ---------------- 3) TOMADAS: (take da fala, a, b, nome, spec)
BR = lambda z, **kw: dict(tipo='raw', z=z, rosto=True, **kw)
SB = lambda i, t0, cx, zoom=(1.03, 1.08), lento=True, **kw: dict(tipo='stock', src=f'stock/{i}.mp4', t0=t0, cx=cx, zoom=zoom, lento=lento, blur=False, **kw)
CUT = lambda tk, t0, z, **kw: dict(tipo='raw', src=TAKES[tk], t0=t0, vel=1.0, z=z, rosto_take=tk, **kw)   # reacao calada (cobertura)
COR_BANCO = dict(alvo_meio=0.33, alvo_alto=0.70, sat=0.22)
TOMADAS = [
    # --- quem conta o caso
    ('E', 11.55, 14.98, 'e_abre',    BR((1.25, 1.32))),                              # comeca a contar o caso
    ('E', 14.98, 19.10, 'celular',   SB(9793441, 0.4, 0.33, lento=False, cor=dict(alvo_meio=0.30, alvo_alto=0.66, sat=0.24, mistura=0.7))), # imagem: a vitima ao telefone (com o aviso LIGACAO por cima)
    ('E', 19.10, 23.15, 'e_fecha',   BR((1.76, 1.80), desloca=(0.02, 0.0))),         # mais fechado: o ombro de quem esta em primeiro plano quase some
    ('E', 23.90, 26.70, 'e_caso',    BR((1.30, 1.36), desloca=(0.03, 0.0))),         # continua ele, com corte de zoom (nunca reacao do fim da gravacao)
    ('E', 26.70, 30.45, 'deposito',  SB('2412139n', 0.5, 0.50, cor=dict(alvo_meio=0.30, alvo_alto=0.66, sat=0.22, mistura=0.7))), # imagem: a transferencia sendo feita
    # --- o advogado responde
    ('V', 1.40, 2.85, 'ja_vi',       BR((1.62, 1.66))),                              # advogado: 1a frase, entra o nome
    ('V', 5.86, 8.10, 'v_golpe',     BR((1.25, 1.30))),                              # corte de zoom
    ('V', 8.10, 11.76, 'v_falso',    BR((1.70, 1.76))),                              # corte de zoom
    ('V', 11.98, 15.50, 'dados',     SB(10422982, 0.5, 0.45, cor=COR_BANCO)),        # imagem: o golpista no celular
    ('V', 15.50, 17.95, 'vulneravel', BR((1.40, 1.45))),                             # volta pra ele
    ('V', 17.95, 20.95, 'vulneravel2', BR((1.72, 1.78))),                            # corte de zoom
    ('V', 24.10, 27.40, 'prova1',   BR((1.25, 1.30))),                              # a 1a prova
    ('V', 27.40, 29.10, 'prova1b',  BR((1.72, 1.78))),                              # 1a enfase
    ('V', 29.10, 30.80, 'e_ouve1',   CUT('V', 105.6, (1.35, 1.40))),                 # reacao CALADA de quem escuta
    ('V', 30.80, 33.50, 'prova1c',    BR((1.65, 1.70))),                              # volta pra ele
    ('V', 42.10, 45.30, 'conta',     BR((1.30, 1.35))),                              # a 2a prova
    ('V', 45.30, 48.70, 'conta2',    BR((1.70, 1.76))),                              # corte de zoom
    ('V', 48.70, 53.10, 'pulveriza', SB('6664432pt', 0.0, 0.473, zoom=(1.0, 1.03), cor=COR_BANCO)), # imagem: dois celulares (telas trocadas por portugues, src/tela_celular.py)
    ('V', 53.10, 55.06, 'saque',     SB(4362188, 2.0, 0.30, cor=dict(alvo_meio=0.30, alvo_alto=0.66, sat=0.22, mistura=0.7))), # imagem: notas de real
    ('V', 61.60, 64.38, 'banco',     BR((1.30, 1.36))),                              # a 3a prova
    ('V', 64.68, 66.40, 'prova3b',   BR((1.72, 1.78))),                              # corte de zoom
    ('V', 66.40, 70.40, 'prova3c',    BR((1.30, 1.35))),                              # 2a enfase
    ('V', 77.28, 78.40, 'resolver',  BR((1.40, 1.45))),                              # fecho
    ('V', 78.40, 80.20, 'e_ouve2', CUT('V', 124.5, (1.40, 1.45))),                 # reacao CALADA de quem escuta
    ('V', 80.20, 83.10, 'fecho1', BR((1.72, 1.78))),                            # corte de zoom
    ('V', 83.10, 87.10, 'fecho2', BR((1.30, 1.36))),                             # ultima frase
]
LOGO = dict(src='stock/GMB_logo.mp4', t0=1.05, dur=3.10)

# ---------------- 4) PLANOS na saida
PLANOS = []
def _add(p): PLANOS.append(p); return p
for tk, a, b, nome, sp in TOMADAS:
    if sp['tipo'] == 'raw' and sp.get('rosto'):        # o proprio take falando, sincronizado com a fala
        for pc in PECAS:
            if pc['take'] != tk: continue
            x, y = max(a, pc['a']), min(b, pc['b'])
            if y - x < 0.02: continue
            ini, fim = q(saida(tk, x)), q(saida(tk, y, 'fim'))
            c0, c1 = centro(tk, x, y, sp['z'][0])
            dx, dy = sp.get('desloca', (0.0, 0.0)); c0, c1 = (c0[0] + dx, c0[1] + dy), (c1[0] + dx, c1[1] + dy)
            _add(dict(id=f'{VERSAO}_{nome}_{pc["id"]}', tomada=nome, ini=ini, fim=fim, src=TAKES[tk], t0=x, vel=VEL, cc=c0, cc1=c1,
                      **{k: v for k, v in sp.items() if k not in ('rosto', 'desloca')}))
    else:
        ini, fim = q(saida(tk, a)), q(saida(tk, b, 'fim'))
        p = dict(id=f'{VERSAO}_{nome}', tomada=nome, ini=ini, fim=fim, **sp)
        if sp.get('rosto_take'):                        # reacao calada: centro pelo rosto no trecho usado
            dur = (fim - ini) * sp.get('vel', 1.0)
            p['cc'], p['cc1'] = centro(sp['rosto_take'], sp['t0'], sp['t0'] + dur, sp['z'][0])
        _add(p)
PLANOS.sort(key=lambda p: p['ini'])
for k in range(len(PLANOS) - 1):
    PLANOS[k]['fim'] = PLANOS[k + 1]['ini']
FIM_FALA_Q = q(FIM_FALA)
_add(dict(id=f'{VERSAO}_logo', tomada='logo', ini=FIM_FALA_Q, fim=q(FIM_FALA_Q + LOGO['dur']), tipo='stock', src=LOGO['src'],
          t0=LOGO['t0'], cx=0.5, zoom=(1.0, 1.0), lento=True, blur=False, sem_cor=True))
FIM = PLANOS[-1]['fim']
def plano_de(nome): return [p for p in PLANOS if p['tomada'] == nome]
def ini_de(nome): return plano_de(nome)[0]['ini']
def fim_de(nome): return plano_de(nome)[-1]['fim']

# ---------------- 5) FALAS e LEGENDA
FALAS = []
for pc in PECAS:
    a, b = pc['T'], pc['T'] + (pc['b'] - pc['a']) / VEL
    if FALAS and a - FALAS[-1][1] < 0.35: FALAS[-1][1] = b
    else: FALAS.append([a, b])
PALAVRAS = []
_PW = 'transcripts/palavras_pecas.json'
if os.path.exists(_PW):
    _pw = json.load(open(_PW, encoding='utf-8'))
    for pc in PECAS:
        for x, y, w in _pw.get(pc['id'], []):
            PALAVRAS.append((pc['T'] + (x - pc['a']) / VEL, pc['T'] + (y - pc['a']) / VEL, w, pc['quem']))

# ---------------- 6) TEXTO
ENFASE = [
    (q(saida('V', 27.40)), fim_de('prova1b'), ['O BANCO NUNCA', 'PEDE SENHA.']),
    (q(saida('V', 66.74)), fim_de('prova3c'), ['GUARDE', 'AS PROVAS.']),   # acaba no corte: a 1a frase do trecho seguinte tem legenda
]
SEM_LEGENDA = [(a, b) for a, b, _ in ENFASE]
NOME = (ini_de('ja_vi') + 0.10, fim_de('v_golpe') - 0.10, 'Dr. Fulano de Tal', 'Golpes e fraudes bancárias | GMB Advogados')
NOTIF = (q(saida('E', 15.20)), fim_de('celular') + 0.05, 'Gerente do Banco', 'Número desconhecido', 'LIGAÇÃO')
FLASH = [PLANOS[-1]['ini']]
FIM_TEXTOS = (PLANOS[-1]['ini'] + 0.55, FIM, '@gmb.advogados', 'Mande pra quem precisa saber disso')
TIPOS, VOZ_IA = [], []
LETREIROS = [(a, b, None, [[(w, None) for w in l.split()] for l in ls]) for a, b, ls in ENFASE]
LEGENDAS = []

# ---------------- 7) SOM e TRILHA (discretos)
M = 'audio/musica/5942.mp3'
SFX = []
def sx(i, t, lufs, dur=None, a=0.0, **kw):
    SFX.append(dict(src=f'audio/sfx/{i}.mp3', t=t, a=a, dur=dur or 1.2, lufs=lufs, **kw))
sx(4960, NOTIF[0] - 0.05, -31, 2.2)    # celular vibrando na ligação do falso gerente
sx(3211, FLASH[0] - 0.02, -27, 1.2)    # swoosh pro logo
MUSICA = [dict(src=M, m=12.0, ini=0.0, fim=FIM)]

if __name__ == '__main__':
    for p in PLANOS:
        print(f"{p['id']:<24} {p['ini']:6.2f}-{p['fim']:6.2f} ({p['fim'] - p['ini']:4.2f}s) {p['tipo']:5} {str(p.get('src', ''))[-16:]} t0={p.get('t0', 0):.2f} z={p.get('z', p.get('zoom'))} cc={p.get('cc')}")
    print('fala acaba em', round(FIM_FALA, 2), '| fim', round(FIM, 2), '| pecas', len(PECAS), '| palavras', len(PALAVRAS))
