# grava as conversas do edl (CHATS) quadro a quadro, so quando a tela muda -> stock/wpp_<id>.mp4 (2160x3840, tempos reais da fala).
# Precisa do Playwright (Windows: abre o Edge que ja vem no PC; Mac: Chrome, ou o node com o grava.mjs).
# Foto do contato: deixe o arquivo em src/whatsapp/ e ponha foto='arquivo.jpg' na conversa; sem foto, fica a silhueta cinza do app.
# uso: python src/whatsapp/grava.py [id] [--foto]      (--foto: so a ultima tela, em verify/wpp_<id>.png)
import sys, os, json, shutil, pathlib, subprocess
sys.path.insert(0, 'src'); import edl, comum
AQ = pathlib.Path(__file__).resolve().parent; arg = [a for a in sys.argv[1:] if not a.startswith('--')]; foto = '--foto' in sys.argv; FPS = 30000 / 1001
CH = [c for c in edl.CHATS if not arg or c['id'] in arg]
def navegador(p):
    for k in (dict(channel='msedge'), dict(channel='chrome'), {}):
        try: return p.chromium.launch(**k)
        except Exception as e: erro = e
    raise SystemExit(f'nao abri navegador nenhum pro Playwright (rode: python -m playwright install chromium)\n{str(erro)[:300]}')
def grava(nav, c):
    p = nav.new_page(viewport=dict(width=540, height=960), device_scale_factor=1 if foto else 4)
    p.goto((AQ / 'chat.html').as_uri()); p.evaluate('c => monta(c)', c); quadro = lambda t: p.evaluate('([c, t]) => quadro(c, t)', [c, t])
    if foto: quadro(c['n'] / FPS); p.screenshot(path=f"verify/wpp_{c['id']}.png"); p.close(); return
    pasta = f"cache/wpp_{c['id']}"; shutil.rmtree(pasta, ignore_errors=True); os.makedirs(pasta); ts = [i['t'] for i in c['itens'] if i.get('t') is not None]
    chave = lambda t: ([round(min(1, max(0, (t - a) / .2)), 3) for a in ts], any(a - c.get('dig', .8) < t < a for a in ts)); grupos, ant = [], None
    for k in range(c['n']):
        h = chave(k / FPS)
        if h != ant: grupos.append([k, 1]); ant = h
        else: grupos[-1][1] += 1
    lista = ''
    for q, (k, n) in enumerate(grupos):
        quadro(k / FPS); arq = f'{pasta}/{q:04d}.png'; p.screenshot(path=arq); a = os.path.abspath(arq).replace(os.sep, '/'); lista += f"file '{a}'\nduration {1 / FPS:.6f}\n" * n
    with open(f'{pasta}/lista.txt', 'w', encoding='utf-8') as fh: fh.write(lista + f"file '{a}'\n")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{pasta}/lista.txt', '-vf', 'fps=30000/1001,scale=2160:3840,format=yuv420p', '-frames:v', str(c['n']), '-c:v', 'libx264', '-crf', '10', '-preset', 'veryfast',
                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', f"stock/wpp_{c['id']}.mp4"], check=True)
    p.close(); shutil.rmtree(pasta, ignore_errors=True); print(c['id'], c['n'], 'quadros,', len(grupos), 'telas diferentes', flush=True)
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright = None
if sync_playwright:
    with sync_playwright() as p:
        nav = navegador(p)
        for c in CH: grava(nav, c)
        nav.close()
elif shutil.which('node') and os.path.isdir(os.path.expanduser('~/Developer/pw-captura')):      # Mac da agencia
    with open('cache/whatsapp.json', 'w', encoding='utf-8') as fh: json.dump(CH, fh, ensure_ascii=False)
    subprocess.run(['node', 'src/whatsapp/grava.mjs', 'cache/whatsapp.json'] + (['--foto'] if foto else []), check=True)
else: raise SystemExit('falta o Playwright:  python -m pip install playwright')
