# recorta trechos dos brutos em 4K, quadro exato (x264 crf 12 + audio PCM), em trechos/<nome>_<ini>_<fim>.mov
# iPhone HDR (HLG/PQ) vira SDR bt709 e 29,97 qps constante. --liberar devolve o original pro OneDrive depois (nao apaga nada).
# uso: python src/trechos.py BRUTO INI FIM [--liberar]      ou      python src/trechos.py --lista trechos.txt [--liberar]
#      (trechos.txt: uma linha por trecho -> caminho_do_bruto;ini;fim)
import sys, os, json, subprocess
sys.path.insert(0, 'src')
from comum import liberar_nuvem, hidrata, TXT
def info(f):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,color_transfer,r_frame_rate,avg_frame_rate',
                                   '-of', 'json', f], capture_output=True, **TXT).stdout or '{}')
    v = [s for s in j.get('streams', []) if s.get('codec_type') == 'video']
    return v[0] if v else {}
def corta(f, a, b, liberar=False):
    nome = os.path.splitext(os.path.basename(f))[0]
    os.makedirs('trechos', exist_ok=True)
    out = f'trechos/{nome}_{a:g}_{b:g}.mov'
    if os.path.exists(out) and os.path.getsize(out) > 0: print('ja existe', out); return out
    hidrata(f)           # arquivo so na nuvem: ler uma vez forca o download
    v = info(f)
    vf = []
    if v.get('color_transfer') in ('arib-std-b67', 'smpte2084'):
        vf = ['zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=mobius:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p']
    if v.get('r_frame_rate') != v.get('avg_frame_rate') or v.get('r_frame_rate') not in ('30000/1001', '24000/1001', '25/1', '30/1', '24/1', '60000/1001'):
        vf.append('fps=30000/1001')   # celular com quadro variavel
    cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-i', f, '-t', f'{b - a:.3f}', '-map', '0:v:0', '-map', '0:a:0?']
    if vf: cmd += ['-vf', ','.join(vf)]
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', out]
    r = subprocess.run(cmd, capture_output=True, **TXT)
    if r.returncode: print('ERRO', nome, r.stderr[-500:]); return None
    print('ok', out)
    if liberar: liberar_nuvem(f)
    return out
if __name__ == '__main__':
    lib = '--liberar' in sys.argv; args = [x for x in sys.argv[1:] if x != '--liberar']
    if args and args[0] == '--lista':
        for linha in open(args[1], encoding='utf-8'):
            if linha.strip() and not linha.startswith('#'):
                c, a, b = [x.strip() for x in linha.split(';')]
                corta(c, float(a), float(b), lib)
    else:
        corta(args[0], float(args[1]), float(args[2]), lib)
