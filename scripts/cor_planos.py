# LUT por plano (a partir do plano cru 1080x1920) + folha antes/depois em verify/cor_*.jpg. Bruto: UMA LUT por take;
# banco: LUT por plano, rumo ao mesmo clima. uso: python src/cor_planos.py [id ...]   |   python src/cor_planos.py takes  (so as LUTs dos takes)
import sys
sys.path.insert(0, 'src')
import subprocess, os
from comum import fonte_qa
import numpy as np
from PIL import Image, ImageDraw
from grade import ajusta, cube, aplica
from edl import PLANOS, f, FPS, VERSAO
# ajuste por plano vem do edl: cor=dict(alvo_meio=0.26, alvo_alto=0.60, sat=0.31, mistura=0.7)
os.makedirs('luts', exist_ok=True)
fnt = fonte_qa(22)
pares = []
ids = sys.argv[1:]
# bruto: UMA LUT pro take inteiro (todos os enquadramentos com o mesmo tom); banco: LUT por plano rumo ao mesmo clima
import edl as _edl
from edl import RAW
import shutil
# uma LUT por take (RAW_COR = janela de cada take; ou uma janela so pro RAW)
_jan = getattr(_edl, 'RAW_COR', (3.0, 60.0)); _takes = getattr(_edl, 'TAKES', {'R': RAW})
if not isinstance(_jan, dict): _jan = {k: _jan for k in _takes}
LUT_TAKE = {}
for k, src_take in _takes.items():
    _pele = getattr(_edl, 'COR_PELE', None)      # dict(luma=...) vale pra todos os takes; {'V': dict(luma=...)} e a pele de quem esta em cada take
    if _pele and 'luma' not in _pele: _pele = _pele.get(k)
    if _pele:   # grade ancorada na pele do rosto (a por percentis clareia demais o rosto em cena escura)
        from grade import ajusta_pele
        prm_k, a0, d0 = ajusta_pele(src_take, *_jan[k], alvo=_pele, meio=_pele.get('meio', 1.25))
        print('bruto', k, '(pele): antes', a0, '| depois', d0)
    else:
        prm_k, a0, d0 = ajusta(src_take, *_jan[k], alvo_meio=0.28, alvo_alto=0.64, sat=0.24)
        print('bruto', k, ': antes', a0['luma'], a0['sat'], '| depois', d0['luma'], d0['sat'])
        from grade import ajusta_pele, pele_depois
        lp = pele_depois(src_take, *_jan[k], prm_k)
        if lp and lp > 0.60:   # trava do 'branco demais': os rostos aprovados ficam entre 0,44 e 0,58
            prm_k, a0, d0 = ajusta_pele(src_take, *_jan[k], alvo=dict(luma=0.50, sat=0.30))
            print(f'  o rosto do take {k} sairia branco demais (luma {lp:.2f}): ancorei a pele em {d0["luma"]}. Pra fixar outro valor, use COR_PELE no edl')
        elif lp: print(f'  pele do rosto no take {k}: luma {lp:.2f}')
    cube(prm_k, f'luts/RAW_{k}.cube'); LUT_TAKE[src_take] = (prm_k, f'luts/RAW_{k}.cube')
if ids == ['takes']: sys.exit(0)
class _Id:
    def __call__(self, y): return y
prm_id = {'curva': _Id(), 'dRB': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'dG': {'sombras': 0, 'meios': 0, 'luzes': 0}, 'sat': 1.0}
for p in PLANOS:
    if ids and p['id'] not in ids: continue
    src = f"planos/{p['id']}_cru.mov"
    if not os.path.exists(src): print(p['id'], 'ainda nao foi renderizado (python src/planos_par.py faltando)'); continue
    dur = (f(p['fim']) - f(p['ini'])) / FPS
    if p['tipo'] == 'raw' and not p.get('sem_cor'):
        prm, arq = LUT_TAKE.get(p['src'], list(LUT_TAKE.values())[0]); shutil.copy(arq, f"luts/{p['id']}.cube"); antes = depois = {'luma': '(LUT do take)', 'sat': ''}
    elif p.get('sem_cor') or p['tipo'] == 'preto':
        prm = prm_id; cube(prm, f"luts/{p['id']}.cube"); antes = depois = {'luma': '(sem cor)', 'sat': ''}
    else:
        aj = dict(sat=0.22); aj.update(p.get('cor', {})); mis = aj.pop('mistura', 1.0)
        prm, antes, depois = ajusta(src, 0.05, dur - 0.05, **aj)
        cube(prm, f"luts/{p['id']}.cube", mistura=mis)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{dur * 0.6:.3f}', '-i', src, '-frames:v', '1', '-vf', 'scale=360:640', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(640, 360, 3)
    mis = (p.get('cor') or {}).get('mistura', 1.0) if p['tipo'] != 'raw' else 1.0
    fa = a.reshape(-1, 3).astype(np.float32) / 255
    b = ((aplica(fa, prm) * mis + fa * (1 - mis)).reshape(a.shape) * 255 + 0.5).astype(np.uint8)
    pares.append((p['id'], a, b))
    print(p['id'], 'antes', antes['luma'], antes['sat'], '| depois', depois['luma'], depois['sat'])
if not pares: sys.exit(0)
W = 360 * 2 + 10
folha = Image.new('RGB', (W * 4, 670 * ((len(pares) + 3) // 4)), (0, 0, 0))
for k, (nome, a, b) in enumerate(pares):
    x, y = (k % 4) * W, (k // 4) * 670
    folha.paste(Image.fromarray(a), (x, y + 30)); folha.paste(Image.fromarray(b), (x + 360, y + 30))
    ImageDraw.Draw(folha).text((x + 4, y + 4), nome + '  (antes | depois)', fill=(255, 220, 0), font=fnt)
folha.save(f'verify/cor_{VERSAO}.jpg', quality=85)
