# o OUVIDO da skill: Whisper local, gratis. Mac: mlx-whisper | Windows: faster-whisper. A chamada e a resposta sao iguais nos dois (as do mlx).
# No Mac, se este Python nao tem o mlx, o script se reabre sozinho no Python do Whisper (WHISPER_PY ou ~/Developer/whisper-venv/bin/python).
# Windows: modelo 'large-v3-turbo' (~1,6 GB, baixa na 1a vez), na placa NVIDIA se ela responder, senao no processador. WHISPER_MODELO troca.
# uso direto, o 1o passo da fala (take inteiro):  python src/ouvido.py trechos/<take>.mov  -> transcripts/<take>_palavras.json + as frases na tela
import os, sys, json, subprocess
from comum import MAC, TXT
if MAC:
    try: import mlx_whisper as _mlx
    except ImportError:
        _py = os.environ.get('WHISPER_PY') or os.path.expanduser('~/Developer/whisper-venv/bin/python')
        if not os.path.exists(_py) or os.environ.get('GMB_OUVIDO'): raise SystemExit('falta o mlx-whisper: veja references/instalacao.md (Mac)')
        if not os.path.isfile(sys.argv[0]): raise SystemExit('o ouvido so abre por um arquivo .py (python src/ouvido.py ..., src/tempos.py ...), nao por python -c')
        os.environ['GMB_OUVIDO'] = '1'; os.execv(_py, [_py] + sys.argv)
import numpy as np
GRANDE = 'mlx-community/whisper-large-v3-mlx'
_fw = {}
def som(arq):
    """som em 16 kHz mono, lido pelo ffmpeg (o faster-whisper lendo o arquivo sozinho quebra com o PyAV novo)"""
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', arq, '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
def _modelo(onde):
    from faster_whisper import WhisperModel
    nome = os.environ.get('WHISPER_MODELO') or 'large-v3-turbo'
    if onde == 'cuda': return WhisperModel(nome, device='cuda', compute_type='float16')
    return WhisperModel(nome, device='cpu', compute_type='int8', cpu_threads=max(4, (os.cpu_count() or 4) // 2))
def transcribe(arq, language='pt', **k):
    """{'text': ..., 'segments': [{'start', 'end', 'text', 'words': [{'word', 'start', 'end', 'probability'}]}]}"""
    if MAC:
        k.setdefault('path_or_hf_repo', GRANDE); return _mlx.transcribe(arq, language=language, **k)
    k.pop('path_or_hf_repo', None); x = som(arq)
    if len(x) < 1600: return {'text': '', 'segments': []}
    for onde in (('cuda', 'cpu') if not _fw else (_fw['onde'],)):
        try:
            if 'm' not in _fw: _fw['m'] = _modelo(onde)
            segs = list(_fw['m'].transcribe(x, language=language, vad_filter=False, beam_size=5, **k)[0]); _fw['onde'] = onde; break
        except Exception as e:                         # a placa de video so reclama na hora de transcrever (falta de DLL da NVIDIA): vai de processador
            _fw.clear()
            if onde == 'cpu': raise
            if 'CUDA' not in str(e) and 'cuda' not in str(e): print('placa de video nao respondeu, usando o processador:', str(e)[:120], flush=True)
    return {'text': ''.join(s.text for s in segs), 'segments': [dict(start=s.start, end=s.end, text=s.text, words=[dict(word=w.word, start=w.start, end=w.end, probability=w.probability) for w in (s.words or [])]) for s in segs]}
if __name__ == '__main__':
    os.makedirs('transcripts', exist_ok=True)
    for arq in sys.argv[1:]:
        r = transcribe(arq, word_timestamps=True); nome = os.path.basename(arq).split('_')[0].split('.')[0]
        ws = [[round(float(w['start']), 3), round(float(w['end']), 3), w['word'].strip()] for s in r['segments'] for w in s.get('words', [])]
        json.dump(ws, open(f'transcripts/{nome}_palavras.json', 'w', encoding='utf-8'), ensure_ascii=False)
        fr = []
        for w in ws:
            if not fr or w[0] - fr[-1][1] > 0.5 or fr[-1][2].endswith(('.', '?', '!')): fr.append(list(w))
            else: fr[-1][1] = w[1]; fr[-1][2] += ' ' + w[2]
        for a, b, t in fr: print(f'{a:7.2f}-{b:7.2f}  {t}')
        print(f'transcripts/{nome}_palavras.json', len(ws), 'palavras')
