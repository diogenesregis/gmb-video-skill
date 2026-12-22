# mixagem do Reels em numpy: voz direta (cada fala no mesmo volume), trilha que abaixa sob a fala (15-16 LU abaixo),
# efeitos, "disco freando" quando pedido; depois loudnorm em duas passadas (-14 LUFS, pico -1 dBTP)
import sys, os, json, subprocess
sys.path.insert(0, 'src')
import numpy as np
import edl as _edl
from comum import TXT
from edl import PECAS, VEL, RAW, MUSICA, SFX, FALAS, FIM, VERSAO, VOZ_IA
SR = 48000
VOZ_LUFS, MUS_CHEIA, MUS_FALA = -16.0, -16.5, -32.5
def run(a):
    r = subprocess.run(a, capture_output=True, **TXT)
    if r.returncode: print(' '.join(a[:8]), r.stderr[-800:]); sys.exit(1)
    return r
def le(src, a, dur, af=None, rate=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{a:.4f}', '-i', src, '-t', f'{dur:.4f}', '-map', '0:a:0']
    if af: cmd += ['-af', af]
    cmd += ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
    return x
def lufs(x):
    if len(x) < SR * 0.4: x = np.concatenate([x, np.zeros((int(SR * 0.4) - len(x), 2), np.float32)])
    tmp = f'audio/_med_{os.getpid()}.wav'
    escreve(tmp, x)
    m = run(['ffmpeg', '-v', 'info', '-i', tmp, '-af', 'ebur128', '-f', 'null', '-']).stderr
    os.remove(tmp)
    lin = [l for l in m.splitlines() if l.strip().startswith('I:')][-1]
    return float(lin.split()[1])
def escreve(path, x):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', path], stdin=subprocess.PIPE)
    p.communicate(np.ascontiguousarray(x, np.float32).tobytes())
def rampa(n, ini, fim):
    return np.linspace(ini, fim, n, dtype=np.float32)
N = int(round(FIM * SR)) + SR
mix = np.zeros((N, 2), np.float32)
cama = np.zeros((N, 2), np.float32)   # trilha + efeitos (pra medir contra a voz)
pos = lambda t: int(round(t * SR))
# ---- voz: cada pedaco do bruto acelerado em VEL (atempo, sem mudar o tom); cada voz (advogado e entrevistador) no seu ganho
AF = lambda v: f'atempo={v},highpass=f=80,acompressor=threshold=-24dB:ratio=2.2:attack=8:release=140'
pedacos = []
from junta import trecho as _junta     # emenda no meio da frase: junta os pedacos com fusao de 8 ms e acelera o trecho INTEIRO (sem buraco nem soluco)
for tid in dict.fromkeys(pc.get('trecho', pc['id']) for pc in PECAS):
    ps = [pc for pc in PECAS if pc.get('trecho', pc['id']) == tid]
    tmp = f'audio/_junta_{os.getpid()}.wav'; escreve(tmp, _junta([dict(p, src=p.get('src', RAW)) for p in ps])); dur = sum(p['b'] - p['a'] for p in ps)
    v = ps[0].get('vel', VEL); x = le(tmp, 0, dur, af=AF(v))[:int(round(dur / v * SR))]; os.remove(tmp)
    pedacos.append((dict(ps[0]), x))
CAUDA = getattr(_edl, 'CAUDA', {})      # {trecho: dict(nivel, rt)}: a fala soa numa sala que cresce e a cauda fica sozinha no escuro
def cama_sala(x, i, rt=1.3, nivel=-15.0, cresce=(-14.0, 0.0), fim=None):
    """reverb sintetico (ruido que decai, 250-4500 Hz) so da fala x; 'cresce' = dB do envio no comeco e no fim do trecho"""
    from scipy.signal import fftconvolve, butter, sosfilt
    n = int(rt * 1.25 * SR); g = np.random.default_rng(3); tt = np.arange(n) / SR
    ir = g.normal(0, 1, (n, 2)) * (10 ** (-3 * tt / rt))[:, None] * np.clip(tt / 0.012, 0, 1)[:, None]
    ir = sosfilt(butter(2, (250, 4500), 'bandpass', fs=SR, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    env = 10 ** (np.linspace(cresce[0], cresce[1], len(x)) / 20)[:, None]; u = (x.mean(1, keepdims=True) * env)
    y = np.stack([fftconvolve(u[:, 0], ir[:, c]) for c in (0, 1)], 1) * 10 ** (nivel / 20)
    if fim: k = pos(fim) - i; nf = int(0.05 * SR); y = y[:k]; y[-nf:] *= rampa(nf, 1, 0)[:, None]
    m = min(len(y), N - i); cama[i:i + m] += y[:m].astype(np.float32)
ganho = {}
for quem in sorted({pc['quem'] for pc, x in pedacos}):
    if not any(pc['quem'] == quem for pc, x in pedacos): continue
    junto = np.concatenate([x for pc, x in pedacos if pc['quem'] == quem])
    ganho[quem] = 10 ** ((VOZ_LUFS - lufs(junto)) / 20)
    print(f'voz {quem}: ganho {20 * np.log10(ganho[quem]):+.1f} dB')
for T0, src, a0, b0 in VOZ_IA:   # pergunta na voz de IA (variante C): sem acelerar, no mesmo nivel da fala
    x = le(src, a0, b0 - a0, af='highpass=f=80')[:int(round((b0 - a0) * SR))]
    x *= 10 ** ((VOZ_LUFS - 0.5 - lufs(x)) / 20)
    nf = int(0.02 * SR); x[:nf] *= rampa(nf, 0, 1)[:, None]; x[-nf:] *= rampa(nf, 1, 0)[:, None]
    i = pos(T0); mix[i:i + len(x)] += x[:N - i]
    print(f'voz de IA em {T0:.2f}s ({b0 - a0:.2f}s)')
for pc, x in pedacos:
    x = x * ganho[pc['quem']]
    nf = int(0.015 * SR)
    x[:nf] *= rampa(nf, 0, 1)[:, None]; x[-nf:] *= rampa(nf, 1, 0)[:, None]
    i = pos(pc['T'])
    for tk, a_, b_, g_ in getattr(_edl, 'GANHO_VOZ', []):      # palavra que o advogado fala mais baixo: sobe so ela, com rampa de 50 ms
        t_a, t_b = _edl.saida(tk, a_), _edl.saida(tk, b_, 'fim')
        if tk == pc['take'] and t_a < pc['T'] + len(x) / SR and t_b > pc['T']:
            tt = pc['T'] + np.arange(len(x)) / SR; x = x * (10 ** (np.interp(tt, [t_a - 0.05, t_a, t_b, t_b + 0.05], [0, g_, g_, 0]) / 20)).astype(np.float32)[:, None]
    mix[i:i + len(x)] += x[:N - i]
    if pc.get('trecho') in CAUDA: cama_sala(x, i, **CAUDA[pc['trecho']])
# ---- envelope da trilha: cheia fora da fala, baixa sob a fala (desce 0,2 s antes, sobe 0,3 s depois)
t = np.arange(N) / SR
env_db = np.full(N, MUS_CHEIA, np.float32)
for a, b in FALAS:
    env_db[(t >= a) & (t < b)] = MUS_FALA
    m = (t >= a - 0.20) & (t < a); env_db[m] = np.minimum(env_db[m], MUS_CHEIA + (MUS_FALA - MUS_CHEIA) * ((t[m] - (a - 0.20)) / 0.20))
    m = (t >= b) & (t < b + 0.30); env_db[m] = np.minimum(env_db[m], MUS_FALA + (MUS_CHEIA - MUS_FALA) * ((t[m] - b) / 0.30))
for mu in MUSICA:
    dur = mu['fim'] - mu['ini']
    x = le(mu['src'], mu['m'], dur + 0.05, af='equalizer=f=2600:t=q:w=1.0:g=-4')[:pos(dur)]   # abre espaco pra voz
    ref = le(mu['src'], 0, 60)                 # nivel de referencia da faixa (primeiro minuto)
    x *= 10 ** ((0 - lufs(ref)) / 20)          # faixa a 0 LUFS; o envelope poe no nivel certo
    if mu.get('freia'):                        # disco freando: velocidade cai a zero no fim do trecho
        nf = pos(mu['freia']); cauda = x[-nf:]
        vel = np.linspace(1, 0, nf) ** 1.3
        idx = np.cumsum(vel) - vel[0]
        cauda2 = np.stack([np.interp(idx, np.arange(nf), cauda[:, c]) for c in (0, 1)], 1) * np.linspace(1, 0, nf)[:, None] ** 0.6
        x[-nf:] = cauda2
    i = pos(mu['ini']); seg = env_db[i:i + len(x)].copy()
    if mu.get('solta'):                        # virada: entra cheia e desce devagar ate o nivel de baixo da fala
        u = np.arange(len(seg)) / SR; s_ = mu['solta']; curva = np.interp(u, [0, 0.10, 0.24, 0.7 * s_, s_], [MUS_CHEIA + 1.5, MUS_CHEIA + 1.0, MUS_CHEIA - 8.0, MUS_FALA + 3.0, MUS_FALA]); k_ = u <= s_; seg[k_] = np.maximum(MUS_FALA, curva[k_])
    x = x[:len(seg)] * (10 ** (seg / 20))[:, None]
    nf = int(0.012 * SR); x[:nf] *= rampa(nf, 0, 1)[:, None]
    if abs(mu['fim'] - FIM) < 0.05:
        nf = pos(0.6); x[-nf:] *= rampa(nf, 1, 0)[:, None]
    else:
        nf = int(0.02 * SR); x[-nf:] *= rampa(nf, 1, 0)[:, None]
    cama[i:i + len(x)] += x
    print(f"trilha {mu['src'].split('/')[-1]} m={mu['m']:.2f} {mu['ini']:.2f}-{mu['fim']:.2f}")
# ---- efeitos
for s in SFX:
    af = f"asetrate={int(SR * s['vel'])},aresample={SR}" if s.get('vel') else None
    x = le(s['src'], s.get('a', 0), s['dur'] * s.get('vel', 1) + 0.1, af=af)[:pos(s['dur'])]
    x *= 10 ** ((s['lufs'] - lufs(x)) / 20)
    if s.get('harm') is not None:              # grave puro some no alto-falante do celular: cria harmonicos (150-1200 Hz) no nivel 'harm' (pico em dBFS)
        from scipy.signal import butter, sosfilt
        g = np.tanh(9.0 * x / max(1e-6, np.abs(x).max())) + 0.35 * np.abs(x) / max(1e-6, np.abs(x).max())
        g = sosfilt(butter(2, (150, 1200), 'bandpass', fs=SR, output='sos'), g, axis=0) * np.exp(-np.arange(len(x)) / SR / 0.16)[:, None]
        x = x + (g * 10 ** (s['harm'] / 20) / max(1e-6, np.abs(g).max())).astype(np.float32)
    nf = int(0.015 * SR) if s.get('corte') else int(0.06 * SR)
    x[:int(0.01 * SR)] *= rampa(int(0.01 * SR), 0, 1)[:, None]; x[-nf:] *= rampa(nf, 1, 0)[:, None]
    i = pos(s['t']); cama[i:i + len(x)] += x[:N - i]
    print(f"efeito {s['src'].split('/')[-1]} em {s['t']:.2f}s")
voz = mix[:pos(FIM)].copy(); cama = cama[:pos(FIM)]
mix = voz + cama
for a, b in FALAS:   # meta: trilha 15-18 LU abaixo da voz durante a fala
    i, j = pos(max(a, 0)), pos(min(b, FIM))
    if j - i > SR * 0.5:
        print(f'  fala {a:5.2f}-{b:5.2f}: voz {lufs(voz[i:j]):6.1f} | trilha {lufs(cama[i:j]):6.1f} LUFS')
escreve(f'audio/stem_voz_{VERSAO}.wav', voz); escreve(f'audio/stem_cama_{VERSAO}.wav', cama)
bruto = f'audio/mix_bruto_{VERSAO}.wav'; escreve(bruto, mix)
m = run(['ffmpeg', '-v', 'info', '-i', bruto, '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-']).stderr
js = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
run(['ffmpeg', '-v', 'error', '-y', '-i', bruto, '-af',
     f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true",
     '-ar', '48000', '-c:a', 'pcm_s16le', f'audio/mix_{VERSAO}.wav'])
print('audio ok', js['input_i'], '-> -14 LUFS')
