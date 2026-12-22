# folha de conferencia da area segura do Reels: quadros do video com as zonas proibidas pintadas por cima
# (y > 1536 = legenda/@ do Instagram; x > 930 com y 950-1536 = icones; y < 190 so coisa sem importancia).
# uso: python src/area_segura.py cache/final/render_v1.mp4 [passo_s]
import sys, subprocess, numpy as np
sys.path.insert(0, 'src')
from comum import TXT
from PIL import Image, ImageDraw
src = sys.argv[1]; passo = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, **TXT).stdout)
ts = np.arange(0.3, dur, passo)
w, h = 216, 384; k = w / 1080
cols = []
for t in ts:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(h, w, 3)).convert('RGBA')
    z = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(z)
    d.rectangle((0, 1536 * k, w, h), fill=(255, 0, 0, 70)); d.rectangle((930 * k, 950 * k, w, 1536 * k), fill=(255, 0, 0, 70)); d.rectangle((0, 0, w, 190 * k), fill=(255, 160, 0, 45))
    im.alpha_composite(z); ImageDraw.Draw(im).text((3, 3), f'{t:.1f}s', fill=(255, 255, 0, 255))
    cols.append(im.convert('RGB'))
n = 12
S = Image.new('RGB', (w * n, h * ((len(cols) + n - 1) // n)))
for i, c in enumerate(cols): S.paste(c, ((i % n) * w, (i // n) * h))
S.save('verify/area_segura.jpg', quality=82); print('verify/area_segura.jpg', len(cols), 'quadros')
