# acha os cortes de fala no SILENCIO DE VERDADE (envelope de 10 ms) e confere cada trecho transcrevendo so ele.
# Antes: transcreva o take (python src/ouvido.py trechos/<take>.mov) e escreva no src/edl.py a lista ESPINHA:
#   ESPINHA = [('A', 'D', 1.30, 4.78, 'texto que ele fala nesse trecho'), ...]   (id, take, inicio e fim aproximados, texto)
# uso: python src/espinha.py   -> transcripts/espinha.json + as linhas de TRECHOS prontas pra colar no edl.py
import sys, os, ast, json, subprocess, difflib
sys.path.insert(0, 'src')
import ouvido
from fala import norm, envelope
import numpy as np
def do_edl(*nomes):
    """le listas do edl.py sem importar (nesta hora ele ainda nao tem as medidas do rosto nem as palavras)"""
    r = {}
    for n in ast.parse(open('src/edl.py', encoding='utf-8').read()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in nomes:
            try: r[n.targets[0].id] = ast.literal_eval(n.value)
            except ValueError:
                if n.targets[0].id in ('TAKES', 'ESPINHA'): raise SystemExit(f'{n.targets[0].id} no edl.py tem que ser uma lista simples (sem conta nem variavel)')
    return r
def corridas(e, lim, a, b, minimo):
    i0, i1 = max(0, int(a * 100)), min(len(e), int(b * 100)); out = []; i = i0
    while i < i1:
        if e[i] < lim:
            j = i
            while j < len(e) and e[j] < lim: j += 1
            if j - i >= minimo: out.append((i / 100, j / 100))
            i = j
        else: i += 1
    return out
if __name__ == '__main__':
    d = do_edl('TAKES', 'RAW', 'ESPINHA', 'VEL'); TAKES = d.get('TAKES') or {'R': d['RAW']}
    if not d.get('ESPINHA'): raise SystemExit(__doc__ or 'escreva a lista ESPINHA no src/edl.py (veja o comeco deste arquivo)')
    os.makedirs('audio', exist_ok=True); res = []
    for tid, tk, a0, b0, txt in d['ESPINHA']:
        src = TAKES[tk]; e = envelope(src); lim = np.percentile(e, 8) + 8
        antes = [r for r in corridas(e, lim, a0 - 0.6, a0 + 0.35, 4) if r[0] <= a0 + 0.35]
        depois = corridas(e, lim, b0 - 0.35, b0 + 0.6, 4)
        ra = min(antes, key=lambda r: abs((r[0] + r[1]) / 2 - a0)) if antes else (a0, a0)
        rb = min(depois, key=lambda r: abs((r[0] + r[1]) / 2 - b0)) if depois else (b0, b0)
        a = round(max(ra[0], ra[1] - 0.10), 2); b = round(min(rb[1], rb[0] + 0.10), 2)   # deixa ate 0,1 s de ar em cada ponta
        cortes = [(round(x + 0.06, 2), round(y - 0.06, 2)) for x, y in corridas(e, lim, a + 0.15, b - 0.15, 25)]   # pausa >= 0,25 s vira 0,12 s
        # monta o audio do trecho (com as pausas cortadas) e transcreve so ele
        pts = [a] + [v for c in cortes for v in c] + [b]; partes = [(pts[k], pts[k + 1]) for k in range(0, len(pts), 2)]
        flt = ';'.join(f'[0:a]atrim={x}:{y},asetpts=PTS-STARTPTS[p{k}]' for k, (x, y) in enumerate(partes))
        flt += ';' + ''.join(f'[p{k}]' for k in range(len(partes))) + f'concat=n={len(partes)}:v=0:a=1[o]'
        wav = f'audio/_esp_{tid}.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', flt, '-map', '[o]', '-ac', '1', '-ar', '16000', wav], check=True)
        ouv = ouvido.transcribe(wav, condition_on_previous_text=False)['text'].strip(); os.remove(wav)
        sim = difflib.SequenceMatcher(None, [norm(w) for w in txt.split()], [norm(w) for w in ouv.split()]).ratio(); dur = sum(y - x for x, y in partes)
        print(f"{tid} {tk} {a:7.2f}-{b:7.2f} | {dur:5.2f}s | {sim:.3f}{'' if sim > 0.9 else '  <<< OUCA ESTE'} | {ouv}")
        res.append(dict(id=tid, take=tk, a=a, b=b, cortes=cortes, dur=dur, texto=txt, ouvido=ouv, sim=round(sim, 3)))
    json.dump(res, open('transcripts/espinha.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n# cole no edl.py (confira cada corte no espectrograma: python src/espectro.py):\nTRECHOS = [')
    for r in res: print(f"    ('{r['id']}', '{r['take']}', {r['a']}, {r['b']}, 'L', {r['cortes']}),   # {r['texto']}")
    print(']\n# total', round(sum(r['dur'] for r in res) / d.get('VEL', 1.12), 1), 's acelerado')
