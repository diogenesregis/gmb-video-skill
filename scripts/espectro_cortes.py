# folha de espectrogramas em volta de cada corte de fala (vermelho = onde corta): silaba cortada e palavra vizinha aparecem.
# uso: python src/espectro_cortes.py fim|ini saida.jpg
import sys, subprocess, numpy as np
sys.path.insert(0, 'src')
from PIL import Image, ImageDraw
from scipy.signal import stft
import edl
from comum import fonte_qa
from fala import vel
modo, out = sys.argv[1], sys.argv[2]
sr = 16000; fn = fonte_qa(19); fn2 = fonte_qa(13)
antes, depois = (0.75, 0.55) if modo == 'fim' else (0.45, 0.65)
W, H, HE = 980, 250, 70
pcs = edl.PECAS; cols = 2; lin = (len(pcs) + 1) // 2
S = Image.new('RGB', (W * cols + 20, (H + HE + 34) * lin), (255, 255, 255))
for i, pc in enumerate(pcs):
    c = pc['b'] if modo == 'fim' else pc['a']; a = max(0, c - antes); b = c + depois
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', pc.get('src', getattr(edl, 'RAW', '')), '-map', '0:a:0', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    f, t, Z = stft(x, sr, nperseg=320, noverlap=288, nfft=1024); A = 20 * np.log10(np.abs(Z) + 1e-6)[f <= 6000]
    A = np.clip((A - (A.max() - 72)) / 72, 0, 1)
    im = Image.fromarray((255 - A[::-1] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).convert('RGB')
    X, Y = (i % cols) * (W + 20), (i // cols) * (H + HE + 34); S.paste(im, (X, Y + 24)); d = ImageDraw.Draw(S)
    n = 80; e = 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-6); e = np.clip((e + 75) / 60, 0, 1)
    d.line([(X + k / len(e) * W, Y + 24 + H + HE - 4 - v * (HE - 8)) for k, v in enumerate(e)], fill=(0, 90, 200), width=2)
    px = X + (c - a) / (b - a) * W; d.line((px, Y + 24, px, Y + 24 + H + HE), fill=(220, 0, 0), width=3)
    pal = [w for aa, bb, w, q in edl.PALAVRAS if pc['T'] - 0.02 <= aa < pc['T'] + (pc['b'] - pc['a']) / vel(pc)]
    d.text((X + 4, Y + 2), f"{pc['id']}  {modo} {c:.2f}   \"{' '.join(pal[-4:] if modo == 'fim' else pal[:4])}\"", font=fn, fill=(180, 0, 0))
    k = np.ceil(a * 10) / 10
    while k < b: d.text((X + (k - a) / (b - a) * W - 14, Y + 24 + H + HE - 4 - HE), f'{k:.1f}', font=fn2, fill=(90, 90, 90)); k = round(k + 0.1, 2)
S.save(out, quality=86); print(out, S.size)
