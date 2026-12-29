"""Fault control for the public widget replay. Only the writer changes."""
from t1 import c
from pathlib import Path
import sys, types, tempfile, ibc
with tempfile.TemporaryDirectory(dir='out') as d:
 p=Path(d)/'io.py'
 original=Path(c.__file__).with_name('io.py').read_text()
 broken=original.replace('freq_ghz * HZ_PER_GHZ:.17g','freq_ghz * 1e6:.17g')
 assert original!=broken
 p.write_text(broken)
 m=types.ModuleType('ibc.io')
 sys.modules['ibc.io']=ibc.io=m
 m.__package__='ibc'
 m.__file__=str(p.resolve())
 exec(compile(broken,str(p),'exec'),vars(m))
 replay=Path('proto/t12_ui.py').read_text().replace('out/t12_replay_',d+'/test_')
 try:exec(compile(replay,'widget-replay','exec'),{})
 except AssertionError:
  row=Path(d,'test_ibc.csv').read_text().splitlines()[1].split(',')
  assert float(row[0])==8e6,row
  print('Caught MHz in place of Hz in first IBC row:',row[0])
 else:raise AssertionError('damaged units survived')
