# lista os planos cujo arquivo cru falta ou tem numero de quadros diferente do esperado (re-renderizar so esses).
# uso: python src/quais_planos.py   -> mostra os nomes; o python src/planos_par.py faltando ja refaz exatamente esses
import sys, os, subprocess
sys.path.insert(0, 'src')
from edl import PLANOS, f
from comum import TXT
def ruins():
  r = []
  for p in PLANOS:
    out = f"planos/{p['id']}_cru.mov"; n = f(p['fim']) - f(p['ini'])
    if not os.path.exists(out): r.append(p['id']); continue
    m = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                        '-of', 'csv=p=0', out], capture_output=True, **TXT).stdout.strip().strip(',')
    if m != str(n): r.append(p['id'])
  return r
if __name__ == '__main__': print(' '.join(ruins()))
