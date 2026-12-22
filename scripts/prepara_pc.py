# prepara o computador pra skill da GMB (uma vez, e de novo quando a skill atualizar): instala as bibliotecas que faltam, confere o ffmpeg e
# TESTA de verdade rosto, recorte de pessoa, camera lenta e tela de WhatsApp. So siga quando terminar em TUDO PRONTO. Tudo gratis.
# uso: python <skill>/scripts/prepara_pc.py
import os, sys, shutil, importlib.util, platform, subprocess, tempfile, time
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQ)
from comum import MAC, WIN, TXT
falta = []
def ok(c, s, resolve=''):
    print(('ok    ' if c else 'FALTA ') + s + ('' if c else f'  ->  {resolve}'), flush=True)
    if not c: falta.append(s)
    return c
print(f'{platform.system()} {platform.machine()}, Python {platform.python_version()} ({sys.executable})')
ok(sys.version_info >= ((3, 9) if MAC else (3, 10)), 'versao do Python', 'winget install Python.Python.3.12   (feche e abra o terminal)')
libs = {'numpy': 'numpy', 'PIL': 'pillow', 'scipy': 'scipy', 'cv2': 'opencv-python-headless<5'}
if not MAC: libs.update({'onnxruntime': 'onnxruntime', 'faster_whisper': 'faster-whisper', 'keyring': 'keyring', 'playwright': 'playwright'})
pip = [p for m, p in libs.items() if importlib.util.find_spec(m) is None]
if pip and not MAC: print('instalando:', ', '.join(pip), flush=True); subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *pip]); importlib.invalidate_caches()
for m, p in libs.items(): ok(importlib.util.find_spec(m) is not None, f"biblioteca {p.split('<')[0]}", f'"{sys.executable}" -m pip install "{p}"')
if ok(bool(shutil.which('ffmpeg') and shutil.which('ffprobe')), 'ffmpeg e ffprobe', 'winget install Gyan.FFmpeg   (feche e abra o terminal)' if WIN else 'brew install ffmpeg'):
    fs = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, **TXT).stdout.split()
    sem = [f for f in ('lut3d', 'perspective', 'zscale', 'tonemap', 'minterpolate', 'loudnorm', 'ebur128', 'acompressor', 'atempo', 'gblur', 'colorbalance', 'vignette', 'overlay', 'scdet') if f not in fs]
    ok(not sem, 'filtros do ffmpeg', f'este ffmpeg nao tem {sem}: instale o completo (' + ('winget install Gyan.FFmpeg' if WIN else 'brew install ffmpeg-full') + ')')
if MAC:
    wh = os.environ.get('WHISPER_PY') or os.path.expanduser('~/Developer/whisper-venv/bin/python')
    ok(importlib.util.find_spec('mlx_whisper') is not None or (os.path.exists(wh) and subprocess.run([wh, '-c', 'import mlx_whisper'], capture_output=True).returncode == 0), 'Whisper (mlx-whisper)', 'veja references/instalacao.md, parte do Mac')
if not falta:      # testes de verdade, com material inventado e pasta com acento
    import numpy as np, cv2, visao, comum
    from PIL import ImageFont
    aqui = os.getcwd(); d = tempfile.mkdtemp(prefix='gmb ação '); os.chdir(d)
    def testa(nome, fn, resolve='mande esta linha no chat'):
        t = time.time()
        try: r = fn(); ok(bool(r), f'teste: {nome} ({time.time() - t:.0f} s)', resolve)
        except (Exception, SystemExit) as e: ok(False, f'teste: {nome}', f'{type(e).__name__}: {str(e)[:300]}')
    im = np.full((640, 360, 3), 90, np.uint8); cv2.circle(im, (180, 200), 70, (150, 170, 210), -1)
    testa('rosto', lambda: len(visao.rostos([im])) == 1)
    testa('recorte de pessoa', lambda: visao.mascara_imagem(im).shape == (640, 360))
    testa('fontes', lambda: all(ImageFont.truetype(os.path.join(AQ, '..', 'assets', 'fontes', n), 40).getlength('ção') > 0 for n in ('POPPINS-BOLD.TTF', 'POPPINS-LIGHT.TTF', 'INSTRUMENTSERIF-ITALIC.TTF')))
    def lenta():
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=360x640:r=25:d=1', '-pix_fmt', 'yuv420p', 'a.mov'], check=True)
        print('      camera lenta por:', comum.interpola('a.mov', 'b.mov', 1.19880, 26)); return os.path.getsize('b.mov') > 1000
    testa('camera lenta', lenta)
    def tela():
        import json
        for p in ('src/whatsapp', 'verify', 'cache', 'stock', 'fontes'): os.makedirs(p, exist_ok=True)
        for n in os.listdir(f'{AQ}/whatsapp'): shutil.copy2(f'{AQ}/whatsapp/{n}', f'src/whatsapp/{n}') if os.path.isfile(f'{AQ}/whatsapp/{n}') else None
        shutil.copy2(f'{AQ}/comum.py', 'src/comum.py'); shutil.copy2(f'{AQ}/../assets/fontes/InterTight-VariableFont_wght.ttf', 'fontes/')
        with open('src/edl.py', 'w', encoding='utf-8') as fh: fh.write("CHATS = [dict(id='x', n=30, hora='14:32', nome='+55 11 90417-2268', itens=[dict(tipo='msg', texto='Olá! Não é golpe.', h='14:32')])]\n")
        r = subprocess.run([sys.executable, 'src/whatsapp/grava.py', '--foto'], capture_output=True, **TXT)
        if not os.path.exists('verify/wpp_x.png'): raise RuntimeError((r.stderr or r.stdout)[-300:])
        return comum.le_img('verify/wpp_x.png').std() > 5
    testa('tela de WhatsApp', tela, 'precisa do Microsoft Edge ou do Chrome instalado')
    os.chdir(aqui); shutil.rmtree(d, ignore_errors=True)
print('\nTUDO PRONTO.' + ('' if MAC else ' O Whisper baixa sozinho na 1a transcricao (~1,6 GB).') if not falta else '\nAINDA FALTA: ' + '; '.join(falta))
sys.exit(bool(falta))
