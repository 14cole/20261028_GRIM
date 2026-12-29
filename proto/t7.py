from t1 import c
from ibc import s_parameters as sp
import numpy as np,json
from pathlib import Path
D=json.load(open('cases/t7.json'))
er,ei,ur,ui=D['target']
for path in sorted(Path('cases/t7').glob('*.s2p')):
 data=sp.read_s_parameters(path)
 for g in ([0,D['gap']] if path.stem=='gap' else [0]):
  x=sp.extract(data,sp.SampleSetup(D['d'],gap1_m=g))
  de=np.max(abs(x.eps-complex(er,ei)))
  du=np.max(abs(x.mu-complex(ur,ui)))
  print(path.stem,g,de,du,x.branch,x.notes)
  if path.stem=='control' or g:assert max(de,du)<1e-6
# Independent fault: port 1 de-embedding sign reversed.
import tempfile,types,sys
with tempfile.TemporaryDirectory(dir='out') as td:
 q=Path(td)/'fault.py'
 s=Path(sp.__file__).read_text()
 assert 'np.exp(2j*beta0*setup.gap1_m)' in s
 q.write_text(s.replace('np.exp(2j*beta0*setup.gap1_m)','np.exp(-2j*beta0*setup.gap1_m)'))
 m=types.ModuleType('ibc.mutant')
 m.__package__='ibc'
 sys.modules[m.__name__]=m
 exec(compile(q.read_text(),str(q),'exec'),vars(m))
 x=m.extract(sp.read_s_parameters('cases/t7/gap.s2p'),sp.SampleSetup(D['d'],gap1_m=D['gap']))
 print('fault',np.max(abs(x.eps-complex(er,ei))))
 assert np.max(abs(x.eps-complex(er,ei)))>1.e-6
