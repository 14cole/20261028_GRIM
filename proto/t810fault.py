import t10,t8,tempfile,types,sys
from pathlib import Path
for mod,a,b,fn in [(t10.sp,"('s11', 's21', 's12', 's22')","('s11', 's12', 's21', 's22')",t10.test),(t8.t,'v = p.loading *','v = -abs(p.loading) *',t8.run)]:
 with tempfile.TemporaryDirectory(dir='out') as td:
  p=Path(td)/'copy.py'
  s=Path(mod.__file__).read_text()
  assert a in s
  p.write_text(s.replace(a,b))
  m=types.ModuleType('ibc.fault')
  sys.modules[m.__name__]=m
  m.__package__='ibc'
  exec(compile(p.read_text(),str(p),'exec'),vars(m))
  try:fn(m)
  except AssertionError:print('fault caught',a)
  else:raise ValueError('survived')
