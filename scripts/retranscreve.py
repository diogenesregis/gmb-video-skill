# revisao da fala no video final: (1) re-transcreve o audio inteiro e compara com o texto da legenda;
# (2) transcreve CADA trecho isolado (do meio da pausa anterior ao meio da seguinte) pra pegar palavra cortada na emenda;
# (3) mede a legenda: cada palavra entra ate ~0,1 s antes de ser falada? (tempo do Whisper do final)
# uso: python src/retranscreve.py cache/final/render_v1.mp4
import sys, subprocess, difflib
sys.path.insert(0, 'src')
from edl import PALAVRAS, TRECHOS
import ouvido
from fala import norm, janela
src = sys.argv[1]
wav = 'audio/_revisa.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', '16000', wav], check=True)
r = ouvido.transcribe(wav, word_timestamps=True, condition_on_previous_text=False)
ouv = [(x['start'], x['word'].strip()) for s in r['segments'] for x in s['words']]
esp = [w[2] for w in PALAVRAS]
A = [norm(w) for w in esp]; B = [norm(w) for _, w in ouv]
sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
print(f'(1) final inteiro: {sm.ratio():.3f} de igualdade com o texto da legenda')
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op != 'equal': print(f'    {op:8s} legenda [{" ".join(esp[i1:i2])}]  ouvido [{" ".join(w for _, w in ouv[j1:j2])}]')
# (2) cada trecho isolado
print('(2) trechos isolados:')
for tr in TRECHOS:
    tid = tr[0]
    t0, t1 = janela(tid)
    seg = f'audio/_trecho_{tid}.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, t0 - 0.10):.3f}', '-t', f'{t1 - t0 + 0.20:.3f}', '-i', wav, seg], check=True)
    rr = ouvido.transcribe(seg, condition_on_previous_text=False)
    alvo = ' '.join(w[2] for w in PALAVRAS if t0 - 0.05 <= w[0] < t1)
    ok = difflib.SequenceMatcher(None, [norm(x) for x in alvo.split()], [norm(x) for x in rr['text'].split()]).ratio()
    print(f'    {tid:3s} {t0:6.2f}-{t1:6.2f} {ok:.3f} | ouvido: {rr["text"].strip()}')
# (3) sincronia da legenda: palavra da legenda x a mesma palavra no Whisper do final
dif = []
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'equal':
        for k in range(i2 - i1): dif.append(ouv[j1 + k][0] - PALAVRAS[i1 + k][0])
import numpy as np
d = np.array(dif)
print(f'(3) legenda x fala: mediana {np.median(d):+.2f} s (positivo = legenda entra antes), p10 {np.percentile(d, 10):+.2f}, p90 {np.percentile(d, 90):+.2f}')
