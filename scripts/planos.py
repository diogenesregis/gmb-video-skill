# renderiza cada plano da EDL em 1080x1920 (cru, sem cor), com quadro exato.
# BRUTO (vertical 4K): recorte direto do 4K (sem reduzir antes), zoom z0->z1 no plano, "pancada" (zoom extra que assenta em
#   0,16 s, o zoom de corte do CapCut) e tremor que some em 0,35 s. A fala sai acelerada em VEL (setpts).
# BANCO (16:9): recorte 9:16 em cx, zoom lento; 24/25 qps -> 29,97 com quadros novos (interp); desfoque que abre nos 5
#   primeiros quadros (transicao de desfoque do CapCut).
import sys, subprocess, os
sys.path.insert(0, 'src')
import edl as _edl
from edl import PLANOS, FPS, f
from comum import interpola, fps_de, filtro, TXT
FR = '30000/1001'
def run(a):
    r = subprocess.run(a, capture_output=True, **TXT)
    if r.returncode: print(' '.join(a[:10]), '\n', r.stderr[-1500:]); raise SystemExit(1)
    return r
def rastreia_fundo(arq, ss=None, t=None, faixa=0.26, larg=1080, pre=(), quadros=None):
    """deslocamento do FUNDO (px da largura 'larg') de cada quadro em relacao ao 1o: pontos da faixa de cima (sem a pessoa)
    seguidos por fluxo optico (LK); mediana dos pontos, entao um braco que passa nao engana. Devolve array (n, 2)."""
    import numpy as np, cv2
    info = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:stream_side_data=rotation', '-of', 'csv=p=0', arq]).stdout.replace('\n', ',').split(',')
    nums = [int(x) for x in info if x.strip().lstrip('-').isdigit()]
    W_, H_ = nums[0], nums[1]
    if len(nums) > 2 and abs(nums[2]) == 90: W_, H_ = H_, W_
    ch = int(H_ * faixa) // 2 * 2; hh = int(ch * larg / W_) // 2 * 2      # tamanhos EXATOS (se o ffmpeg arredondar diferente, os quadros desalinham)
    cmd = ['ffmpeg', '-v', 'error'] + (['-ss', f'{ss:.3f}'] if ss is not None else []) + (['-t', f'{t:.3f}'] if t is not None else []) + ['-i', arq,
           '-vf', ','.join(list(pre) + [f'crop={W_}:{ch}:0:0,scale={larg}:{hh},format=gray'])] + (['-frames:v', str(quadros)] if quadros else []) + ['-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    Q = np.frombuffer(raw, np.uint8)
    if hh <= 0 or len(Q) < larg * hh * 2: return np.zeros((0, 2)), W_
    Q = Q[:len(Q) // (larg * hh) * larg * hh].reshape(-1, hh, larg)
    p0 = cv2.goodFeaturesToTrack(Q[0], maxCorners=300, qualityLevel=0.01, minDistance=12)
    if p0 is None or len(p0) < 12: return np.zeros((len(Q), 2)), W_
    ini = p0.reshape(-1, 2).copy(); pts = p0.copy(); vivo = np.ones(len(ini), bool); out = [np.zeros(2)]
    for k in range(1, len(Q)):
        nxt, st, err = cv2.calcOpticalFlowPyrLK(Q[k - 1], Q[k], pts, None, winSize=(31, 31), maxLevel=3)
        vivo &= (st.reshape(-1) == 1); pts = nxt
        dd = (pts.reshape(-1, 2) - ini)[vivo]
        out.append(np.median(dd, 0) if len(dd) >= 8 else out[-1])
    return np.array(out), W_
def fundo_anda(p, n):
    """a camera foi esbarrada no trecho usado? devolve rampas (quadro de saida, duracao, dx, dy em px do bruto) pro recorte
    acompanhar o fundo e ele ficar parado. Sem movimento real (< 1,5 px), devolve []."""
    import numpy as np
    v = p.get('vel', 1.0)
    # os MESMOS quadros que vao pro plano (mesma aceleracao e mesma taxa): o deslocamento ja sai por quadro de saida
    desl, W_ = rastreia_fundo(p['src'], p['t0'], pre=[f'setpts=(PTS-STARTPTS)/{v}', f'fps={FR}'], quadros=n)
    if len(desl) < 3: return []
    desl = desl * (W_ / 1080)                            # px do bruto
    if np.abs(desl).max() < 1.5: return []
    cx = np.concatenate([desl[:, 0], np.full(max(0, n - len(desl)), desl[-1, 0])]); cy = np.concatenate([desl[:, 1], np.full(max(0, n - len(desl)), desl[-1, 1])])
    # segue QUADRO A QUADRO com zona morta de 0,3 px (o ruido do rastreio fica abaixo disso):
    # o recorte so anda quando o fundo andou de verdade
    rampas, A = [], np.zeros(2)
    for q in range(n - 1):
        alvo = np.array([cx[q + 1], cy[q + 1]])
        if np.abs(alvo - A).max() >= 0.3:
            d = alvo - A; rampas.append((q, 1, round(float(d[0]), 2), round(float(d[1]), 2))); A = A + np.round(d, 2)
    return rampas
def suave(z0, z1, c0, c1, dur, rampas=()):
    """janela de zoom/recorte com precisao de SUBPIXEL (filtro perspective, avaliado a cada quadro). O jeito antigo
    (scale + crop em pixel inteiro) andava em degraus de 1-2 px: com camera no tripe a tela 'tremia' (reprovado)."""
    T = f"min((on-1)/({FR})/{dur:.4f}\\,1)"   # no perspective o 'on' comeca em 1
    Z = f"({z0}+({z1 - z0:.5f})*{T})"
    w, h = f"(W/{Z})", f"(H/{Z})"
    ax = ''.join(f"+({dx})*min(max((on-1-{n0})/{max(1, ln)}\\,0)\\,1)" for n0, ln, dx, dy in rampas)   # camera esbarrada: o recorte acompanha o fundo
    ay = ''.join(f"+({dy})*min(max((on-1-{n0})/{max(1, ln)}\\,0)\\,1)" for n0, ln, dx, dy in rampas)
    CX = f"max({w}/2\\,min(W-{w}/2\\,({c0[0]}+({c1[0] - c0[0]:.5f})*{T})*W{ax}))"
    CY = f"max({h}/2\\,min(H-{h}/2\\,({c0[1]}+({c1[1] - c0[1]:.5f})*{T})*H{ay}))"
    return (f"perspective=x0='{CX}-{w}/2':y0='{CY}-{h}/2':x1='{CX}+{w}/2':y1='{CY}-{h}/2':"
            f"x2='{CX}-{w}/2':y2='{CY}+{h}/2':x3='{CX}+{w}/2':y3='{CY}+{h}/2':sense=source:interpolation=cubic:eval=frame")
def recorte_bruto(p, dur):
    z0, z1 = p['z']; pc = p.get('pancada', 0.0); tr = p.get('tremor', 0)
    cx, cy = p.get('cc', (0.62, 0.47)); cx1, cy1 = p.get('cc1', (cx, cy))   # camera na mao: o centro vai de cc a cc1 (segue o rosto)
    if not pc and not tr:
        return [suave(z0, z1, (cx, cy), (cx1, cy1), dur, p.get('_rampas', ())), 'scale=1080:1920:flags=lanczos']
    # efeitos de corte do CapCut (pancada/tremor): caminho antigo, em pixel inteiro
    Z = f"({z0}+({z1}-{z0})*min(t/{dur:.4f}\\,1)+{pc}*pow(max(0\\,1-t/0.16)\\,2))"
    cx = f"({cx}+({cx1 - cx:.4f})*min(t/{dur:.4f}\\,1))"; cy = f"({cy}+({cy1 - cy:.4f})*min(t/{dur:.4f}\\,1))"
    sx = f"{tr}*sin(2*PI*11*t)*exp(-t/0.35)" if tr else '0'
    sy = f"{tr * 0.7:.1f}*sin(2*PI*14*t+1.3)*exp(-t/0.35)" if tr else '0'
    return [f"scale=w='trunc(1080*{Z}/2)*2':h='trunc(1920*{Z}/2)*2':eval=frame:flags=lanczos",
            f"crop=1080:1920:x='max(0\\,min(iw-1080\\,{cx}*iw-540+{sx}))':y='max(0\\,min(ih-1920\\,{cy}*ih-960+{sy}))'"]
def cobre(p, w=1080, h=1920):
    cx, cy = p.get('cx', 0.5), p.get('cy', 0.5)
    return [f"scale=w='if(gt(iw/ih\\,{w}/{h})\\,-2\\,{w})':h='if(gt(iw/ih\\,{w}/{h})\\,{h}\\,-2)':flags=lanczos",
            f"crop={w}:{h}:x='(iw-{w})*{cx}':y='(ih-{h})*{cy}'"]
def zoom_banco(p, dur):
    z0, z1 = p.get('zoom', (1.0, 1.0))
    if z0 == 1.0 and z1 == 1.0: return []
    return [suave(z0, z1, (0.5, 0.5), (0.5, 0.5), dur)]   # mantem o tamanho do quadro; subpixel
def desfoque(p):
    if not p.get('blur'): return []
    fr = 1 / FPS
    return [f"gblur=sigma={s}:enable='between(t,{k * fr - 0.001:.4f},{(k + 1) * fr - 0.002:.4f})'" for k, s in enumerate((22, 14, 8, 4, 1.5))]
def roda(p):
    out = f"planos/{p['id']}_cru.mov"
    n = f(p['fim']) - f(p['ini']); dur = n / FPS
    enc = ['-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '10', '-pix_fmt', 'yuv420p', '-r', FR]
    if p.get('abertura'):          # suspense: zoom em batidas + luzes apagando / camera que abre (ja sai com a cor)
        import abertura; abertura.faz(p); return
    if p['tipo'] == 'preto':
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s=1080x1920:r={FR}', '-frames:v', str(n)] + enc + [out])
    elif p['tipo'] == 'tela':      # tela de app gravada em 2160x3840: so o empurrao lento (subpixel) e reduz
        vf = ','.join([suave(p['z'][0], p['z'][1], p['cc'], p['cc1'], dur), 'scale=1080:1920:flags=lanczos', 'setsar=1', 'format=yuv420p'])
        run(['ffmpeg', '-v', 'error', '-y', '-i', p['src'], *filtro(vf), '-frames:v', str(n)] + enc + [out])
    elif p['tipo'] == 'raw' and p.get('foto'):
        vf = ','.join(['loop=loop=-1:size=1:start=0', f'setpts=N/({FR})/TB'] + recorte_bruto(p, dur) + ['setsar=1', 'format=yuv420p'])
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{p['t0']:.3f}", '-i', p['src'], '-frames:v', '1', '-f', 'image2', '-c:v', 'png', f"planos/{p['id']}.png"])
        run(['ffmpeg', '-v', 'error', '-y', '-i', f"planos/{p['id']}.png", *filtro(vf), '-frames:v', str(n)] + enc + [out])
    elif p['tipo'] == 'raw':
        v = p.get('vel', 1.0)
        p['_rampas'] = fundo_anda(p, n) if getattr(_edl, 'CAMERA_FIXA', False) else []   # so no tripe: com a camera na mao o recorte ja segue o rosto
        if p['_rampas']: p['_interp'] = f"camera esbarrada: compensado em {len(p['_rampas'])} rampas, total x {sum(r[2] for r in p['_rampas']):+.1f} y {sum(r[3] for r in p['_rampas']):+.1f} px do bruto"
        # fundo da tipografia em tela cheia: o proprio plano reduzido, desfocado, escuro, puxado pro grafite
        fundo = ['scale=135:240', 'gblur=sigma=1.2', 'scale=1080:1920:flags=bicubic', 'eq=brightness=-0.20:saturation=0.50:contrast=0.92',
                 'colorbalance=bs=0.05:bm=0.03:rs=-0.02', 'vignette=PI/4.5'] if p.get('desfoca') else []
        vf = ','.join([f'setpts=(PTS-STARTPTS)/{v}', f'fps={FR}'] + recorte_bruto(p, dur) + fundo + ['setsar=1', 'format=yuv420p'])
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{p['t0']:.3f}", '-i', p['src'], *filtro(vf), '-frames:v', str(n)] + enc + [out])
    elif p.get('lento'):
        sfps = fps_de(p['src'])
        fator = 29.97003 / sfps
        dur_src = n / fator / sfps
        os.makedirs('lento', exist_ok=True)
        src1, src2 = f"lento/{p['id']}_src.mov", f"lento/{p['id']}_lento.mov"
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{p['t0']:.3f}", '-i', p['src'], '-t', f'{dur_src + 0.3:.3f}', '-vf', ','.join(cobre(p, 1440, 2560) + ['format=yuv420p']),
             '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '8', src1])
        p['_interp'] = interpola(src1, src2, fator, n + 3)
        # o interpolador as vezes entrega o 1o quadro preto: pula os quadros pretos do comeco
        lum = subprocess.run(['ffmpeg', '-v', 'error', '-i', src2, '-vf', 'scale=32:32', '-frames:v', '3', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        pula = 0
        while pula < 2 and len(lum) >= 1024 * (pula + 1) and sum(lum[1024 * pula:1024 * (pula + 1)]) / 1024 < 6: pula += 1
        if pula: p['_interp'] += f' (pulou {pula} quadro preto)'
        vf = ','.join([f'select=gte(n\\,{pula})', 'setpts=N/(30000/1001)/TB'] + zoom_banco(p, dur) + ['scale=1080:1920:flags=lanczos'] + desfoque(p) + ['setsar=1', 'format=yuv420p'])
        run(['ffmpeg', '-v', 'error', '-y', '-i', src2, *filtro(vf), '-frames:v', str(n)] + enc + [out])
    else:
        vf = ','.join(['setpts=PTS-STARTPTS', f'fps={FR}'] + cobre(p) + zoom_banco(p, dur) + desfoque(p) + ['setsar=1', 'format=yuv420p'])
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{p['t0']:.3f}", '-i', p['src'], *filtro(vf), '-frames:v', str(n)] + enc + [out])
    m = run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', out]).stdout.strip().strip(',')
    print('%-26s esperado %d | obtido %s%s' % (p['id'], n, m.splitlines()[0] if m else '?', f"  ({p.get('_interp')})" if p.get('_interp') else ''), flush=True)
if __name__ == '__main__':
    ids = sys.argv[1:]
    os.makedirs('planos', exist_ok=True)
    for p in PLANOS:
        if ids and p['id'] not in ids: continue
        if not os.path.exists(p['src']): print(p['id'], 'fonte nao existe:', p['src']); continue
        roda(p)
