# renderiza os planos em paralelo. uso: python src/planos_par.py            -> todos
#                                    python src/planos_par.py faltando   -> so os que faltam ou estao com numero de quadros errado
#                                    python src/planos_par.py <id> ...   -> so esses
import sys, os, subprocess; sys.path.insert(0, 'src'); import edl
ids = sys.argv[1:] or [p['id'] for p in edl.PLANOS]
if ids == ['faltando']: import quais_planos; ids = quais_planos.ruins()
if not ids: print('nenhum plano faltando'); sys.exit(0)
tam = {p['id']: (p['fim'] - p['ini']) * (3 if p.get('lento') else 1) for p in edl.PLANOS}; N = min(4, max(1, (os.cpu_count() or 2) // 2))
filas = [[] for _ in range(N)]
if any(p.get('abertura') for p in edl.PLANOS if p['id'] in ids): subprocess.run([sys.executable, 'src/cor_planos.py', 'takes'], check=True)      # o suspense ja sai com a cor do take
for i in sorted(ids, key=lambda x: -tam[x]): min(filas, key=lambda q: sum(tam[x] for x in q)).append(i)
ps = [subprocess.Popen([sys.executable, 'src/planos.py'] + q) for q in filas if q]; sys.exit(max(p.wait() for p in ps))
