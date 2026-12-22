# analisa um video de referencia: cortes (scdet), duracao media de plano, cor por plano e folha com um quadro por plano
import sys
sys.path.insert(0, 'src')
import json, subprocess, re, os
from comum import fonte_qa, TXT
import numpy as np
from PIL import Image, ImageDraw
src = sys.argv[1]; nome = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(os.path.basename(src))[0]
OUT = 'ref'; os.makedirs(OUT, exist_ok=True)
info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,color_transfer,color_primaries,sample_rate,channels', '-of', 'json', src], capture_output=True, **TXT).stdout)
dur = float(info['format']['duration'])
v = [s for s in info['streams'] if s['codec_type'] == 'video'][0]
print(nome, '%.2fs' % dur, v['width'], 'x', v['height'], v['r_frame_rate'], v.get('pix_fmt'), v.get('color_transfer'))
log = subprocess.run(['ffmpeg', '-v', 'info', '-i', src, '-vf', 'scale=270:480,scdet=threshold=9', '-an', '-f', 'null', '-'], capture_output=True, **TXT).stderr
cortes = [float(m) for m in re.findall(r'lavfi\.scd\.time:\s*([\d.]+)', log)]
bordas = [0.0] + cortes + [dur]
planos = [(a, b) for a, b in zip(bordas[:-1], bordas[1:]) if b - a > 0.08]
dl = [b - a for a, b in planos]
print('planos: %d | duracao media %.2fs | mediana %.2fs | min %.2f | max %.2f' % (len(planos), np.mean(dl), np.median(dl), min(dl), max(dl)))
fnt = fonte_qa(18)
ims = []; stats = []
for i, (a, b) in enumerate(planos):
    t = (a + b) / 2
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', 'scale=216:384', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    if len(raw) < 216 * 384 * 3: continue
    im = np.frombuffer(raw, np.uint8).reshape(384, 216, 3)
    f = im.astype(np.float32) / 255
    luma = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    mx, mn = f.max(2), f.min(2); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    stats.append({'i': i, 'ini': round(a, 2), 'fim': round(b, 2), 'rgb': [round(float(x), 3) for x in f.reshape(-1, 3).mean(0)],
                  'luma_p5_50_95': [round(float(np.percentile(luma, p)), 3) for p in (5, 50, 95)], 'sat': round(float(sat.mean()), 3)})
    pil = Image.fromarray(im); d = ImageDraw.Draw(pil)
    d.rectangle([0, 0, 216, 24], fill=(0, 0, 0)); d.text((4, 2), f'{i} {a:.1f}-{b:.1f}', fill=(255, 220, 0), font=fnt)
    ims.append(pil)
cols = 8
rows = (len(ims) + cols - 1) // cols
folha = Image.new('RGB', (216 * cols, 384 * rows), (0, 0, 0))
for k, im in enumerate(ims):
    folha.paste(im, ((k % cols) * 216, (k // cols) * 384))
folha.save(f'{OUT}/{nome}_planos.jpg', quality=85)
json.dump({'dur': dur, 'video': v, 'planos': stats}, open(f'{OUT}/{nome}.json', 'w', encoding='utf-8'), indent=1)
lum = np.array([s['luma_p5_50_95'] for s in stats]); sat = np.array([s['sat'] for s in stats]); rgb = np.array([s['rgb'] for s in stats])
print('luma p5/p50/p95 media: %s | saturacao media %.3f | RGB medio %s' % (lum.mean(0).round(3), sat.mean(), rgb.mean(0).round(3)))
