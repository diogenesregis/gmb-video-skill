# utilidades comuns, Windows e Mac: texto em UTF-8, imagem com acento no caminho, fonte das folhas de conferencia, chave do Magnific,
# camera lenta por interpolacao (Mac: VTFrameProcessor | Windows: RIFE | reserva: ffmpeg), nuvem do OneDrive e os programas da Apple.
# GMB_SEM_MAC=1 faz o Mac usar as mesmas ferramentas do Windows (serve pra testar).
import os, sys, glob, time, shutil, hashlib, subprocess, platform, tempfile
WIN = platform.system() == 'Windows'
MAC = platform.system() == 'Darwin' and not os.environ.get('GMB_SEM_MAC')
AQUI = os.path.dirname(os.path.abspath(__file__))
TXT = dict(text=True, encoding='utf-8', errors='replace')   # Windows: sem isso, acento no caminho ou na mensagem quebra a leitura
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, 'reconfigure'): _s.reconfigure(encoding='utf-8', errors='replace')

# ---------------- imagem (o cv2.imread/imwrite do Windows nao aceita acento no caminho)
def le_img(arq, modo=1):
    import numpy as np, cv2
    return cv2.imdecode(np.fromfile(arq, np.uint8), modo)
def grava_img(arq, im, q=90):
    import cv2
    ext = os.path.splitext(arq)[1].lower()
    ok, b = cv2.imencode(ext, im, [cv2.IMWRITE_JPEG_QUALITY, q] if ext in ('.jpg', '.jpeg') else [])
    with open(arq, 'wb') as f: f.write(b.tobytes())

def fonte_qa(tam):
    """fonte das etiquetas das folhas de conferencia (nao aparece no video)"""
    from PIL import ImageFont
    for f in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, tam)
    return ImageFont.load_default()
def italica():
    """italico serifado da fala do entrevistador: a Bodoni da agencia, se estiver em fontes/; senao a Instrument Serif (livre), que vem na skill"""
    for n in ('BODONI BK BT BOOK ITALIC.TTF', 'INSTRUMENTSERIF-ITALIC.TTF'):
        if os.path.exists(f'fontes/{n}'): return f'fontes/{n}'
    return 'fontes/POPPINS-LIGHT.TTF'

# ---------------- programas da Apple (src/mac), compilados na 1a vez
def mac_bin(nome):
    """caminho do programa src/mac/<nome>.swift|.m ja compilado (em ~/Library/Caches/gmb-video). None fora do Mac ou se nao compilar"""
    if not MAC: return None
    fonte = next((p for p in (f'{AQUI}/mac/{nome}.swift', f'{AQUI}/mac/{nome}.m') if os.path.exists(p)), None)
    if not fonte: return None
    pasta = os.path.expanduser('~/Library/Caches/gmb-video'); b = f"{pasta}/{nome}-{hashlib.sha1(open(fonte, 'rb').read()).hexdigest()[:10]}"
    if not os.path.exists(b):
        os.makedirs(pasta, exist_ok=True); tmp = f'{b}.{os.getpid()}'
        fw = [x for n in ('Foundation', 'AVFoundation', 'VideoToolbox', 'CoreVideo', 'CoreMedia') for x in ('-framework', n)]
        r = subprocess.run(['swiftc', '-O', fonte, '-o', tmp] if fonte.endswith('.swift') else ['clang', '-fobjc-arc', '-O2', fonte, *fw, '-o', tmp], capture_output=True, **TXT)
        if r.returncode: print(f'{nome} nao compilou (xcode-select --install):', r.stderr[-400:]); return None
        os.replace(tmp, b)
    return b

# ---------------- chave do Magnific
def chave_magnific():
    """chave da API do Magnific SEM gravar em arquivo: variavel MAGNIFIC_API_KEY, ou cofre do sistema
    (Windows: Gerenciador de Credenciais | Mac: Keychain), servico 'magnific-api-key'. Nunca imprimir."""
    k = os.environ.get('MAGNIFIC_API_KEY')
    if k: return k.strip()
    serv = os.environ.get('MAGNIFIC_SERVICO', 'magnific-api-key')
    try:
        import keyring
        if WIN:                       # qualquer nome de usuario serve: a chave guardada pra outra skill da agencia vale aqui
            c = keyring.get_credential(serv, None)
            if c and c.password: return c.password.strip()
        for usuario in (os.environ.get('MAGNIFIC_USUARIO', 'gmb'), 'cab', 'propulse', os.environ.get('USERNAME') or os.environ.get('USER') or ''):
            k = keyring.get_password(serv, usuario)
            if k: return k.strip()
    except Exception:
        pass
    if platform.system() == 'Darwin':
        r = subprocess.run(['security', 'find-generic-password', '-s', serv, '-w'], capture_output=True, **TXT)
        if r.returncode == 0 and r.stdout.strip(): return r.stdout.strip()
    raise SystemExit('chave do Magnific nao encontrada. A propria pessoa guarda uma vez, no terminal (nunca no chat):  python -m keyring set magnific-api-key gmb   (cola a chave quando pedir)')

def transcreve(wav, prompt=None):
    """Whisper local (gratis). Devolve [(inicio, fim, palavra), ...] e o texto (src/ouvido.py)"""
    import ouvido
    r = ouvido.transcribe(wav, language='pt', word_timestamps=True, **({'initial_prompt': prompt} if prompt else {}))
    return [(x['start'], x['end'], x['word'].strip()) for s in r['segments'] for x in s.get('words', [])], r['text'].strip()

