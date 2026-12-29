from t1 import c,D
from pathlib import Path
from ibc import io
from ghost_backend.twod.geometry import _load_impedance_csv
import tempfile,shutil,types
from t5 import test
with tempfile.TemporaryDirectory(dir='out') as td:
 for subject,before,after in [(io,'{zi:.17g}','{-zi:.17g}'),(c,'math.radians(theta_deg)','math.radians(theta_deg*.95)')]:
  p=Path(td)/Path(subject.__file__).name
  shutil.copy(subject.__file__,p)
  assert before in p.read_text()
  p.write_text(p.read_text().replace(before,after))
  # Retain imports, change only the tested code in a separate module namespace
  import sys
  name='ibc.mutant'
  mod=types.ModuleType(name)
  sys.modules[name]=mod
  mod.__package__='ibc'
  exec(compile(p.read_text(),str(p),'exec'),vars(mod))
  if subject==io:
   path=Path(td)/'fault.csv'
   z=complex(*D['medium']['high'][3])
   mod.write_impedance_batch([(path,[(D['fGHz'],z.real*c.ETA0,z.imag*c.ETA0)])])
   x=_load_impedance_csv(str(path)).sample(D['fGHz'])/c.ETA0
   err=abs((x-1)/(x+1)-(z-1)/(z+1))
   print('CSV conjugated, gamma error',err)
   assert err>1.e-6
  else:assert test(mod)>1.e-6
