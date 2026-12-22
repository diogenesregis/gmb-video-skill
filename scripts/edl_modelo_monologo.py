# MODELO "MONOLOGO COM SUSPENSE" (base: Reels aprovado em 22/12/2026): o advogado sozinho, falando pra camera no tripe.
# Copiado pra edit/src/edl.py pelo projeto_novo.py. O TEXTO, OS NOMES E OS TELEFONES DAQUI SAO INVENTADOS; os numeros (zoom, luz, cor, som) sao os aprovados.
#   ABERTURA  = suspense: a cada batida da frase a camera fecha no rosto e uma luz do escritorio apaga; no fim, escuro; a luz volta e o video abre (src/abertura.py)
#   COR_PELE  = cor ancorada na pele do rosto. O numero e DE CADA PESSOA (tabela em references/identidade-visual.md, Cor)
#   CAMERA_FIXA = recorte travado, zoom de no maximo 0,02 por segundo (mais que isso, ou seguir o rosto, faz a tela tremer)
#   TELA(id)  = conversa de WhatsApp fiel ao app, cada mensagem chega quando ele fala (CHATS, src/whatsapp)
#   banco por cima da fala onde ele gaguejou: corta no som E tira a boca dele da tela
# ORDEM (de dentro de edit/):  trechos -> ouvido -> ESPINHA -> espinha -> TRECHOS e TEXTO -> rosto -> tempos -> TOMADAS e batidas -> whatsapp/grava -> planos_par -> cor_planos -> monta cor -> camada -> mix -> monta final
import os, sys, json
sys.path.insert(0, 'src')
FPS = 30000 / 1001
TEMA = 'BOLETO FALSO'          # vai no nome dos arquivos entregues
VAR = os.environ.get('VAR', 'A')
VERSAO = 'P0' + VAR            # P<numero do card> + versao
VEL = 1.12
TAKES = {'D': 'trechos/T0001_0_40.mov', 'C': 'trechos/T0002_0_6.mov'}   # D = a fala; C = o take curto com o pedido de contato
RAW = TAKES['D']
RAW_COR = {'D': (1.5, 36.0), 'C': (1.0, 4.4)}
# cor ancorada na PELE (medida com src/pele.py nos videos aprovados). A grade por percentis deixou o rosto branco demais.
# Este numero e do advogado dos videos de GOLPE. Outra pessoa: troque pelo dela (references/identidade-visual.md, Cor) ou ponha COR_PELE = None.
COR_PELE = dict(luma=0.493, sat=0.303, rgb=(0.633, 0.454, 0.444), meio=1.3)
PALAVRAS_TROCA = {}            # {'E0': {'assim...': 'assim:'}}   troca so na legenda
def f(t): return int(round(t * FPS))
def q(t): return f(t) / FPS
VEL_T = {'A': 1.0}             # a frase da ABERTURA vai na velocidade dele (suspense nao combina com fala acelerada)
RESPIRO = {'A': 10 / FPS}      # quadros de escuro e silencio depois da frase, antes de a luz voltar

