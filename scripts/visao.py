# o OLHO da skill: onde esta o rosto e o recorte da pessoa. Mac: Vision da Apple (src/mac) | Windows: YuNet (OpenCV) e MODNet (onnxruntime),
# os dois livres e ja na skill (edit/modelos). A resposta sai na mesma escala nos dois.
import os, sys, shutil, subprocess, tempfile
import numpy as np, cv2
from comum import AQUI, MAC, TXT, mac_bin, le_img, grava_img
def modelo(nome):
    for d in ('modelos', os.path.join(AQUI, '..', 'modelos'), os.path.join(AQUI, '..', 'assets', 'modelos'), os.path.expanduser('~/.claude/skills/gmb-video/assets/modelos')):
        if os.path.exists(os.path.join(d, nome)): return open(os.path.join(d, nome), 'rb').read()      # lido em bytes: acento no caminho nao atrapalha
    raise SystemExit(f'falta o modelo {nome}: rode o projeto_novo.py de novo nesta pasta')
# ---------------- rosto
_yn = None
def rostos(imgs):
    """pra cada imagem (BGR ou cinza): (x, y, largura) do MAIOR rosto, de 0 a 1 com a origem no alto, ou None"""
    global _yn
    b = mac_bin('rosto')
    if b:
        tmp = tempfile.mkdtemp(prefix='rosto_'); res = [None] * len(imgs)
        for k, im in enumerate(imgs): cv2.imwrite(f'{tmp}/{k:05d}.jpg', im)
        for l in subprocess.run([b, tmp], capture_output=True, **TXT).stdout.splitlines():
            f, x, y, w = l.split()
            if x != 'nan': res[int(f.split('.')[0])] = (float(x), float(y), float(w))
        shutil.rmtree(tmp, ignore_errors=True); return res
    res = []
    for im in imgs:
        h, w = im.shape[:2]; im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else np.ascontiguousarray(im)
        if _yn is None: _yn = cv2.FaceDetectorYN.create('onnx', np.frombuffer(modelo('yunet.onnx'), np.uint8), np.array([], np.uint8), (w, h), 0.6, 0.3, 50)
        _yn.setInputSize((w, h)); fs = _yn.detect(im)[1]
        if fs is None: res.append(None); continue
        x, y, fw, fh = [float(v) for v in max(fs, key=lambda f: f[2] * f[3])[:4]]
        res.append(((x + fw / 2) / w, (y + fh * 0.566) / h, fw * 1.17 / w))      # caixa do YuNet -> caixa do Vision (medido nos takes da GMB)
    return res
# ---------------- recorte da pessoa
def motor(): return 'apple' if mac_bin('mascara_video') else 'modnet inteiro'      # vai na assinatura do cache da abertura
_mn = None
def _modnet(f, r=None, lado=384):
    """mascara 0-1 do MODNet, no tamanho da imagem (BGR). Com o rosto r (x, y, largura), olha so a janela em volta da pessoa, da cabeca ate
    embaixo: ele foi treinado com retrato e se perde em plano aberto. O modelo e o inteiro: o reduzido (6 MB) apagava o rosto em algumas imagens"""
    global _mn
    if _mn is None:
        import onnxruntime as ort
        o = ort.SessionOptions(); o.log_severity_level = 3; _mn = ort.InferenceSession(modelo('modnet.onnx'), o, providers=['CPUExecutionProvider'])
    H, W = f.shape[:2]; x0, y0, x1 = 0, 0, W
    if r: fw = r[2] * W; x0, x1, y0 = int(max(0, r[0] * W - fw * 2.2)), int(min(W, r[0] * W + fw * 2.2)), int(max(0, r[1] * H - fw * 1.6))
    q = f[y0:, x0:x1]; h, w = q.shape[:2]; k = lado / min(h, w); tw, th = max(1, round(w * k / 32)) * 32, max(1, round(h * k / 32)) * 32
    x = cv2.resize(q, (tw, th), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 127.5 - 1
    p = np.clip(cv2.resize(_mn.run(None, {_mn.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0], (w, h), interpolation=cv2.INTER_LINEAR), 0, 1)
    m = np.zeros((H, W), np.float32); m[y0:, x0:x1] = p; return np.maximum(m, _miolo(H, W, r)) if r else m
_mi = {}
def _miolo(H, W, r):
    """o miolo do rosto, com a borda macia: entra SEMPRE na mascara, pra luz nunca apagar em cima do rosto"""
    k = (H, W) + tuple(round(v, 3) for v in r)
    if k not in _mi:
        e = np.zeros((H, W), np.float32); fw = r[2] * W; cv2.ellipse(e, (int(r[0] * W), int(r[1] * H)), (int(fw * 0.36), int(fw * 0.48)), 0, 0, 360, 1.0, -1); _mi.clear(); _mi[k] = cv2.GaussianBlur(e, (0, 0), fw * 0.05)
    return _mi[k]
def _guia(f, m, r, eps=1e-4):
    """filtro guiado: leva a borda da mascara pequena ate a borda de verdade da imagem grande (cabelo, ombro)"""
    I = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; bx = lambda x: cv2.boxFilter(x, -1, (r, r), borderType=cv2.BORDER_REFLECT)
    mi, mm = bx(I), bx(m); a = (bx(I * m) - mi * mm) / (bx(I * I) - mi * mi + eps); return np.clip(bx(a) * I + bx(mm - a * mi), 0, 1)
def mascara_imagem(im):
    """mascara da pessoa (0-255) numa imagem BGR, em alta: capa e quadro parado"""
    b = mac_bin('recorte_pessoa')
    if b:
        tmp = tempfile.mkdtemp(prefix='masc_'); cv2.imwrite(f'{tmp}/a.png', im); subprocess.run([b, f'{tmp}/a.png', f'{tmp}/m.png'], check=True, capture_output=True)
        m = cv2.imread(f'{tmp}/m.png', 0); shutil.rmtree(tmp, ignore_errors=True); return m
    m = _modnet(im, rostos([im])[0]); return (_guia(im, m.astype(np.float32), max(9, min(im.shape[:2]) // 90 | 1)) * 255 + 0.5).astype(np.uint8)
def mascara_video(ent, sai, w=1080, h=1920):
    """mascara 8 bits de cada quadro do video 'ent', crua e em sequencia, no arquivo 'sai' (w x h)"""
    b = mac_bin('mascara_video')
    with open(sai + '.parte', 'wb') as fo:
        if b: subprocess.run([b, ent], stdout=fo, stderr=subprocess.DEVNULL, check=True)
        else:
            le = lambda vf: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ent, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
            a, c = w // 4 * 2, h // 4 * 2; b = np.frombuffer(le(f'fps=3,scale={a}:{c}').communicate()[0], np.uint8); am = b[:len(b) // (a * c * 3) * a * c * 3].reshape(-1, c, a, 3)
            rs = [x for x in rostos(list(am)) if x]; r = tuple(float(v) for v in np.median(rs, 0)) if rs else None      # uma janela so pro trecho: nao treme
            if not r: print('aviso: nenhum rosto no trecho da abertura; o recorte da pessoa pode falhar (confira a folha)', flush=True)
            p = le(f'scale={w}:{h}')
            while True:
                q = p.stdout.read(w * h * 3)
                if len(q) < w * h * 3: break
                fo.write((_modnet(np.frombuffer(q, np.uint8).reshape(h, w, 3), r) * 255 + 0.5).astype(np.uint8).tobytes())
            p.wait()
    os.replace(sai + '.parte', sai)
