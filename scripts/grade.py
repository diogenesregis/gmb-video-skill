# Correcao de cor: curva de tons (percentis de luma ou a PELE do rosto), equilibrio de cor por faixa e saturacao. Gera um .cube.
import sys, json, numpy as np
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, 'src')
from cor import quadros, stats
LW = np.array([0.2126, 0.7152, 0.0722])
# GMB: grafite limpo e natural (pele quente na medida, sombra neutra puxando pro frio)
ALVO = {'luma': [0.010, 0.050, None, None, 0.90], 'sat': 0.24, 'RB': {'sombras': -0.010, 'meios': 0.050, 'luzes': 0.020}, 'G': {'sombras': -0.004, 'meios': -0.004, 'luzes': 0.0}}
def mascaras(y):
    s = np.clip(1 - y / 0.3, 0, 1) ** 1.5
    l = np.clip((y - 0.55) / 0.4, 0, 1) ** 1.2
    m = np.clip(1 - s - l, 0, 1)
    return s, m, l
def aplica(rgb, p):
    y = rgb @ LW
    yc = np.clip(p['curva'](np.clip(y, 0, 1)), 0, 1)
    k = np.where(y > 1e-4, yc / np.maximum(y, 1e-4), 1.0)
    out = rgb * k[..., None]
    out = np.where((y < 1e-4)[..., None], yc[..., None], out)
    # equilibrio por faixa (depois da curva)
    y2 = out @ LW
    s, m, l = mascaras(y2)
    dR = p['dRB']['sombras'] * s + p['dRB']['meios'] * m + p['dRB']['luzes'] * l
    dG = p['dG']['sombras'] * s + p['dG']['meios'] * m + p['dG']['luzes'] * l
    out = out + np.stack([dR / 2 - dG / 3, dG * 2 / 3, -dR / 2 - dG / 3], -1)
    y3 = out @ LW
    out = y3[..., None] + p['sat'] * (out - y3[..., None])
    # rolagem suave das altas pra nao estourar
    out = np.where(out > 0.92, 0.92 + (1 - np.exp(-(out - 0.92) / 0.08)) * 0.08, out)
    return np.clip(out, 0, 1)
def ajusta(src, ini, fim, alvo_meio=None, alvo_alto=None, forca=1.0, extra=None, sat=None):
    ims = quadros(src, ini, fim, n=6, w=320)
    st = stats(ims)
    L = st['luma']
    t50 = alvo_meio if alvo_meio is not None else float(np.clip(0.55 * L[2] + 0.45 * 0.26, 0.16, 0.42))
    t90 = alvo_alto if alvo_alto is not None else float(np.clip(0.5 * L[3] + 0.5 * 0.62, 0.45, 0.8))
    tgt = [ALVO['luma'][0], ALVO['luma'][1], t50, t90, max(ALVO['luma'][4], t90 + 0.08)]
    xs = [0.0] + L + [1.0]; ys = [0.0] + tgt + [1.0]
    # garante monotonia
    X, Y = [xs[0]], [ys[0]]
    for a, b in zip(xs[1:], ys[1:]):
        if a > X[-1] + 1e-3 and b > Y[-1] + 1e-4:
            X.append(a); Y.append(b)
    p = {'curva': PchipInterpolator(X, Y), 'dRB': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'dG': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'sat': 1.0}
    f = np.concatenate([im.reshape(-1, 3) for im in ims]).astype(np.float32) / 255
    sat_alvo = sat if sat is not None else ALVO['sat']
    for it in range(4):
        g = aplica(f, p)
        y = g @ LW
        s, m, l = mascaras(y)
        for nome, w in (('sombras', s), ('meios', m), ('luzes', l)):
            if w.sum() < 100: continue
            c = (g * w[:, None]).sum(0) / w.sum()
            rb, gg = c[0] - c[2], c[1] - (c[0] + c[2]) / 2
            p['dRB'][nome] += forca * (ALVO['RB'][nome] - rb) * 0.8
            p['dG'][nome] += forca * (ALVO['G'][nome] - gg) * 0.8
        mx, mn = g.max(1), g.min(1); sat_m = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean()
        p['sat'] *= float(np.clip(((sat_alvo) / max(sat_m, 1e-3)) ** 0.8, 0.6, 1.4))
    if extra:
        for k, v in extra.items():
            if k == 'sat': p['sat'] *= v
    return p, st, stats([(aplica(im.reshape(-1, 3).astype(np.float32) / 255, p).reshape(im.shape) * 255).astype(np.uint8) for im in ims])
