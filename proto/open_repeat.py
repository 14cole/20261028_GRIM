import open_review as o
import json,numpy as np
from pathlib import Path
from ibc import uncertainty as un
from t1 import c
d=json.load(open('cases/pole.json'))
f=d['f']
layers=[c.LoadedLayer(d['d'],False,0,c.ConstantMaterial(1,1),None)]
cfg=c.UncertaintyConfig(True,10,10,0)
print('finite extrema',un.impedance_envelope([f],layers,'pec',cfg)['impedance_bounds'])
for s in [d['s']-d['delta'],d['s']+d['delta']]:
 print('interior',s,c.compute_stack_impedance(f,layers,'pec',s,1.1))
print('two',o.pair(2,1301),'three',o.pair(3,1301))
o.e=1.5+(o.e-1.5)/.75
for seed in [1301,1320]:
 for n in [4,20]:
  x,y=o.pair(n,seed)
  er=1.5+x*(o.e-1.5)
  v=1j*np.tan(2*np.pi*f*.085*.0254/.299792458*np.sqrt(er))/np.sqrt(er)
  print('linear A',o.e,'seed',seed,'n',n,x,y,20*np.log10(abs((v-1)/(v+1))))
print('refined',o.pair(4,1301,True))
from ibc.ui import ImpedanceGui
from PySide6.QtWidgets import QApplication
app=QApplication([])
w=ImpedanceGui()
r=w._compute_frequency_mode(layers,'pec',cfg,[f],'te',True)
paths=r['export'].paths(Path('out/pole.csv'))
r['export'].write(paths)
print('notice',repr(r['notice']),paths)
for p in paths:print(p.read_text()[-500:])
