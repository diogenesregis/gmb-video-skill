# TEMPO REAL de cada palavra, pelo som. O Whisper adianta ate 0,5 s a palavra que vem depois de uma pausa (a legenda entra cedo e
# o corte cai no lugar errado). Aqui o trecho e partido nos silencios de verdade, cada pedaco e transcrito SOZINHO e o texto revisado
# (edl.TEXTO) e distribuido entre os pedacos por programacao dinamica: nenhuma palavra atravessa um silencio.
# uso: python src/tempos.py            -> faz todos os trechos e junta em transcripts/palavras_pecas.json
#      python src/tempos.py A M        -> so esses trechos, e junta      |  python src/tempos.py junta  -> so junta o que ja foi feito
#      python src/tempos.py 0 3        -> parte 0 de 3 (tres processos ao mesmo tempo); depois 'junta'
import sys, json, subprocess, difflib, os, wave
sys.path.insert(0, 'src')
import numpy as np, edl, ouvido
from junta import trecho, SR
from fala import norm, db, pisos
def segmentos(y, src):
    e = db(y.mean(1), SR); lim, voz = pisos(src); sil = e < lim; segs = []; i = 0
    while i < len(e):
        if sil[i]: i += 1; continue
        j = i
        while j < len(e):
            if sil[j]:
                k = j
                while k < len(e) and sil[k]: k += 1
                if k - j >= 8 or k == len(e): break       # silencio >= 0,08 s separa
                j = k
            else: j += 1
        if j - i >= 5 and e[i:j].max() > voz: segs.append((i / 100, j / 100))   # estalo/respiro nao e palavra
        i = j + 1
    return segs
def transcreve(y, a, b, tid):
    x = y.mean(1)[int(max(0, a - 0.06) * SR):int((b + 0.08) * SR)]
    wav = f'audio/_tp_{tid}.wav'; w = wave.open(wav, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x / max(1e-4, np.abs(x).max()) * 0.8, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-ar', '16000', wav.replace('.wav', '16.wav')], check=True)
    r = ouvido.transcribe(wav.replace('.wav', '16.wav'), word_timestamps=True, condition_on_previous_text=False, temperature=0.0)
    off = max(0, a - 0.06); return [(off + v['start'], off + v['end'], v['word'].strip()) for s in r['segments'] for v in s['words']]
def custo(A, B):
    a, b = ''.join(A), ''.join(B)
    if not a and not b: return 0.0
    return (1 - difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()) * max(len(a), len(b), 1)
def faz(tid):
    ps = [p for p in edl.PECAS if p['trecho'] == tid]; y = trecho([dict(p, src=p.get('src', edl.RAW)) for p in ps]); W = edl.TEXTO[tid].split(); N = [norm(w.lstrip('~')) for w in W]
    segs = segmentos(y, ps[0].get('src', edl.RAW)); ouv = [transcreve(y, a, b, tid) for a, b in segs]; H = [[norm(w) for _, _, w in o] for o in ouv]
    INF = 1e9; D = np.full((len(segs) + 1, len(W) + 1), INF); D[0, 0] = 0; B = {}
    for k, (a, b) in enumerate(segs):
        for i in range(len(W) + 1):
            if D[k, i] >= INF: continue
            for j in range(i, len(W) + 1):
                letras = sum(len(x) for x in N[i:j]); dur = b - a
                fisico = max(0.0, letras * 0.035 - dur) * 25 + max(0.0, dur - letras * 0.22 - 0.25) * 6     # fala ~ 0,06 s por letra
                c = D[k, i] + custo(N[i:j], H[k]) + fisico
                if c < D[k + 1, j]: D[k + 1, j] = c; B[(k + 1, j)] = i
    cortes = [len(W)]; j = len(W)
    for k in range(len(segs), 0, -1): j = B[(k, j)]; cortes.append(j)
    cortes = cortes[::-1]; out = []
    for k, (a, b) in enumerate(segs):
        i, j = cortes[k], cortes[k + 1]; alvo = N[i:j]
        if not alvo: continue
        ini = [None] * len(alvo)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, alvo, H[k], autojunk=False).get_opcodes():
            if op == 'equal':
                for q in range(i2 - i1): ini[i1 + q] = ouv[k][j1 + q][0]
        ini[0] = a
        pos = np.cumsum([0] + [len(x) + 1.0 for x in alvo]); prop = [a + (b - a) * v / pos[-1] for v in pos[:-1]]
        val = [(q, t) for q, t in enumerate(ini) if t is not None and a - 0.02 <= t <= b - 0.03]
        lim = []; ult = -1
        for q, t in val:
            if t > ult: lim.append((q, t)); ult = t
        xs = [q for q, _ in lim] + [len(alvo)]; ys = [t for _, t in lim] + [b]
        acum = [pos[q] for q in xs]
        t0 = [float(np.interp(pos[q], acum, ys)) for q in range(len(alvo))] + [b]
        for q in range(len(alvo)): out.append((t0[q], t0[q + 1], W[i + q]))
    # volta pro tempo do bruto, pedaco a pedaco
    off = 0.0; res = {}
    for p in ps:
        L = p['b'] - p['a']
        res[p['id']] = [[round(p['a'] + t - off, 3), round(min(p['b'], p['a'] + u - off), 3), w] for t, u, w in out if off - 1e-6 <= t < off + L - 1e-6]; off += L
    json.dump(dict(pecas=res, segs=[[round(a, 2), round(b, 2), ' '.join(W[cortes[k]:cortes[k + 1]]), ' '.join(w for _, _, w in ouv[k])] for k, (a, b) in enumerate(segs)]),
              open(f'transcripts/tempos_{tid}.json', 'w', encoding='utf-8'), ensure_ascii=False)
if not hasattr(edl, 'TEXTO'): raise SystemExit('o edl.py nao tem TEXTO (o texto revisado de cada trecho): escreva, ou use o src/palavras.py')
arg = sys.argv[1:]; partido = len(arg) == 2 and arg[0].isdigit() and arg[1].isdigit()
if arg != ['junta']:
    for k, t in enumerate(edl.TRECHOS):
        if (k % int(arg[1]) == int(arg[0])) if partido else (not arg or t[0] in arg): faz(t[0]); print(t[0], 'ok', flush=True)
if not partido:
    tudo = {}
    for t in edl.TRECHOS:
        d = json.load(open(f'transcripts/tempos_{t[0]}.json', encoding='utf-8')); tudo.update({k: [w for w in v if not w[2].startswith('~')] for k, v in d['pecas'].items()})
        print(t[0], ' | '.join(f'{a:.2f}-{b:.2f} {x}' + ('' if norm(x) == norm(h) else f'  «{h}»') for a, b, x, h in d['segs']))
    json.dump(tudo, open('transcripts/palavras_pecas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