# ---------------- 1) FALA
# entrada do src/espinha.py: (id, take, inicio e fim APROXIMADOS, o que ele fala). Ele acha o silencio de verdade e devolve as linhas de TRECHOS.
ESPINHA = [
    ('A', 'D', 1.2, 5.4, 'Eu vou mostrar o detalhe que quase todo mundo ignora antes de pagar um boleto.'),
    ('B', 'D', 7.2, 11.6, 'Eu sou advogado especialista em fraudes bancárias. Meu nome é Fulano de Tal.'),
    ('C', 'D', 12.5, 15.5, 'O golpista não escolhe a vítima por acaso.'),
    ('D', 'D', 16.2, 19.4, 'Ele já sabe o seu nome.'),
    ('E', 'D', 20.3, 26.3, 'Aí chega uma mensagem assim: Olá! Segue a segunda via do seu boleto. Ele vence hoje.'),
    ('F', 'D', 27.1, 31.7, 'Antes de pagar, confira o nome de quem vai receber o dinheiro.'),
    ('G', 'D', 32.2, 36.2, 'Na dúvida, não pague. Ligue para o número oficial do seu banco.'),
    ('O', 'C', 1.0, 4.4, 'Se isso aconteceu com você, me chame aqui que eu te ajudo.'),
]
# (id, take, a, b, quem, [pausas cortadas])   todo corte cai no silencio de verdade; confira em src/espectro.py antes e em src/espectro_cortes.py depois
TRECHOS = [
    ('A', 'D', 1.20, 5.4042, 'L', []),                  # 126 quadros inteiros: o escuro comeca no quadro certo
    ('B', 'D', 7.00, 11.60, 'L', [(9.90, 10.05)]),      # comeca 0,2 s ANTES da voz: e onde a camera abre
    ('C', 'D', 12.50, 15.50, 'L', []),
    ('D', 'D', 16.20, 19.40, 'L', []),                  # frase forte: fica com as pausas dele
    ('E', 'D', 20.30, 26.30, 'L', [(22.50, 22.70)]),
    ('F', 'D', 27.10, 31.70, 'L', [(29.30, 29.85)]),    # sai a gagueira ('o nome de... de quem'): coberta com imagem de banco
    ('G', 'D', 32.20, 36.20, 'L', [(33.62, 33.80)]),
    ('O', 'C', 1.00, 4.40, 'L', []),
]
# texto da legenda (revisado). ~palavra = ele fala, mas nao vai pra legenda. O TEMPO de cada palavra vem do som (src/tempos.py)
TEXTO = {t[0]: t[4] for t in ESPINHA}
CARTOES, INSERCOES, PERGUNTAS = {}, {}, {}
PECAS = []
_T = 0.0
for tid, tk, a, b, quem, cortes in TRECHOS:
    pts = [a]; v_ = VEL_T.get(tid, VEL)
    for x, y in cortes: pts += [x, y]
    pts.append(b)
    for k in range(0, len(pts), 2):
        PECAS.append(dict(id=f'{tid}{k // 2}', trecho=tid, take=tk, src=TAKES[tk], a=pts[k], b=pts[k + 1], quem=quem, T=_T, vel=v_))
        _T += (pts[k + 1] - pts[k]) / v_
    _T += RESPIRO.get(tid, 0.0)
FIM_FALA = _T
def saida(take, t, lado='ini'):
    """tempo do arquivo (de um take) -> tempo de saida; num trecho cortado cola no pedaco seguinte (ini) ou anterior (fim)"""
    ps = [p for p in PECAS if p['take'] == take]
    for p in ps:
        dentro = (p['a'] - 1e-6 <= t < p['b'] - 1e-6) if lado == 'ini' else (p['a'] + 1e-6 < t <= p['b'] + 1e-6)
        if dentro: return p['T'] + (t - p['a']) / p['vel']
    if lado == 'ini':
        nxt = [p for p in ps if p['a'] > t]
        return nxt[0]['T'] if nxt else FIM_FALA
    prv = [p for p in ps if p['b'] < t]
    return prv[-1]['T'] + (prv[-1]['b'] - prv[-1]['a']) / prv[-1]['vel'] if prv else 0.0