# ---------------- ffmpeg
def fps_de(src):
    s = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', src],
                       capture_output=True, **TXT).stdout.strip().splitlines()[0].strip().strip(',')
    a, b = (s.split('/') + ['1'])[:2]; return float(a) / float(b)
_sint = None
def filtro(vf):
    """[-vf, texto]; se o texto passa do que a linha de comando do Windows aguenta (32 mil letras), vai por arquivo"""
    global _sint
    if len(vf) < 8000: return ['-vf', vf]
    if _sint is None:
        v = subprocess.run(['ffmpeg', '-version'], capture_output=True, **TXT).stdout.split()
        n = v[2].lstrip('nN') if len(v) > 2 else ''; _sint = '-filter_script:v' if n[:1].isdigit() and int(n.split('.')[0]) < 7 else '-/filter:v'
    arq = os.path.join(tempfile.gettempdir(), f'gmb_filtro_{os.getpid()}_{abs(hash(vf)) % 10 ** 8}.txt')
    with open(arq, 'w', encoding='utf-8') as fh: fh.write(vf)
    return [_sint, arq]

def _rife():
    for c in (os.environ.get('RIFE', ''), shutil.which('rife-ncnn-vulkan') or '', *glob.glob('ferramentas/rife*/rife-ncnn-vulkan*'),
              *glob.glob(os.path.expanduser('~/rife*/rife-ncnn-vulkan*')), *glob.glob('C:/ferramentas/rife*/rife-ncnn-vulkan.exe')):
        if c and os.path.isfile(c): return c
    return None
def interpola(src1, src2, fator, n_saida):
    """gera src2 (29,97 qps) com n_saida quadros a partir de src1, criando quadros intermediarios.
    fator = quadros de saida por quadro de entrada (2,0 = camera lenta 50%; 1,25 = 24->29,97 sem engasgo)."""
    modo = os.environ.get('GMB_INTERP') or os.environ.get('CAB_INTERP', '')
    apple = mac_bin('interp') if modo in ('', 'mac') else None
    if apple:
        r = subprocess.run([apple, src1, src2, f'{fator:.5f}'], capture_output=True, **TXT)
        if r.returncode == 0: return 'VTFrameProcessor'
        print('interp do Mac falhou, tentando outro:', r.stderr[-300:])
    rife = _rife() if modo in ('', 'rife') else None
    if rife:
        tmp = tempfile.mkdtemp(prefix='gmb_rife_')
        ent, sai = os.path.join(tmp, 'in'), os.path.join(tmp, 'out'); os.makedirs(ent); os.makedirs(sai)
        subprocess.run(['ffmpeg', '-v', 'error', '-i', src1, os.path.join(ent, '%08d.png')], check=True)
        r = subprocess.run([rife, '-i', ent, '-o', sai, '-n', str(int(n_saida) + 2), '-m', os.environ.get('RIFE_MODELO', 'rife-v4.6'), '-f', '%08d.png'],
                           capture_output=True, cwd=os.path.dirname(rife), **TXT)
        if r.returncode == 0 and len(os.listdir(sai)) >= n_saida:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30000/1001', '-i', os.path.join(sai, '%08d.png'),
                            '-c:v', 'libx264', '-preset', 'fast', '-crf', '8', '-pix_fmt', 'yuv420p', src2], check=True)
            shutil.rmtree(tmp, ignore_errors=True)
            return 'RIFE'
        print('RIFE falhou, usando o ffmpeg:', (r.stderr or '')[-300:])
        shutil.rmtree(tmp, ignore_errors=True)
    # reserva: ffmpeg (mais artefato em movimento rapido; serve pra plano curto e lento)
    sfps = fps_de(src1)
    alvo = sfps * fator   # quadros por segundo do tempo original
    vf = f"minterpolate=fps={alvo:.5f}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=PTS*{alvo / 29.97003:.6f},fps=30000/1001"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src1, '-vf', vf, '-frames:v', str(int(n_saida) + 2), '-c:v', 'libx264', '-preset', 'fast',
                    '-crf', '8', '-pix_fmt', 'yuv420p', src2], check=True)
    return 'ffmpeg-minterpolate'

# ---------------- OneDrive
def hidrata(arq):
    """arquivo so na nuvem: a leitura forca o download; se o OneDrive estiver fechado, abre e tenta de novo"""
    for k in range(4):
        try:
            with open(arq, 'rb') as fh:
                while fh.read(1 << 24): pass
            return True
        except OSError as e:
            print(f'{os.path.basename(arq)}: {e.strerror}. Abrindo o OneDrive e tentando de novo ...', flush=True)
            if platform.system() == 'Darwin': subprocess.run(['open', '-a', 'OneDrive'])
            for p in (os.environ.get('LOCALAPPDATA', '') + '/Microsoft/OneDrive/OneDrive.exe', 'C:/Program Files/Microsoft OneDrive/OneDrive.exe'):
                if os.path.exists(p): subprocess.Popen([p, '/background']); break
            time.sleep(12)
    raise SystemExit(f'o OneDrive nao entregou {arq}: abra o app do OneDrive e rode de novo')
def liberar_nuvem(path):
    """devolve o original pro OneDrive (libera o disco) sem apagar nada. Mac: evict compilado | Windows: attrib +U -P"""
    try:
        if WIN: subprocess.run(['attrib', '+U', '-P', path], capture_output=True)
        elif mac_bin('evict'): subprocess.run([mac_bin('evict'), path], capture_output=True)
    except Exception:
        pass
