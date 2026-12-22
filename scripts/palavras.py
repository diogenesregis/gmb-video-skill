# palavras de cada pedaco de fala, em tempo do arquivo, pra legenda palavra a palavra.
# TEXTO: transcricao do take inteiro (transcripts/<take>_palavras.json), que acerta as palavras.
# TEMPO: Whisper so no audio do pedaco, SEM prompt (com o texto como prompt ele alucina "poder poder poder").
# Casa os dois na ordem (aceita grafia parecida: receio/receita); palavra sem par ganha tempo por silabas entre as vizinhas;
# palavra do vizinho que vazou pra janela (sem par e com centro fora do pedaco) sai. Grava transcripts/palavras_pecas.json.
# (edl com TEXTO revisado: use o src/tempos.py, que acerta o tempo pelo som.)
# uso: python src/palavras.py
import os, sys, json, re, subprocess, difflib
sys.path.insert(0, 'src')
from edl import PECAS, RAW
import edl as _edl, ouvido
from fala import norm
def silabas(w): return max(1, len(re.findall(r'[aeiouáéíóúâêôãõàü]+', w.lower())))
def parecida(x, y): return x == y or (len(x) > 3 and len(y) > 3 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.7)
def transcricao(src):
    nome = os.path.basename(src).split('_')[0]
    todas = json.load(open(f'transcripts/{nome}_palavras.json', encoding='utf-8'))
    _t = []   # junta "Por" + "que" (o Whisper do pedaco ouve "Porque")
    for x, y, w in todas:
        if _t and _t[-1][2] == 'Por' and w == 'que': _t[-1] = [_t[-1][0], y, 'Por que']
        else: _t.append([x, y, w])
    return _t
CORRIGE = {'Porque': 'Por que', 'porque': 'por que'}
os.makedirs('transcripts/falas', exist_ok=True)
res = {}
for pc in PECAS:
    a, b = pc['a'], pc['b']
    SRC = pc.get('src', RAW)
    todas = transcricao(SRC)
    cand = [(x, y, w) for x, y, w in todas if a - 0.6 <= (x + y) / 2 <= b + 0.6]
    wav = f"transcripts/falas/{pc['id']}.wav"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-i', SRC, '-t', f'{b - a:.3f}', '-map', '0:a:0', '-ac', '1', '-ar', '16000', wav], check=True)
    r = ouvido.transcribe(wav, word_timestamps=True, condition_on_previous_text=False)
    ws = [(a + x['start'], a + x['end'], x['word'].strip()) for s in r['segments'] for x in s.get('words', [])]
    ws = [w for w in ws if norm(w[2])]
    A = [norm(w) for _, _, w in cand]; B = [norm(w[2]) for w in ws]
    # alinhamento com grafia parecida (programacao dinamica simples)
    n, m = len(A), len(B)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            D[i][j] = max(D[i + 1][j], D[i][j + 1], D[i + 1][j + 1] + (1 if parecida(A[i], B[j]) else -9))
    par = {}; i = j = 0
    while i < n and j < m:
        if parecida(A[i], B[j]) and D[i][j] == D[i + 1][j + 1] + 1: par[i] = j; i += 1; j += 1
        elif D[i + 1][j] >= D[i][j + 1]: i += 1
        else: j += 1
    # vazou do vizinho: sem par nas pontas e com centro (do take inteiro) fora do pedaco
    ks = list(range(n))
    while ks and ks[0] not in par and (cand[ks[0]][0] + cand[ks[0]][1]) / 2 < a + 0.05: ks.pop(0)
    while ks and ks[-1] not in par and (cand[ks[-1]][0] + cand[ks[-1]][1]) / 2 > b - 0.05: ks.pop()
    # tambem corta nas pontas as que nem o Whisper do pedaco ouviu e ficam antes do primeiro par / depois do ultimo par
    if par:
        p0, p1 = min(par), max(par)
        ks = [k for k in ks if p0 - 3 <= k <= p1 + 3]
    tempo = {k: (ws[par[k]][0], ws[par[k]][1]) for k in ks if k in par}
    # sem par: distribui por silabas entre a ancora anterior e a seguinte
    k = 0
    while k < len(ks):
        if ks[k] in tempo: k += 1; continue
        j = k
        while j < len(ks) and ks[j] not in tempo: j += 1
        t0 = tempo[ks[k - 1]][1] if k > 0 else a + 0.02
        t1 = tempo[ks[j]][0] if j < len(ks) else b - 0.02
        sil = [silabas(cand[ks[x]][2]) for x in range(k, j)]; tot = sum(sil); acc = 0
        for x in range(k, j):
            u0 = t0 + (t1 - t0) * acc / tot; acc += sil[x - k]; u1 = t0 + (t1 - t0) * acc / tot
            tempo[ks[x]] = (u0, u1)
        k = j
    out = []
    for k in ks:
        x, y = tempo[k]; x = max(a, min(x, b - 0.05)); y = max(x + 0.05, min(y, b))
        if out and x < out[-1][0]: x = out[-1][0] + 0.02
        out.append([round(x, 3), round(y, 3), CORRIGE.get(cand[k][2], cand[k][2])])
    res[pc['id']] = out
    print(f"{pc['id']:>4} {a:6.2f}-{b:6.2f} | whisper: {r['text'].strip()[:80]}")
    print('      ', ' '.join(f'{w}@{x:.2f}' + ('' if k in par else '*') for (x, y, w), k in zip(out, ks)))
# palavra embolada que o Whisper do pedaco nao reconhece (no contexto do take inteiro ele ouve certo): tempo pela energia
FORCA = getattr(_edl, 'PALAVRAS_FORCA', {})   # pedaco -> palavras com tempo pela energia (palavra embolada que o Whisper nao reconhece)
ANTES = getattr(_edl, 'PALAVRAS_ANTES', {})   # pedaco -> palavras que faltaram no comeco (ex.: "Isso." baixinho)
for k, v in FORCA.items():
    if k in res: res[k] = v
for k, v in ANTES.items():
    if k in res and not (res[k] and res[k][0][2] == v[-1][2]): res[k] = v + res[k]
json.dump(res, open('transcripts/palavras_pecas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