# ---------------- 2) ROSTO (python src/rosto.py trechos/<take>.mov, um por take)
_ROSTO = {}
def rosto(take, t0, t1):
    if take not in _ROSTO:
        arq = f"transcripts/rosto_{os.path.basename(TAKES[take]).split('_')[0]}.json"
        if not os.path.exists(arq): raise SystemExit(f'falta {arq}: rode antes  python src/rosto.py {TAKES[take]}')
        _ROSTO[take] = json.load(open(arq, encoding='utf-8'))
    pts = [p for p in _ROSTO[take] if t0 - 0.1 <= p[0] <= t1 + 0.1 and p[1] == p[1]]
    if not pts: pts = [min(_ROSTO[take], key=lambda p: abs(p[0] - t0))]
    xs = sorted(p[1] for p in pts); ys = sorted(p[2] for p in pts)
    return xs[len(xs) // 2], ys[len(ys) // 2]
CAMERA_FIXA = True             # tripe: o recorte fica TRAVADO no plano (mediana do rosto). Camera na mao: False
def centro(take, t0, t1, z):
    (x0, y0), (x1, y1) = rosto(take, t0, min(t1, t0 + 0.6)), rosto(take, max(t0, t1 - 0.6), t1)
    if CAMERA_FIXA: x0, y0 = rosto(take, t0, t1); x1, y1 = x0, y0
    sobe = 0.10 / z
    return (round(x0, 4), round(y0 + sobe, 4)), (round(x1, 4), round(y1 + sobe, 4))

# ---------------- 3) TOMADAS: (take da fala, a, b, nome, spec). Os cortes de imagem caem no comeco REAL das frases (src/tempos.py)
BR = lambda z, **kw: dict(tipo='raw', z=z, rosto=True, **kw)
SB = lambda i, t0, cx, zoom=(1.03, 1.08), lento=True, **kw: dict(tipo='stock', src=f'stock/{i}.mp4', t0=t0, cx=cx, zoom=zoom, lento=lento, blur=False, **kw)
COR_BANCO = dict(alvo_meio=0.26, alvo_alto=0.60, sat=0.31, mistura=0.7)   # banco com a mesma pele natural dele (sat 0,22 deixava as pessoas cinzas)
TELA = lambda i, z=(1.0, 1.02), **kw: dict(tipo='tela', src=f'stock/wpp_{i}.mp4', t0=0.0, z=z, cc=(0.5, 0.5), cc1=(0.5, 0.504), sem_cor=True, chat=i, **kw)
TOMADAS = [
    ('D', 1.20, 5.4042, 'abre',    BR((1.22, 1.30), abertura='tensao', sem_cor=True)),   # Eu vou mostrar o detalhe que quase todo mundo ignora antes de pagar um boleto.   [SUSPENSE]
    ('D', 7.00, 9.98, 'nome1',     BR((1.28, 1.33), abertura='alivio', sem_cor=True)),   # Eu sou advogado especialista em fraudes bancarias.
    ('D', 9.98, 11.60, 'nome2',    BR((1.70, 1.75))),            # Meu nome e Fulano de Tal.
    ('D', 12.50, 14.10, 'golpista', SB(6939298, 9.0, 0.50, cor=COR_BANCO)),              # O golpista nao escolhe
    ('D', 14.10, 15.50, 'acaso',   BR((1.25, 1.30))),            # a vitima por acaso.
    ('D', 16.20, 19.40, 'sabe',    BR((1.74, 1.78))),            # Ele ja sabe o seu nome.   [ENFASE]
    ('D', 20.30, 22.60, 'mensagem', SB(10941251, 12.0, 0.38, cor=COR_BANCO)),            # Ai chega uma mensagem assim:   [chega o AVISO no celular]
    ('D', 22.60, 26.30, 'wpp_boleto', TELA('boleto')),           # Ola! Segue a segunda via do seu boleto. Ele vence hoje.
    ('D', 27.10, 28.50, 'antes',   BR((1.30, 1.34))),            # Antes de pagar,
    ('D', 28.50, 31.70, 'confere', SB('5756354_seg', 0.0, 0.50, zoom=(1.0, 1.0), lento=False, sem_cor=True)),   # confira o nome de quem vai receber   (a emenda da gagueira esta aqui; python src/segue.py 5756354 0 4)
    ('D', 32.20, 33.70, 'duvida',  BR((1.62, 1.66))),            # Na duvida, nao pague.
    ('D', 33.70, 36.20, 'oficial', BR((1.42, 1.46))),            # Ligue para o numero oficial do seu banco.
    ('C', 1.00, 4.40, 'cta',       BR((1.70, 1.74))),            # Se isso aconteceu com voce, me chame aqui que eu te ajudo.
]
LOGO = dict(src='stock/GMB_logo.mp4', t0=1.05, dur=3.10)

# ---------------- 4) PLANOS na saida
PLANOS = []
def _add(p): PLANOS.append(p); return p
for tk, a, b, nome, sp in TOMADAS:
    if sp['tipo'] == 'raw' and sp.get('rosto'):
        for pc in PECAS:
            if pc['take'] != tk: continue
            x, y = max(a, pc['a']), min(b, pc['b'])
            if y - x < 0.02: continue
            ini, fim = q(saida(tk, x)), q(saida(tk, y, 'fim'))
            c0, c1 = centro(tk, x, y, sp['z'][0])
            dx, dy = sp.get('desloca', (0.0, 0.0)); c0, c1 = (c0[0] + dx, c0[1] + dy), (c1[0] + dx, c1[1] + dy)
            z0, z1 = sp['z']; z1 = round(min(z1, z0 + 0.02 * (fim - ini)), 4)   # zoom lento de verdade: no maximo 0,02 por segundo
            _add(dict(id=f'{VERSAO}_{nome}_{pc["id"]}', tomada=nome, ini=ini, fim=fim, src=TAKES[tk], t0=x, vel=pc['vel'], cc=c0, cc1=c1,
                      **{**{k: v for k, v in sp.items() if k not in ('rosto', 'desloca')}, 'z': (z0, z1)}))
    else:
        ini, fim = q(saida(tk, a)), q(saida(tk, b, 'fim'))
        _add(dict(id=f'{VERSAO}_{nome}', tomada=nome, ini=ini, fim=fim, **sp))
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

# ---------------- ABERTURA DE SUSPENSE: cada batida cai no ATAQUE de uma palavra forte (veja o tempo em transcripts/palavras_pecas.json)
_b = lambda t: q(saida('D', t))
ABERTURA = dict(
    batidas=[_b(1.95), _b(2.80), _b(3.65), _b(4.35)],                            # 4 batidas, com 0,5 s ou mais entre elas
    apaga=q(PECAS[0]['T'] + (PECAS[0]['b'] - PECAS[0]['a']) / PECAS[0]['vel']),   # fim da frase: escuro
    volta=ini_de('nome1'),                                                       # a luz volta e a trilha vira
    zoom=[(1.22, 1.30), (1.50, 1.58), (1.88, 1.98), (2.34, 2.44), (2.84, 3.04)],
    mergulho=(0.36, 0.20),                                                       # ultimos 0,36 s: a camera mergulha (+0,20 em log)
    luz=[(0.82, 0.80, 0.80, 0.96), (0.10, 0.50, 0.45, 0.86), (0.04, 0.20, 0.18, 0.62), (0.02, 0.07, 0.06, 0.36), (0.0, 0.02, 0.02, 0.16)],   # teto, janela, mesa, corpo
    eco=0.34,
    alivio=dict(z=2.30, tau=0.085, luz=[0.55, 0.34, 0.20, 0.11, 0.05, 0.02], nitidez=0.0),
    # outra sala? faixas=((fim do teto), (comeco da mesa)) em fracao da altura do bruto; o padrao e a sala de reuniao da GMB
)

# ---------------- 5) FALAS e LEGENDA
FALAS = []
VOZ_INI = {'B0': 7.20}         # a peca comeca antes da voz (camera abrindo): a trilha so abaixa quando ele fala
for pc in PECAS:
    a, b = pc['T'] + max(0.0, VOZ_INI.get(pc['id'], pc['a']) - pc['a']) / pc['vel'], pc['T'] + (pc['b'] - pc['a']) / pc['vel']
    if FALAS and a - FALAS[-1][1] < 0.35: FALAS[-1][1] = b
    else: FALAS.append([a, b])
PALAVRAS = []
_PW = 'transcripts/palavras_pecas.json'
if os.path.exists(_PW):
    _pw = json.load(open(_PW, encoding='utf-8'))
    for pc in PECAS:
        for x, y, w in _pw.get(pc['id'], []):
            w = PALAVRAS_TROCA.get(pc['id'], {}).get(w, w)
            PALAVRAS.append((pc['T'] + (x - pc['a']) / pc['vel'], pc['T'] + (y - pc['a']) / pc['vel'], w, pc['quem']))

# ---------------- 6) TEXTO
ENFASE = [(ini_de('sabe'), fim_de('sabe'), ['ELE JÁ SABE', 'O SEU NOME.'])]
LEG_PUXA = []                  # [(ini, fim)]: palavras ditas no fim da enfase entram na legenda quando ela sai
# abertura: a legenda troca JUNTO com cada batida, e um pouco mais baixa (com o zoom o queixo desce ate y 1200)
_bt = [0.0] + ABERTURA['batidas'] + [ABERTURA['apaga']]
LEG_ABRE = [(a, b, w) for a, b, w in zip(_bt, _bt[1:], ('Eu vou mostrar', 'o detalhe que', 'quase todo mundo', 'ignora antes', 'de pagar um boleto.'))]
LEG_Y_ABRE = 1400
SEM_LEGENDA = [(0.0, ABERTURA['volta'])] + [(a, b) for a, b, _ in ENFASE] + [(ini_de('wpp_boleto'), fim_de('wpp_boleto'))]   # nesta tela o balao ja traz as mesmas palavras
NOME = (ini_de('nome1') + 0.45, fim_de('nome2') - 0.10, 'Dr. Fulano de Tal', 'Golpes e fraudes bancárias | GMB Advogados')
NOTIF = (q(saida('D', 21.30)), fim_de('mensagem'), '+55 11 90417-2268', 'Olá! Segue a 2ª via do seu boleto.', 'WHATSAPP', 'seco')   # 'seco': fica ate o corte, que abre a conversa
FLASH = [PLANOS[-1]['ini']]
FIM_TEXTOS = (PLANOS[-1]['ini'] + 0.55, FIM, '@gmb.advogados', 'Mande pra quem precisa saber disso')
TIPOS, VOZ_IA = [], []
LETREIROS = [(a, b, None, [[(w, None) for w in l.split()] for l in ls]) for a, b, ls in ENFASE]
LEGENDAS = []
# capa (src/capa.py): so se o card nao trouxer a do designer. Escolha o quadro com  python src/capa.py quadros 5 12
CAPA = dict(take='D', t=11.3, palavra=['BOLETO', 'FALSO'], frase=[[('O detalhe que ', 0), ('quase todo mundo', 1)], [('ignora antes de pagar', 0)]])

# ---------------- 7) SOM e TRILHA (banco gratis do Magnific; cc_ = pacote do CapCut, ja vem na skill)
M = 'audio/musica/5942.mp3'
SFX = []
def sx(i, t, lufs, dur=None, a=0.0, **kw):
    SFX.append(dict(src=f'audio/sfx/{i}.wav' if str(i).startswith('cc_') else f'audio/sfx/{i}.mp3', t=t, a=a, dur=dur or 1.2, lufs=lufs, **kw))
sx(3421, NOTIF[0] - 0.02, -30, 1.2)           # chega a mensagem
sx(3421, q(saida('D', 25.10)), -35, 0.9)      # chega a segunda, mais baixa
sx(503, ini_de('golpista') - 0.12, -32, 0.8)  # whoosh curto e baixo
sx(503, ini_de('confere') - 0.12, -32, 0.8)
sx(3211, FLASH[0] - 0.02, -27, 1.2)           # swoosh pro logo
# abertura: cama grave que cresce, um golpe seco por batida (com o clique da luz) e tudo CORTA no escuro; a trilha vira junto com a luz
_ap, _vo = ABERTURA['apaga'], ABERTURA['volta']
sx(7, 0.0, -36, _ap, corte=True)                             # grave parado, inquieto
sx(3377, 0.0, -32, _ap, a=max(0.0, 5.02 - _ap), corte=True)  # tom que cresce ate o corte
sx(5348, _ap - 1.95, -36, 1.95, corte=True)                  # ar subindo no fim da frase
for _k, _t in enumerate(ABERTURA['batidas']):
    sx('cc_tr_18', _t - 0.012, -27 + _k * 1.0, 0.60, a=0.05, harm=-12.0 + _k * 1.0)   # golpe seco; 'harm' faz ele aparecer no alto-falante do celular
    sx(2715, _t - 0.012, -31 + _k * 1.0, 1.00, a=0.01)       # grave embaixo
    sx(147, _t - 0.006, -33 + _k * 0.5, 0.30, a=0.582)       # clique do interruptor
sx('cc_tr_18', _vo - 0.012, -24, 0.60, a=0.05, harm=-10.0)   # a luz volta
sx('cc_woosh_5', _vo - 0.02, -27, 0.42, a=0.21)              # a camera abre
VIRADA = 13.35                                               # segundo exato em que a trilha 5942 vira (ataque medido com src/batidas.py)
MUSICA = [dict(src=M, m=VIRADA - 0.010, ini=_vo - 0.010, fim=FIM, solta=1.6)]   # 'solta': comeca cheia e assenta sob a fala nesse tempo
GANHO_VOZ = [('D', 7.20, 7.43, 6.0)]                         # (take, a, b, dB): 'Eu sou' entra baixinho em cima da virada
CAUDA = {'A': dict(rt=1.4, nivel=-9.0, cresce=(-18.0, 0.0), fim=_vo)}   # a voz da abertura numa sala que cresce; no escuro so sobra a cauda dela

# ---------------- 8) CONVERSAS do WhatsApp: cada mensagem chega quando ele fala. Telefone com 9 + 0 depois do DDD: faixa que nao existe no Brasil.
def _c(nome, tsrc): return round(saida('D', tsrc) - ini_de(nome), 3)
def _n(nome): return f(fim_de(nome)) - f(ini_de(nome))
CHATS = [
    dict(id='boleto', n=_n('wpp_boleto'), hora='14:32', nome='+55 11 90417-2268', itens=[dict(tipo='chip', texto='Hoje'),
         dict(tipo='msg', texto='Olá! Segue a 2ª via do seu boleto.', h='14:32'), dict(tipo='msg', texto='Ele vence hoje.', h='14:32', t=_c('wpp_boleto', 25.10))]),
]

if __name__ == '__main__':
    for p in PLANOS:
        print(f"{p['id']:<24} {p['ini']:6.2f}-{p['fim']:6.2f} ({p['fim'] - p['ini']:4.2f}s) {p['tipo']:5} {str(p.get('src', ''))[-16:]} t0={p.get('t0', 0):.2f} z={p.get('z', p.get('zoom'))} cc={p.get('cc')}")
    print('fala acaba em', round(FIM_FALA, 2), '| fim', round(FIM, 2), '| pecas', len(PECAS), '| palavras', len(PALAVRAS))
