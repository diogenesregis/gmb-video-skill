# teste do comeco ao fim SEM material do cliente: sala desenhada, rosto de dominio publico (astronauta Eileen Collins, NASA), voz do sistema,
# banco e sons inventados. Usa o modelo "monologo" exatamente como ele vem na skill, em pastas com acento e espaco.
# uso: python tests/teste_sintetico.py [pasta] [tudo|monologo|outros|ouvido]        (Windows/Linux: pip install edge-tts scikit-image)
#   monologo = um video inteiro + a revisao;  outros = os modelos entrevista e conversa;  ouvido = so a transcricao (WHISPER_MODELO escolhe o modelo)
import os, sys, ast, json, time, shutil, subprocess, tempfile, platform, importlib.util
from pathlib import Path
SK = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(SK / 'scripts')); import comum
import numpy as np, cv2
T = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()) / 'João Ação é teste'; T.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('PYTHONUTF8', '1'); os.environ.setdefault('GMB_SEM_ATALHO', '1'); os.environ.setdefault('WHISPER_MODELO', 'small'); PY = sys.executable; t00 = time.time(); avisos = []; PARTE = sys.argv[2] if len(sys.argv) > 2 else 'tudo'
def roda(*c, cwd=None, mostra=0):
    t = time.time(); c = [str(x) for x in c]; r = subprocess.run(c, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **comum.TXT); nome = ' '.join(Path(x).name if os.sep in x or '/' in x else x for x in c[1:5])[:80]
    if r.returncode: print(r.stdout[-3000:]); raise SystemExit(f'QUEBROU: {nome}')
    print(f'[{time.time() - t00:5.0f} s] {nome}  ({time.time() - t:.0f} s)', flush=True)
    if mostra: print('\n'.join('        ' + l[:200] for l in r.stdout.strip().splitlines()[-mostra:]), flush=True)
    return r.stdout
def ff(*c, cwd=None, dados=None): subprocess.run(['ffmpeg', '-v', 'error', '-y', *[str(x) for x in c]], cwd=cwd, input=dados, check=True)
def confere(c, s):
    print(('        ok: ' if c else '        !!! ') + s, flush=True)
    if not c: avisos.append(s)
PJ = T / 'GMB P0 BOLETO FALSO'; roda(PY, SK / 'scripts' / 'projeto_novo.py', PJ, 'monologo', '--aqui', mostra=5); E = PJ / 'edit'
M = {}
for n in ast.parse((E / 'src' / 'edl.py').read_text(encoding='utf-8')).body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('TAKES', 'TRECHOS', 'ESPINHA'): M[n.targets[0].id] = ast.literal_eval(n.value)
# ---------------- voz inventada, encaixada nos tempos do modelo
FRASES = {'A0': 'Eu vou mostrar o detalhe que quase todo mundo ignora antes de pagar um boleto.', 'B0': 'Eu sou advogado especialista em fraudes bancárias.', 'B1': 'Meu nome é Fulano de Tal.', 'C0': 'O golpista não escolhe a vítima por acaso.',
          'D0': 'Ele já sabe o seu nome.', 'E0': 'Aí chega uma mensagem assim:', 'E1': 'Olá! Segue a segunda via do seu boleto. Ele vence hoje.', 'F0': 'Antes de pagar, confira o nome', 'F1': 'de quem vai receber o dinheiro.', 'G0': 'Na dúvida, não pague.',
          'G1': 'Ligue para o número oficial do seu banco.', 'O0': 'Se isso aconteceu com você, me chame aqui que eu te ajudo.'}
V = T / 'voz'; V.mkdir(exist_ok=True)
def fala(k):
    o = V / f'{k}.mp3'
    if o.exists(): return
    if platform.system() == 'Darwin': subprocess.run(['say', '-v', 'Luciana', '-o', str(V / f'{k}.aiff'), FRASES[k]], check=True); ff('-i', V / f'{k}.aiff', o)
    else: subprocess.run([PY, '-m', 'edge_tts', '--voice', 'pt-BR-AntonioNeural', '--text', FRASES[k], '--write-media', str(o)], check=True)
