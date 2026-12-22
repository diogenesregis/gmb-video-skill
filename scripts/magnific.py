# banco do Magnific pela API: buscar e baixar video, musica e efeito sonoro. Buscar e baixar do banco NAO gera nada;
# gerar (musica, efeito, imagem) gasta credito -> sempre avisar o custo antes. A chave vem de comum.chave_magnific(); nunca e impressa.
# uso:
#   python src/magnific.py video "wine pour dark" "toast christmas"    -> stock/busca_<termo>.jpg (folha de miniaturas) + .json
#   python src/magnific.py baixa-video 4979838 855287                  -> stock/<id>.mp4
#   python src/magnific.py musica "samba" "swing" "jazz groove"         -> audio/musica/busca.json + lista
#   python src/magnific.py baixa-musica 3075 2647                       -> audio/musica/<id>.mp3
#   python src/magnific.py efeito "glasses clink" "paper crumple"       -> lista
#   python src/magnific.py baixa-efeito 2301 2333                       -> audio/sfx/<id>.mp3
import sys, os, io, json, re, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, 'src')
from comum import chave_magnific, fonte_qa
API = 'https://api.magnific.com/v1'
K = chave_magnific()
def get(url, chave=True, bruto=False):
    h = {'x-magnific-api-key': K, 'Accept-Language': 'pt-BR'} if chave else {}
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=120) as f:
        b = f.read()
    return b if bruto else json.loads(b.decode())
def lista(j):
    return j.get('data') or j.get('results') or (j if isinstance(j, list) else [])
def url_de(j):
    d = j.get('data', j) if isinstance(j, dict) else {}
    for k in ('url', 'download_url'):
        if isinstance(d, dict) and d.get(k): return d[k]
        if isinstance(j, dict) and j.get(k): return j[k]
    m = re.findall(r'https?://[^"\s]+', json.dumps(j))
    return m[0] if m else None
def baixa(tipo, i, pasta, ext):
    os.makedirs(pasta, exist_ok=True)
    out = f'{pasta}/{i}{ext}'
    if os.path.exists(out) and os.path.getsize(out) > 10000: print('ja tem', out); return
    try: u = url_de(get(f'{API}/{tipo}/{i}/download'))
    except urllib.error.HTTPError as e: print(i, 'nao baixou: erro', e.code, '(saiu do banco? procure outro)'); return      # um que falha nao para os outros
    if not u: print(i, 'sem link de download'); return
    urllib.request.urlretrieve(u, out)
    print(i, os.path.getsize(out) // 1_000_000, 'MB ->', out)
cmd, termos = sys.argv[1], sys.argv[2:]
if cmd == 'video':
    from PIL import Image, ImageDraw
    fnt = fonte_qa(13); os.makedirs('stock', exist_ok=True)
    for termo in termos:
        itens = lista(get(f'{API}/videos?' + urllib.parse.urlencode({'term': termo, 'page': 1, 'order': 'relevance'})))[:18]
        cards = []
        for it in itens:
            th = [t for t in it.get('thumbnails', []) if t.get('width', 0) >= 400] or it.get('thumbnails', [])
            if not th: continue
            try: im = Image.open(io.BytesIO(get(th[0]['url'], False, True))).convert('RGB')
            except Exception: continue
            im.thumbnail((300, 300)); c = Image.new('RGB', (300, 220)); c.paste(im, ((300 - im.width) // 2, 0)); d = ImageDraw.Draw(c)
            d.rectangle((0, 180, 300, 220), fill=(0, 0, 0)); d.text((3, 182), (it.get('name') or '')[:44], font=fnt, fill=(255, 255, 255))
            d.text((3, 200), f"{it['id']} {str(it.get('duration', ''))[3:]} {it.get('aspect_ratio', '')} {it.get('quality', '')}", font=fnt, fill=(255, 220, 0))
            cards.append(c)
        slug = re.sub(r'[^a-z0-9]+', '_', termo.lower())[:40]
        S = Image.new('RGB', (1800, 220 * max(1, (len(cards) + 5) // 6)))
        for k, c in enumerate(cards): S.paste(c, ((k % 6) * 300, (k // 6) * 220))
        S.save(f'stock/busca_{slug}.jpg', quality=80); json.dump(itens, open(f'stock/busca_{slug}.json', 'w', encoding='utf-8'), ensure_ascii=False)
        print(termo, '->', f'stock/busca_{slug}.jpg', len(cards), 'opcoes')
elif cmd == 'musica':
    os.makedirs('audio/musica', exist_ok=True); tudo = {}
    for termo in termos:
        for it in lista(get(f'{API}/music?' + urllib.parse.urlencode({'q': termo})))[:15]:
            tudo[str(it.get('id'))] = it
            nomes = lambda v: ', '.join(x.get('name', '') if isinstance(x, dict) else str(x) for x in v) if isinstance(v, list) else (v or '')
            print(f"{it.get('id')} | {it.get('title') or it.get('name')} | {it.get('time') or it.get('duration')} | {nomes(it.get('genres'))} | {nomes(it.get('moods'))} | premium {it.get('is_premium')}")
    json.dump(tudo, open('audio/musica/busca.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
elif cmd == 'efeito':
    for termo in termos:
        print('##', termo)
        for it in lista(get(f'{API}/sound-effects?' + urllib.parse.urlencode({'q': termo})))[:12]:
            print(f"   {it.get('id')} | {it.get('title') or it.get('name')} | premium {it.get('is_premium')}")
elif cmd == 'baixa-video':
    for i in termos: baixa('videos', i, 'stock', '.mp4')
elif cmd == 'baixa-musica':
    for i in termos: baixa('music', i, 'audio/musica', '.mp3')
elif cmd == 'baixa-efeito':
    for i in termos: baixa('sound-effects', i, 'audio/sfx', '.mp3')
else:
    print(__doc__ or open(__file__, encoding='utf-8').read().split('import')[0])
