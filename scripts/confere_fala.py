# confere a FALA no audio final: (1) cada trecho contra o texto revisado; (2) de novo, lento e com exemplo literal, atras de repeticao/silaba.
# uso: python src/confere_fala.py audio/mix_P3A.wav [parte total]      (parte total: divide em varios processos, ex. 0 3 / 1 3 / 2 3)
import sys, os, subprocess, difflib
sys.path.insert(0, 'src'); import ouvido, edl
from fala import norm, janela, texto
src = sys.argv[1]; parte, total = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1)
P = 'Transcrição literal, com gagueira e repetição: eu, eu vou, e analisar, e analisar a conta, de, de consumo.'
for k, t in enumerate(edl.TRECHOS):
    if k % total != parte: continue
    a, b = janela(t[0]); esp = [norm(w) for w in texto(t[0])]
    for tempo, pr in ((1.0, None), (0.75, P)):
        wav = f'audio/_cf{parte}.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, a - 0.05):.3f}', '-t', f'{b - a + 0.1:.3f}', '-i', src, '-ac', '1', '-ar', '16000', '-af', f'atempo={tempo}' if tempo != 1 else 'anull', wav], check=True)
        r = ouvido.transcribe(wav, condition_on_previous_text=False, temperature=0.0, **({'initial_prompt': pr} if pr else {})); os.remove(wav)
        ouv = [w for w in (norm(w) for w in r['text'].replace('R$', '').split()) if w]
        sm = difflib.SequenceMatcher(None, esp, ouv, autojunk=False)
        dif = [f"{op}: texto[{' '.join(esp[i1:i2])}] ouvido[{' '.join(ouv[j1:j2])}]" for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
        print(f'{t[0]} x{tempo} {sm.ratio():.3f} {"; ".join(dif)}', flush=True)
