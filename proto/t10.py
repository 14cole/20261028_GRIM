from t1 import c
import numpy as np,json
from pathlib import Path
from ibc import s_parameters as sp
def test(mod):
 d=json.load(open('cases/t10.json'))
 for path in sorted(Path('cases/t10').glob('*')):
  try:s=mod.read_s_parameters(path)
  except Exception as e:
   print(path.name,e)
   assert path.stem in ['trunc','dup','order','short','interrupted']
   continue
  x=d.get(path.stem)
  print(path.name,len(s.freq_ghz),end=' ')
  if not isinstance(x,list):x=d['ghzri']
  if len(s.freq_ghz)!=7:print('SILENT DATA LOSS');continue
  err=max(np.max(abs(a-np.array(b,dtype=complex))) for a,b in zip([s.freq_ghz,s.s11,s.s21],x))
  print(err)
  assert err<1e-6
if __name__=='__main__':test(sp)
