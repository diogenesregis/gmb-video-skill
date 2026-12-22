# procura GAGUEIRA/REPETICAO escondida: o Whisper normal junta "e analisar, e analisar" numa vez so. Aqui ele ouve janelas curtas,
# mais lentas e com um exemplo de transcricao literal; palavra a MAIS que a legenda = repeticao pra olhar no espectrograma.
# uso: python src/gagueira.py [parte total]
import sys, subprocess, difflib
sys.path.insert(0, 'src')
import ouvido, edl
from fala import norm, vel
P = 'Transcrição literal, com gagueira e repetição: eu, eu vou, e analisar, e analisar a conta, de, de consumo, a, a vítima.'
jan = []
for pc in edl.PECAS:
    a = pc['a']
    while a < pc['b'] - 0.4:
        jan.append((pc, a, min(pc['b'], a + 3.6))); a += 2.4
parte, total = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
for k, (pc, a, b) in enumerate(jan):
    if k % total != parte: continue
    alvo = [w for x, y, w, q in edl.PALAVRAS if pc['T'] + (a - pc['a']) / vel(pc) - 0.25 <= x <= pc['T'] + (b - pc['a']) / vel(pc) + 0.05]
    achou = {}
    for t in (0.75, 0.62):
        wav = f'audio/_gag{parte}.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', pc.get('src', edl.RAW), '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-af', f'atempo={t}', wav], check=True)
        r = ouvido.transcribe(wav, condition_on_previous_text=False, temperature=0.0, initial_prompt=P, compression_ratio_threshold=2.0)
        ouv = r['text'].split()
        if len(ouv) > 3 * len(alvo) + 4: continue      # laco de alucinacao
        A, B = [norm(w) for w in alvo], [norm(w) for w in ouv]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            if op == 'insert' and j1 > 0 and j2 < len(B): achou.setdefault(t, []).append(' '.join(ouv[max(0, j1 - 2):j1]) + ' [' + ' '.join(ouv[j1:j2]) + '] ' + ' '.join(ouv[j2:j2 + 2]))
    if achou: print(f"{pc['id']} {a:7.2f}-{b:7.2f} {achou}", flush=True)
print('fim', parte)
