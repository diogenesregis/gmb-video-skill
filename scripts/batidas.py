# grade de batidas de uma trilha: tempo (autocorrelacao do fluxo espectral), fase, energia por trecho
# uso: python src/batidas.py audio/musica/5942.mp3
import sys, subprocess, numpy as np
sys.path.insert(0, 'src'); import comum
def pcm(src, sr=22050):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32), sr
def analisa(src):
    x, sr = pcm(src); hop = 220; n = 2048
    fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, n)), n)[::hop] * np.hanning(n)
    S = np.abs(np.fft.rfft(fr, axis=1)); S = np.log1p(S * 10)
    flux = np.maximum(np.diff(S, axis=0), 0).sum(1); flux = np.concatenate([[0], flux])
    flux = flux - np.convolve(flux, np.ones(50) / 50, 'same'); flux = np.maximum(flux, 0)
    fps = sr / hop
    ac = np.correlate(flux, flux, 'full')[len(flux) - 1:]
    lags = np.arange(len(ac)); bpm = 60 * fps / np.maximum(lags, 1)
    ok = (bpm > 70) & (bpm < 180)
    L = lags[ok][np.argmax(ac[ok])]; tempo = 60 * fps / L
    per = 60 / tempo
    # fase: maximiza a soma do fluxo nos tempos da grade
    best = max(np.arange(0, per, 0.005), key=lambda ph: flux[np.clip(((np.arange(ph, len(x) / sr, per)) * fps).astype(int), 0, len(flux) - 1)].sum())
    rms = [float(np.sqrt(np.mean(x[int(t * sr):int((t + 2) * sr)] ** 2))) for t in np.arange(0, len(x) / sr - 2, 2)]
    return tempo, best, rms, len(x) / sr
for src in sys.argv[1:]:
    t, ph, rms, dur = analisa(src)
    db = [round(20 * np.log10(r + 1e-9), 1) for r in rms]
    print(f'{src}: {t:.1f} bpm, batida {60/t:.3f}s, fase {ph:.3f}s, dur {dur:.1f}s')
    print('  dB a cada 2s:', ' '.join(f'{v:.0f}' for v in db))
