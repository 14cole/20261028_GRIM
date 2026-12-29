from t1 import c
from ibc import tolerance_analysis as t
import json,numpy as np
d=json.load(open('cases/t8.json'))
s=[c.LoadedLayer(0,False,0,None,None,True,d['sheet']),c.LoadedLayer(d['t']*.0254,False,0,c.ConstantMaterial(1,1),None)]
def run(mod):
 for r in d['runs']:
  law='Uniform' if r['law']=='uniform' else 'Truncated normal (±3σ)'
  params=[t.Parameter(0,'sheet_resistance',20,'%',law,'A',1.),t.Parameter(1,'thickness',17,'%',law,'A',r['group'])]
  study=t.PreparedStudy(s,[d['f']],[0],['te'],params)
  u=np.concatenate(list(mod.sampled_deviations(params,65536,7231,4096)))
  a,b=u.T
  g=1/(1+.2*a)-1j/np.tan(np.pi/2*(1+.17*b))
  db=20*np.log10(abs((1-g)/(1+g)))
  err=max(abs(study.response(x).item()-y) for x,y in zip(u[:64],db[:64]))
  print(law,r['group'],np.corrcoef(a,b)[0,1],np.mean(db> -20),np.mean(db> -16),err,flush=True)
  assert err<1e-5 and abs(np.corrcoef(a,b)[0,1]-r['pearson'])<.003
  for k,v in r['fractions'].items():assert abs(np.mean(db>float(k))-v)<.003
 p=t.Parameter(0,'sheet_resistance',20,'%', 'Uniform','',1)
 for n in [64,256,1024,4096]:
  trials=np.array([np.mean(np.concatenate(list(mod.sampled_deviations([p],n,i,4096)))<-.998) for i in range(1024,1280)])
  print(n,trials.mean(),trials.std(),sum(trials==0),sum(trials.reshape(-1,4).std(1)==0))
 print(t.repeatability([100]*4))
if __name__=='__main__':run(t)