def ajusta_pele(src, ini, fim, alvo, meio=1.25, n=12):
    """grade ANCORADA NA PELE do rosto (src/pele.py): a curva leva a pele ate alvo['luma'] sem estourar; os meios do quadro sobem
    'meio' vezes (fundo um pouco mais limpo); o equilibrio dos meios e a saturacao acertam a pele em alvo['rgb'] e alvo['sat'].
    Serve quando a grade por percentis do quadro clareia demais o rosto (cena escura com o rosto bem exposto)."""
    from pele import amostras, mede
    tempos = [ini + (fim - ini) * (k + 0.5) / n for k in range(n)]
    am = amostras(src, tempos)
    quad = np.concatenate([q[::3, ::3].reshape(-1, 3) for _, q, _ in am]); pele = np.concatenate([px for _, _, px in am])
    yq = quad @ LW; L = [float(np.percentile(yq, v)) for v in (2, 10, 50, 98)]
    l0 = mede(pele)[0]; alvo_rgb = np.array(alvo['rgb'], np.float32) if alvo.get('rgb') else None      # sem 'rgb': nao mexe no tom da pele
    p = {'dRB': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'dG': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'sat': 1.0}
    ancora = alvo['luma']
    for it in range(6):
        # preto continua preto (levantar muito a sombra multiplica a cor do terno escuro e ele fica azul): so um respiro de 'sombra'
        xs = [0.0, L[1] + 0.01, L[2], l0, max(L[3], l0 + 0.08), 1.0]
        ys = [0.0, L[1] + 0.01 + alvo.get('sombra', 0.012), min(L[2] * meio, ancora - 0.12), ancora, max(ancora + 0.12, min(0.88, max(L[3], l0 + 0.08) * 1.05)), 1.0]
        X, Y = [xs[0]], [ys[0]]
        for a, b in zip(xs[1:], ys[1:]):
            if a > X[-1] + 1e-3 and b > Y[-1] + 1e-4: X.append(a); Y.append(b)
        p['curva'] = PchipInterpolator(X, Y)
        g = aplica(pele, p); c = g.mean(0)
        if alvo_rgb is not None:
            p['dRB']['meios'] += ((alvo_rgb[0] - alvo_rgb[2]) - (c[0] - c[2])) * 0.8
            p['dG']['meios'] += ((alvo_rgb[1] - (alvo_rgb[0] + alvo_rgb[2]) / 2) - (c[1] - (c[0] + c[2]) / 2)) * 0.8
        for faixa in ('sombras', 'luzes'):   # vizinhas acompanham pela metade (sem degrau de cor)
            k = 0.5 if faixa == 'luzes' else 0.15   # na sombra quase nada: verde em preto vira veu
            p['dRB'][faixa] = p['dRB']['meios'] * k; p['dG'][faixa] = p['dG']['meios'] * k
        g = aplica(pele, p); lum, _, sat, _ = mede(g)
        p['sat'] *= float(np.clip((alvo['sat'] / max(sat, 1e-3)) ** 0.8, 0.7, 1.3))
        g = aplica(pele, p); lum = mede(g)[0]
        ancora += (alvo['luma'] - lum) * 0.8
    antes = dict(zip(('luma', 'p90', 'sat'), [round(v, 3) for v in mede(pele)[:3]])); antes['rgb'] = mede(pele)[3].round(3).tolist()
    g = aplica(pele, p); depois = dict(zip(('luma', 'p90', 'sat'), [round(v, 3) for v in mede(g)[:3]])); depois['rgb'] = mede(g)[3].round(3).tolist()
    return p, antes, depois
def pele_depois(src, ini, fim, p, n=8):
    """luma da pele do rosto depois da grade 'p' (None se nao ha rosto): e o que diz se o rosto ficou branco demais"""
    from pele import amostras, mede
    am = amostras(src, [ini + (fim - ini) * (k + 0.5) / n for k in range(n)])
    return mede(aplica(np.concatenate([px for _, _, px in am]), p))[0] if am else None
def cube(p, path, n=33, mistura=1.0):
    g = np.linspace(0, 1, n)
    b, gg, r = np.meshgrid(g, g, g, indexing='ij')
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    out = aplica(rgb, p) * mistura + rgb * (1 - mistura)   # mistura < 1: grade mais leve (banco claro e chapado nao estoura nem granula)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(f'LUT_3D_SIZE {n}\n')
        for v in out:
            fh.write('%.6f %.6f %.6f\n' % tuple(v))
if __name__ == '__main__':
    src, ini, fim, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    p, a, d = ajusta(src, ini, fim)
    cube(p, out)
    print('antes ', json.dumps(a)); print('depois', json.dumps(d))
