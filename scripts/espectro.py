# espectrograma grande de um pedaco do bruto (pra VER silaba repetida, silaba cortada e o ponto certo do corte)
# uso: python src/espectro.py ARQUIVO ini fim saida.png [tempo:rotulo ...]
import sys, subprocess, numpy as np
sys.path.insert(0, 'src')
from PIL import Image, ImageDraw
from comum import fonte_qa
from scipy.signal import stft
src, a, b, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
rot = [x.split(':', 1) for x in sys.argv[5:]]
sr = 16000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a}', '-t', f'{b - a}', '-i', src, '-map', '0:a:0', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
f, t, Z = stft(x, sr, nperseg=320, noverlap=320 - 32, nfft=1024)
S = 20 * np.log10(np.abs(Z) + 1e-6); S = S[f <= 6000]
S = np.clip((S - (S.max() - 75)) / 75, 0, 1)
W, H = 2000, 620
im = Image.fromarray((255 - S[::-1] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert('RGB')
c = Image.new('RGB', (W, H + 190), (255, 255, 255)); c.paste(im, (0, 0)); d = ImageDraw.Draw(c)
fn = fonte_qa(20)
n = int(0.005 * sr); e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)); e = 20 * np.log10(e + 1e-6); e = np.clip((e + 75) / 60, 0, 1)
pts = [(i / len(e) * W, H + 130 - v * 110) for i, v in enumerate(e)]; d.line(pts, fill=(0, 90, 200), width=2)
k = np.ceil(a * 20) / 20
while k < b:
    px = (k - a) / (b - a) * W; forte = abs(k * 10 - round(k * 10)) < 1e-6
    d.line((px, H + 135, px, H + (150 if forte else 142)), fill=(0, 0, 0)); 
    if forte: d.text((px - 22, H + 154), f'{k:.1f}', font=fn, fill=(0, 0, 0))
    k = round(k + 0.05, 3)
for tt, nome in rot:
    px = (float(tt) - a) / (b - a) * W; d.line((px, 0, px, H + 130), fill=(220, 0, 0), width=2); d.text((px + 4, 4), nome, font=fn, fill=(220, 0, 0))
c.save(out)
