# clipe de banco DEITADO em que a camera anda: recorta em pe SEGUINDO o rosto (suave, subpixel), pra pessoa nao sair de quadro.
# uso: python src/segue.py <id> <t0> <duracao> [zoom0 zoom1] [cy]   -> stock/<id>_seg.mp4 (1080x1920, 29,97, quadro a quadro)
import sys, re, subprocess
sys.path.insert(0, 'src')
import numpy as np, cv2
from comum import TXT
from visao import rostos
i, t0, dur = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); z0, z1 = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (1.03, 1.08)
cy = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
src = f'stock/{i}.mp4'; W, H = map(int, re.findall(r'\d+', subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src], capture_output=True, **TXT).stdout)[:2])
n = int(round(dur * 30000 / 1001)); h_ = round(960 * H / W / 2) * 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-i', src, '-frames:v', str(n), '-vf', f'scale=960:{h_}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
Q = np.frombuffer(raw[:len(raw) // (960 * h_ * 3) * 960 * h_ * 3], np.uint8).reshape(-1, h_, 960, 3)
P = {a: r[0] for a, r in enumerate(rostos(list(Q))) if r}
if len(P) < 3: raise SystemExit('nao achei rosto neste trecho: use o clipe sem o segue.py (SB com cx fixo)')
k = np.array(sorted(P)); x = np.interp(np.arange(n), k, [P[a] for a in k])
x = np.array([np.median(x[max(0, a - 3):a + 4]) for a in range(n)]); s = 9.0; g = np.exp(-0.5 * (np.arange(-27, 28) / s) ** 2); g /= g.sum()
xs = np.convolve(np.pad(x, 27, mode='reflect', reflect_type='odd'), g, 'valid')          # sem tranco: gaussiana de ~0,3 s
print(f'{len(P)}/{n} quadros com rosto | x de {xs[0]:.3f} a {xs[-1]:.3f} | maior passo {np.abs(np.diff(xs)).max() * W:.1f} px do bruto | sobra do rosto vs recorte {np.abs(x - xs).max() * W:.0f} px')
le = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-i', src, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
gr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30000/1001', '-i', '-', '-an', '-c:v', 'libx264', '-crf', '10', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', f'stock/{i}_seg.mp4'], stdin=subprocess.PIPE)
for a in range(n):
    b = le.stdout.read(W * H * 3)
    if len(b) < W * H * 3: print('acabou o clipe no quadro', a); break
    q = np.frombuffer(b, np.uint8).reshape(H, W, 3); z = z0 + (z1 - z0) * a / max(1, n - 1); e = 1920 * z / H; lw = 1080 / e / 2
    cx = min(max(xs[a] * W, lw), W - lw); cyp = min(max(cy * H, 960 / e), H - 960 / e)
    if e < 0.95: q = cv2.GaussianBlur(q, (0, 0), 0.35 / e)
    gr.stdin.write(cv2.warpAffine(q, np.float32([[e, 0, 540 - e * cx], [0, e, 960 - e * cyp]]), (1080, 1920), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).tobytes())
gr.stdin.close(); gr.wait(); le.terminate(); print('ok', f'stock/{i}_seg.mp4', n, 'quadros')
