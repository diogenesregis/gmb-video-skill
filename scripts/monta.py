# monta o Reels: cor por plano (LUT) -> concatena -> camada (letreiros + legenda por cima) -> audio -> final
import sys, os, subprocess
sys.path.insert(0, 'src')
from edl import PLANOS, FIM, VERSAO
from comum import TXT
V = VERSAO
FR = '30000/1001'
PY = sys.executable
def run(a):
    r = subprocess.run(a, capture_output=True, **TXT)
    if r.returncode: print(' '.join(a[:6]), '...\n', r.stderr[-1500:]); sys.exit(1)
    return r
etapa = sys.argv[1] if len(sys.argv) > 1 else 'tudo'
if etapa in ('tudo', 'cor'):
    # so recodifica o plano que mudou (cru ou LUT mais novos que o _cor), 3 de cada vez
    from concurrent.futures import ThreadPoolExecutor
    def um(p):
        cru, cor, lut = f"planos/{p['id']}_cru.mov", f"planos/{p['id']}_cor.mp4", f"luts/{p['id']}.cube"
        if not (os.path.exists(cor) and os.path.getmtime(cor) > max(os.path.getmtime(cru), os.path.getmtime(lut))):
            run(['ffmpeg', '-v', 'error', '-y', '-i', cru, '-vf', f"lut3d={lut}:interp=tetrahedral,format=yuv420p",
                 '-c:v', 'libx264', '-preset', 'medium', '-crf', '12', '-r', FR, '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', cor + '.tmp.mp4'])
            os.replace(cor + '.tmp.mp4', cor)
        return "file '" + os.path.abspath(cor).replace(chr(92), '/') + "'"   # barra normal: o concat do ffmpeg no Windows
    with ThreadPoolExecutor(3) as ex: lista = list(ex.map(um, PLANOS))
    with open(f'planos/lista_{V}.txt', 'w', encoding='utf-8') as fh: fh.write('\n'.join(lista) + '\n')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'planos/lista_{V}.txt', '-c', 'copy', f'cache/base_{V}.mp4'])
    print(f'cache/base_{V}.mp4 ok')
if etapa in ('tudo', 'camada'):
    run([PY, 'src/camada.py', f'cache/camada_{V}']); print('camada ok')
if etapa in ('tudo', 'audio'):
    print(run([PY, 'src/mix.py']).stdout)
if etapa in ('tudo', 'final'):
    out = sys.argv[2] if len(sys.argv) > 2 else f'final_{V}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-i', f'cache/base_{V}.mp4', '-framerate', FR, '-i', f'cache/camada_{V}/%04d.png', '-i', f'audio/mix_{V}.wav',
         '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-r', FR,
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000',
         '-movflags', '+faststart', '-t', f'{FIM:.3f}', out])
    print('final ok', out)
