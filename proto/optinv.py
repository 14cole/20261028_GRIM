"""Exhaustive comparison of all candidate scores and ranks against the archive."""
import sys,json,time,tempfile,importlib.util
from pathlib import Path
import numpy as np
sys.path.insert(0,'src/tools/FREDDY')
from ibc import compute as c,design_search as ds
from ibc.ui_options import INVERSE_SCORE_MODE_OPTIONS as modes
print(c.__file__,flush=True)
assert Path(c.__file__).resolve()==Path('src/tools/FREDDY/ibc/compute.py').resolve()
jobs=json.load(open('cases/optinv.json'))

def req(j,key,keep):
 layers=[]
 for m,(lo,hi,step) in zip(j['layers'],j['grid']):
  if m is None:
   obj=c.LayerConfig(0.,False,'','',0.,True,lo)
   if hi!=lo:obj.inv_rs_min,obj.inv_rs_max,obj.inv_rs_accuracy=lo,hi,step
  else:
   obj=c.LayerConfig(lo,False,'','',0.,material_source='constant',constant_eps_real=m[0],constant_eps_imag=m[1],constant_mu_real=m[2],constant_mu_imag=m[3])
   if hi!=lo:obj.inv_t_min_in,obj.inv_t_max_in,obj.inv_t_accuracy_in=lo,hi,step
  layers.append(obj)
 unc=c.UncertaintyConfig(any(j['tol']),*[100*x for x in j['tol']])
 return ds.InverseSearchRequest(layers,j['f'],j['angles'],j['pol'],unc,modes[['worst','average','peak'].index(key)],None,ds.DesignGrid(layers),keep,'irregular points',min(j['angles']),max(j['angles']),j['target'])
def vector(cand,j):
 return tuple(r if m is None else d for d,r,m in zip(cand.thickness_in,cand.sheet_resistance_ohm,j['layers']))
def run(j,key,keep,module=ds):
 start=time.monotonic()
 request=req(j,key,keep)
 (items,summary,_,samples),state=module.run_inverse_search(request,stop_requested=lambda:False,progress=lambda *args:None)
 reference=j['records']
 n=len(reference)
 assert state['next_index']==state['total']==request.grid.total==n
 assert len(items)==min(keep,n)==len(samples) and state['plots_complete']
 for i,row in enumerate(reference):
  d,r=request.grid.design(i)
  assert np.max(abs(np.array(d)+np.array(r)-row['x']))<1e-12
 fixed_key='peak_fixed' if key=='peak' else key
 ref=np.array([r[fixed_key] for r in reference])
 scores=np.array(state['score_rows']).reshape(-1,5)[:,0]
 efix=float(np.max(abs(scores-ref)))
 X=[r['x'] for r in reference]
 idx=[X.index(list(vector(k,j))) for k in items]
 assert len(set(idx))==len(idx)
 exp=sorted(range(n),key=lambda i:(reference[i][key],i))[:len(idx)]
 dif=np.array([items[i].score_db-reference[id0][key] for i,id0 in enumerate(idx)])
 regrets=np.array([reference[id0][key]-reference[id1][key] for id0,id1 in zip(idx,exp)])
 assert all(x.score_db<=y.score_db+1e-12 for x,y in zip(items,items[1:]))
 report=dict(name=j['name'],metric=key,keep=keep,count=n,fixed_error=efix,retained_error=max(abs(dif)),ids_out_of_order=sum(i!=k for i,k in zip(idx,exp)),max_rank_regret=max(regrets),best_regret=regrets[0],winner=idx[0],true_winner=exp[0],winner_x=X[idx[0]],winner_score=items[0].score_db,exact_score=reference[exp[0]][key],warning='limit was reached' in summary.lower())
 print(json.dumps(report),flush=True)
 if j['name']=='cap':print(summary,flush=True)
 return report|dict(observed=idx,expected=exp,scores=[item.score_db for item in items],summary=summary)
def regular():
 reports=[]
 for j in jobs[:-1]:
  for key in ['worst','average','peak']:
   if key not in j['records'][0]:continue
   for k in [1,4,18]:
    reports.append(run(j,key,k))
 Path('out/optinv_rank.json').write_text(json.dumps(reports,indent=1))
def cap():
 report=run(jobs[-1],'peak',1)
 Path('out/optinv_cap.json').write_text(json.dumps(report,indent=1))
def tie():
 j=dict(jobs[0],name='tie',layers=[[2.9,-.14,1.05,-.06],None],grid=[[.031,.031,1],[112,138,2]])
 for k in (1,6,14):
  (items,*_),state=ds.run_inverse_search(req(j,'peak',k),stop_requested=lambda:False,progress=lambda *args:None)
  y=[i.sheet_resistance_ohm[1] for i in items]
  print('tie',y)
  assert y==[112+2*i for i in range(k)] and np.ptp([item.score_db for item in items])<1.e-13
def fault():
 with tempfile.TemporaryDirectory(dir='out') as tmp:
  p=Path(tmp)/'design_search.py'
  code=Path(ds.__file__).read_text()
  old='key=lambda i: (score_rows[5*i], i)'
  assert code.count(old)==1
  p.write_text(code.replace(old,'key=lambda i: (-score_rows[5*i], i)'))
  spec=importlib.util.spec_from_file_location('ibc.optinv_mutant',p)
  m=importlib.util.module_from_spec(spec)
  sys.modules[spec.name]=m
  spec.loader.exec_module(m)
  r=run(jobs[0],'peak',1,m)
  assert r['best_regret']>.1 and r['winner']!=r['true_winner']
  print('reversed ranking detected')
if __name__=='__main__':
 for task in sys.argv[1:] or ['regular','cap','tie','fault']:globals()[task]()
