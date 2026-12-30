"""Cross-check optimization reports and save a compact data table."""
from pathlib import Path
import json,csv
def read(stem):return json.loads(Path(stem+'.json').read_text())
r=read('out/optinv_rank')
assert len(r)==72 and all(x['ids_out_of_order']==0 and x['fixed_error']<1e-6 and x['retained_error']<.1 for x in r)
source=[read('cases/optinv')[-1],read('cases/optinv_mirror')]
for j,k in zip(read('out/optinv_certified'),source):
 assert j['combinations']==len(k['records'])==len(j['all'])==402
 for x in j['all']:
  ref=k['records'][x['index']]
  assert ref['x']==x['parameters']
  assert x['low_db']<=ref['peak']+k['target']<=x['high_db']
 print(j['name'],j['possible_winners'],sum(v['decision']=='pass' for v in j['all']))
fields='name metric count keep fixed_error retained_error ids_out_of_order max_rank_regret best_regret winner true_winner winner_x winner_score exact_score warning'.split()
with open('cases/optinv_results.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
 w.writeheader()
 w.writerows(r)
 for t in ['repeat','uncapped','full','mirror']:
  row=read('out/optinv_'+t)
  w.writerow(dict(row,name=t))