def som(k, dur):
    """a frase sem as pontas mudas, esticada pra caber em 'dur'"""
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(V / f'{k}.mp3'), '-af', 'silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    v = min(2.0, max(0.5, len(x) / 48000 / dur)); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '-', '-af', f'atempo={v:.5f},loudnorm=I=-20', '-ar', '48000', '-f', 'f32le', '-'], input=x.tobytes(), capture_output=True, check=True).stdout, np.float32)
    return x[:int(dur * 48000)]
for k in FRASES: fala(k)
AUD = {'D': np.random.default_rng(0).normal(0, 1e-4, 40 * 48000).astype(np.float32), 'C': np.random.default_rng(1).normal(0, 1e-4, 6 * 48000).astype(np.float32)}
for tid, tk, a, b, _, cortes in M['TRECHOS']:
    pts = [a] + [x for c in cortes for x in c] + [b]
    for k in range(0, len(pts), 2):
        i = pts[k] + (0.26 if tid == 'B' and k == 0 else 0.06); x = som(f'{tid}{k // 2}', pts[k + 1] - 0.06 - i); p = int(i * 48000); AUD[tk][p:p + len(x)] += x
print(f'[{time.time() - t00:5.0f} s] voz inventada pronta', flush=True)
# ---------------- imagem: sala com teto, persiana e mesa + a astronauta; bruto 4K DEITADO com rotacao, como a Sony grava
if importlib.util.find_spec('skimage'): from skimage import data; ast_ = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
else: ast_ = comum.le_img(os.environ['GMB_ROSTO'])
k = 4.75; g = cv2.resize(ast_[:, 20:430], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC); mk = np.zeros(g.shape[:2], np.uint8)
cv2.ellipse(mk, (int(203 * k), int(112 * k)), (int(88 * k), int(112 * k)), 0, 0, 360, 255, -1); cv2.fillPoly(mk, [(np.array([[150, 205], [260, 205], [385, 250], [400, 512], [15, 512], [30, 250]]) * k).astype(np.int32)], 255)
al = cv2.GaussianBlur(mk, (0, 0), 9).astype(np.float32)[..., None] / 255; W4, H4 = 2160, 3840; Y, X = np.mgrid[0:H4, 0:W4].astype(np.float32)
cena = np.where(Y < 0.17 * H4, 120, np.where(Y < 0.74 * H4, 48 + 26 * ((Y // 28) % 2), 70))[..., None] * np.float32([0.95, 1.0, 1.02]) * (0.8 + 0.4 * (X / W4))[..., None]
ox, oy = int(0.489 * W4 - 203 * k), int(0.364 * H4 - 112 * k); h, w = min(g.shape[0], H4 - oy), g.shape[1]; cena[oy:oy + h, ox:ox + w] = cena[oy:oy + h, ox:ox + w] * (1 - al[:h]) + g[:h] * 0.62 * al[:h]; cena = np.clip(cena, 0, 255).astype(np.uint8)
comum.grava_img(str(T / 'cena.png'), cv2.rotate(cena, cv2.ROTATE_90_CLOCKWISE)); BR = T / 'BRUTOS ÇÃO'; BR.mkdir(exist_ok=True)
for tk, nome in (('D', 'T0001'), ('C', 'T0002')):
    AUD[tk].tofile(T / 'a.f32'); ff('-loop', '1', '-framerate', '30000/1001', '-i', T / 'cena.png', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', T / 'a.f32', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', T / 'deitado.mp4')
    ff('-display_rotation', '90', '-i', T / 'deitado.mp4', '-c', 'copy', BR / f'{nome}.MP4'); os.remove(T / 'deitado.mp4')
print(f'[{time.time() - t00:5.0f} s] brutos inventados prontos', flush=True)
# ---------------- banco, logo e sons inventados, com os numeros que o modelo usa
for i, d in (('6939298', 14), ('10941251', 18)): ff('-f', 'lavfi', '-i', f'testsrc2=s=1920x1080:r=25:d={d}', '-pix_fmt', 'yuv420p', E / 'stock' / f'{i}.mp4')
c2 = cv2.resize(cena[int(0.15 * H4):int(0.15 * H4) + 1920, :], (1215, 1080)); q = np.full((1080, 1920 + 400, 3), 60, np.uint8); q[:, 500:1715] = c2; comum.grava_img(str(T / 'anda.png'), q)
ff('-loop', '1', '-framerate', '25', '-i', T / 'anda.png', '-t', '5', '-vf', "crop=1920:1080:'200+30*t':0", '-pix_fmt', 'yuv420p', E / 'stock' / '5756354.mp4')
if not (E / 'stock' / 'GMB_logo.mp4').exists(): ff('-f', 'lavfi', '-i', 'color=c=white:s=1080x1920:r=30:d=5', '-pix_fmt', 'yuv420p', E / 'stock' / 'GMB_logo.mp4')
ff('-f', 'lavfi', '-i', 'sine=f=110:d=70,tremolo=f=2:d=0.8', E / 'audio' / 'musica' / '5942.mp3')
for i, fr in ((3421, 1200), (503, 500), (3211, 600), (7, 60), (3377, 200), (5348, 800), (2715, 55), (147, 2500)): ff('-f', 'lavfi', '-i', f'sine=f={fr}:d=6', E / 'audio' / 'sfx' / f'{i}.mp3')
# ---------------- o caminho do SKILL.md, na ordem
S = lambda s, *a, mostra=0: roda(PY, f'src/{s}.py', *a, cwd=E, mostra=mostra)
S('trechos', BR / 'T0001.MP4', 0, 40, mostra=1); S('trechos', BR / 'T0002.MP4', 0, 6, mostra=1); D, C = M['TAKES']['D'], M['TAKES']['C']
S('ouvido', D, mostra=4)
def monologo():
    S('espinha', mostra=24)
    for r, t in zip(json.loads((E / 'transcripts' / 'espinha.json').read_text(encoding='utf-8')), M['TRECHOS']):
        confere(abs(r['a'] - t[2]) < 0.35 and abs(r['b'] - t[3]) < 0.35 and r['sim'] > 0.6, f"espinha {r['id']}: {r['a']}-{r['b']} (modelo {t[2]}-{t[3]}), ouviu {r['sim']}")
    confere('larg' in S('rosto', D, mostra=1), 'rosto'); S('rosto', C, mostra=1); larg = np.median([p[3] for p in json.loads((E / 'transcripts' / 'rosto_T0001.json').read_text(encoding='utf-8'))]); confere(0.15 < larg < 0.32, f'largura do rosto {larg:.3f}')
    S('tempos', mostra=8); S('edl', mostra=18); pw = json.loads((E / 'transcripts' / 'palavras_pecas.json').read_text(encoding='utf-8')); confere(set(pw) >= set(FRASES) and all(pw[k] for k in FRASES), 'todo trecho tem palavra com tempo')
    S('segue', '5756354', 0, 4, mostra=2); S('whatsapp/grava', '--foto'); S('whatsapp/grava', mostra=1)
    S('planos_par', mostra=20); S('cor_planos', mostra=6); confere(not S('quais_planos').strip(), 'todos os planos com o numero certo de quadros')
    S('monta', 'cor'); S('camada', 'cache/camada_P0A', mostra=1); S('mix', mostra=6); FINAL = 'cache/final/render_v1.mp4'; S('monta', 'final', FINAL)
    # ---------------- a revisao inteira
    S('revisa', FINAL, mostra=8); S('tremor', FINAL, mostra=6); S('area_segura', FINAL, mostra=3); cf = S('confere_fala', FINAL, mostra=8); S('retranscreve', FINAL, mostra=5); S('gagueira', mostra=3); S('silaba_dupla', mostra=2)
    S('folha_planos', FINAL, 'verify/planos'); S('folha', FINAL, 'verify/f.jpg', 4, 0.5, 2, 4, 6); S('espectro', D, 28.5, 31, 'verify/e.png', '29.3:corte'); S('espectro_cortes', 'fim', 'verify/ec.jpg'); S('pele', FINAL, 6.5, 8, mostra=1); S('cor', FINAL, 6, 9)
    S('energia', D, 29, 30); S('batidas', 'audio/musica/5942.mp3', mostra=1); S('analisa_ref', FINAL, mostra=2); S('capa', 'quadros', 9, 12); S('capa', mostra=1)
    p = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_name,width,height,nb_read_packets', '-of', 'csv=p=0', FINAL], cwd=E, capture_output=True, **comum.TXT).stdout; print(p)
    n = int(subprocess.run([PY, '-c', "import sys; sys.path.insert(0, 'src'); import edl; print(edl.f(edl.FIM))"], cwd=E, capture_output=True, **comum.TXT).stdout); confere(f'h264,1080,1920,{n}' in p and 'aac' in p, f'video final 1080x1920 com {n} quadros')
    eb = subprocess.run(['ffmpeg', '-v', 'info', '-i', FINAL, '-af', 'ebur128=peak=true', '-f', 'null', '-'], cwd=E, capture_output=True, **comum.TXT).stderr; lu = float([l for l in eb.splitlines() if l.strip().startswith('I:')][-1].split()[1]); confere(abs(lu + 14) < 1.0, f'volume {lu} LUFS')
    nota = [float(l.split()[2]) for l in cf.splitlines() if ' x1.0 ' in l]; confere(len(nota) == 8 and np.mean(nota) > 0.75, f'fala conferida no audio final: media {np.mean(nota):.2f}, pior {min(nota):.2f}')
    confere((E / 'capa' / 'GMB - BOLETO FALSO - CAPA (REELS).png').exists(), 'capa')
def outros():
    # ---------------- os outros dois modelos: a linha do tempo abre e saem as palavras, dois planos, a cor, a camada e o som (o take e o mesmo, repetido)
    palav = json.loads((E / 'transcripts' / 'T0001_palavras.json').read_text(encoding='utf-8'))
    for mod, takes, casos in (('entrevista', {'T0001': '0_75'}, {'B': ['P1B_tipoQ'], 'C': ['P1C_iaQ0', 'P1C_r_abre_A10']}), ('conversa', {'T0001': '0_44', 'T0002': '0_128'}, {'A': ['P4A_e_abre_E10', 'P4A_e_ouve1']})):
        P2 = T / f'GMB {mod} ção'; roda(PY, SK / 'scripts' / 'projeto_novo.py', P2, mod, '--aqui'); E2 = P2 / 'edit'
        for t, r in takes.items():
            ff('-stream_loop', '3', '-i', E / D, '-c', 'copy', E2 / 'trechos' / f'{t}_{r}.mov'); (E2 / 'transcripts' / f'rosto_{t}.json').write_text(json.dumps([[i * 0.2, 0.489, 0.364, 0.23] for i in range(800)]), encoding='utf-8')
            (E2 / 'transcripts' / f'{t}_palavras.json').write_text(json.dumps([[a + 40 * n, b + 40 * n, w] for n in range(4) for a, b, w in palav]), encoding='utf-8')
        ff('-ss', '1.2', '-t', '11', '-i', E / D, '-vn', E2 / 'audio' / 'voz_ia' / 'pergunta.mp3'); shutil.copy(E / 'audio' / 'musica' / '5942.mp3', E2 / 'audio' / 'musica' / '5942.mp3')
        for i in (5384, 1349, 3421, 4960, 3211): ff('-f', 'lavfi', '-i', 'sine=f=700:d=6', E2 / 'audio' / 'sfx' / f'{i}.mp3')
        S2 = lambda s, *a, mostra=0: roda(PY, f'src/{s}.py', *a, cwd=E2, mostra=mostra)
        if mod == 'entrevista': S2('ouvido', 'audio/voz_ia/pergunta.mp3')
        S2('palavras', mostra=1)
        for var, planos in casos.items():
            os.environ['VAR'] = var; S2('edl', mostra=1); S2('planos_par', *planos, mostra=len(planos)); S2('cor_planos'); S2('camada', f'cache/camada_{var}', mostra=1); S2('mix', mostra=1)
            confere(all((E2 / 'planos' / f'{p}_cru.mov').exists() for p in planos), f'modelo {mod} {var}')
        os.environ.pop('VAR', None)
if PARTE in ('tudo', 'monologo'): monologo()
if PARTE in ('tudo', 'outros'): outros()
print('\nsaidas em', PJ); print('TESTE OK' if not avisos else 'TESTE COM AVISO: ' + ' | '.join(avisos)); sys.exit(bool(avisos))
