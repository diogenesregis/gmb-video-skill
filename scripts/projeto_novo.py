# prepara um projeto novo de video da GMB:  python <pasta_da_skill>/scripts/projeto_novo.py "<pasta do projeto>" [entrevista|conversa|monologo] [--aqui]
#   entrevista (padrao): entrevistador fora de quadro  |  conversa: dois takes, as duas pessoas em quadro  |  monologo: ele sozinho, com a abertura de suspense
# cria <projeto>/edit, <projeto>/POSTAR e <projeto>/ENVIAR CLIENTE; copia scripts, fontes, modelos e sons; o modelo escolhido vira src/edl.py.
# Rodar de novo na mesma pasta ATUALIZA os scripts e nao mexe no edl.py. Nao apaga nada.
# Arquivo pesado (bruto 4K, planos, final) fica no disco local: no Mac, por atalho pra ~/Developer/_render/<projeto>; no Windows o projeto
# inteiro mora FORA do OneDrive (ex.: Videos) e so a POSTAR vai pra la.
import sys, os, glob, shutil, re, unicodedata
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(SK, 'scripts'))
from comum import WIN, hidrata
arg = [a for a in sys.argv[1:] if not a.startswith('--')]
if not arg: raise SystemExit('uso: python projeto_novo.py "<pasta do projeto>" [entrevista|conversa|monologo]')
proj = os.path.abspath(arg[0]); ed = os.path.join(proj, 'edit'); qual = (arg[1] if len(arg) > 1 else 'entrevista').lower()
MODELOS = {'entre': 'edl_modelo.py', 'conve': 'edl_modelo_conversa.py', 'monol': 'edl_modelo_monologo.py'}
MODELO = MODELOS.get(qual[:5])
if not MODELO: raise SystemExit(f'modelo "{qual}" nao existe: use entrevista, conversa ou monologo')
ATALHO = not WIN and not os.environ.get('GMB_SEM_ATALHO')
if not ATALHO and 'onedrive' in proj.lower() and '--aqui' not in sys.argv:
    raise SystemExit(f'PAREI: {proj} esta dentro do OneDrive, e video grande trava la. Crie o projeto fora dele, por exemplo:\n  "{os.path.join(os.path.expanduser("~"), "Videos", os.path.basename(proj))}"\nNo fim, copie so a pasta POSTAR pro OneDrive. (--aqui cria aqui mesmo assim)')
for d in ('src', 'fontes', 'modelos', 'audio/musica', 'audio/sfx', 'audio/voz_ia', 'luts', 'verify/cortes', 'transcripts/falas', 'capa', 'previa', 'render', 'antigos'):
    os.makedirs(os.path.join(ed, d), exist_ok=True)
for d in ('POSTAR', 'ENVIAR CLIENTE'): os.makedirs(os.path.join(proj, d), exist_ok=True)
for n in os.listdir(os.path.join(SK, 'scripts')):
    a, b = os.path.join(SK, 'scripts', n), os.path.join(ed, 'src', n)
    if n in ('projeto_novo.py', 'prepara_pc.py', '__pycache__', '.DS_Store'): continue
    if n.startswith('edl_modelo'):
        if n != MODELO or os.path.exists(os.path.join(ed, 'src', 'edl.py')): continue
        b = os.path.join(ed, 'src', 'edl.py')
    if os.path.isdir(a): shutil.copytree(a, b, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
    else: shutil.copy2(a, b)
for sub, dst in (('fontes', 'fontes'), ('modelos', 'modelos'), ('sfx', 'audio/sfx')):
    for a in glob.glob(os.path.join(glob.escape(SK), 'assets', sub, '*')):
        b = os.path.join(ed, dst, os.path.basename(a))
        if not os.path.exists(b): shutil.copy2(a, b)
# ---------------- pastas pesadas
nome = unicodedata.normalize('NFD', os.path.basename(proj)); nome = re.sub(r'[^A-Za-z0-9]+', '_', ''.join(c for c in nome if unicodedata.category(c) != 'Mn')).strip('_')
cache = os.path.join(os.path.expanduser('~'), 'Developer', '_render', nome) if ATALHO else os.path.join(ed, 'cache')
os.makedirs(os.path.join(cache, 'final'), exist_ok=True)
for d in ('planos', 'lento', 'trechos', 'stock'):
    if ATALHO: os.makedirs(os.path.join(cache, d), exist_ok=True)
    p = os.path.join(ed, d)
    if os.path.lexists(p): continue
    if ATALHO: os.symlink(os.path.join(cache, d), p, target_is_directory=True)
    else: os.makedirs(p)
if ATALHO and not os.path.lexists(os.path.join(ed, 'cache')): os.symlink(cache, os.path.join(ed, 'cache'), target_is_directory=True)
# ---------------- o que nao vai no repositorio: logo animado e a italica da agencia (procura no OneDrive e nas fontes do computador)
casa = glob.escape(os.path.expanduser('~'))
raizes = [r for v in ('OneDrive', 'OneDriveCommercial', 'OneDriveConsumer') if os.environ.get(v) for r in [glob.escape(os.environ[v])]] + [f'{casa}/OneDrive*', f'{casa}/Library/CloudStorage/OneDrive*']
def acha(*padroes):
    for r in raizes:
        for meio in ('', '*/', '*/*/'):
            for p in padroes:
                for x in sorted(glob.glob(f'{r}/{meio}{p}')):
                    if os.path.isfile(x): return x
def traz(destino, achado, falta):
    b = os.path.join(ed, destino)
    if os.path.exists(b): return
    if achado: hidrata(achado); shutil.copyfile(achado, b); print('achei', os.path.basename(achado), '->', destino)
    else: print('NAO ACHEI', falta)
traz('stock/GMB_logo.mp4', acha('UTILIZAVEIS/ARQUIVOS/LOGOS/GMB.mp4', 'UTILIZAVEIS/FINALIZA*/GMB.mp4'), 'o logo animado (GMB.mp4, na pasta UTILIZAVEIS da agencia): copie pra edit/stock/GMB_logo.mp4')
if not os.path.exists(os.path.join(ed, 'fontes', 'BODONI BK BT BOOK ITALIC.TTF')):
    loc = [os.path.expanduser('~/Library/Fonts'), 'C:/Windows/Fonts', os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft/Windows/Fonts')]
    b = next((x for d in loc for x in glob.glob(f'{glob.escape(d)}/*') if os.path.basename(x).lower() == 'bodoni bk bt book italic.ttf'), None) or acha('FONTES*/BODONI BK BT BOOK ITALIC.TTF', 'FONTES*/*/BODONI BK BT BOOK ITALIC.TTF')
    if b: hidrata(b); shutil.copyfile(b, os.path.join(ed, 'fontes', 'BODONI BK BT BOOK ITALIC.TTF')); print('achei a Bodoni da agencia')
    else: print('sem a Bodoni: a fala do entrevistador sai em Instrument Serif Italic, que ja vem na skill')
print('projeto pronto em', ed, '| modelo:', MODELO)
print('arquivos pesados em', cache)
print(f'proximo passo: cd "{ed}" e seguir o SKILL.md')
