from t1 import c
from pathlib import Path
from ibc import io,ui
from PySide6.QtWidgets import QApplication
import json,sys,tempfile
app=QApplication([])
w=ui.ImpedanceGui()
d=json.load(open('cases/damaged.json'))
with tempfile.TemporaryDirectory(dir='out') as base:
 root=Path(base).resolve()
 p=root/'study.json'
 for r,e in zip(d['components'],[complex(d['eps'][0]),complex(*d['eps'][1])]):
  r['file']=str(root/r['file'])
  Path(r['file']).write_text(f'frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n9,{e.real},{e.imag},1,0\n10,{e.real},{e.imag},1,0\n')
 w.layers=[c.LayerConfig(.085,False,str(root/'A.csv'),str(root/'B.csv'),90)]
 w.mix_components=[w._coerce_mix_component(r) for r in d['components']]
 w._refresh_layers()
 w._refresh_mix_components_list()
 io.save_project_file(p,w._collect_project_state())
 original=p.read_text()
 for case in ['control','unit','bool','control2']:
  obj=json.loads(original)
  s=obj['state']
  if case=='unit':s['mixes']['components'][0]['units']=d['bad_unit']
  if case=='bool':s['layers'][0]['anisotropic']='false'
  p.write_text(json.dumps(obj))
  w._apply_project_state(io.load_project_file(p))
  print(case,'actual interval',[(x['min'],x['max']) for x in w.mix_components],w.layers[0].anisotropic,c.compute_metal_loss_db_many([9.37],0,w._load_layers(),'te'))
