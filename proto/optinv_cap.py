"""Directly compare a larger Keep count with retrying the ranking without the 200-design cap."""
from optinv import *

def evaluate(module,keep,name):
 t=time.perf_counter()
 report=run(jobs[-1],'peak',keep,module)
 report['elapsed']=time.perf_counter()-t
 Path('out/optinv_'+name+'.json').write_text(json.dumps(report,indent=1))
 print(name,'elapsed',report['elapsed'])
 return report
def uncapped():
 with tempfile.TemporaryDirectory(dir='out') as tmp:
  p=Path(tmp)/'design_search.py'
  code=Path(ds.__file__).read_text()
  old='promising = ranked(max(SEARCHED_DESIGNS, top_n))'
  assert code.count(old)==1
  p.write_text(code.replace(old,'promising = ranked(next_index)'))
  spec=importlib.util.spec_from_file_location('ibc.optinv_full',p)
  m=importlib.util.module_from_spec(spec)
  sys.modules[spec.name]=m
  spec.loader.exec_module(m)
  return evaluate(m,1,'uncapped')
if __name__=='__main__':
 baseline=evaluate(ds,1,'repeat')
 first=uncapped()
 larger=evaluate(ds,402,'full')
 assert first['winner']==larger['winner']==first['true_winner']
 assert first['best_regret']<.1 and max(abs(a-b) for a,b in zip(first['scores'],larger['scores']))<1e-10
 assert larger['retained_error']<.1
 assert baseline['warning'] and baseline['best_regret']>5.
