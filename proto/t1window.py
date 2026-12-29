from t1 import c,D
from ibc import ui
from PySide6.QtWidgets import QApplication
from pathlib import Path
import time
from ghost_backend.twod.geometry import _load_impedance_csv
app=QApplication([])
w=ui.ImpedanceGui()
w.show()
app.processEvents()
ui.messagebox.showerror=lambda *a,**k:print(a,k)
t,e,u,z=D['medium']['high']
w.layers=[c.LayerConfig(t*D['lambda_m']/.0254,False,'','',0,material_source='constant',constant_eps_real=e[0],constant_eps_imag=e[1],constant_mu_real=u[0],constant_mu_imag=u[1])]
import json,sys,numpy as np
mirror='mirror' in sys.argv
if mirror:
 lo,hi,(f,layers,r,rc) = json.loads(Path('cases/t3_follow.json').read_text())['mirror']['5-1.0']
 w.layers=[c.LayerConfig(t,False,'','',0,material_source='constant',constant_eps_real=complex(e).real,constant_eps_imag=complex(e).imag,constant_mu_real=u) for t,e,u in layers]
w._refresh_layers()
print("Refine",w.ibc_refine_rows_var.get())
for var,v in zip([w.f_start_var,w.f_stop_var,w.f_step_var],[lo,hi,1.04] if mirror else [9.37,9.57,.2]):var.set(str(v))
def wait():
 end=time.time()+40
 while w.job_is_running():
  app.processEvents()
  time.sleep(.02)
  assert time.time()<end
 app.processEvents()
 print(w.status_var.get())
w._compute_impedance()
wait()
path=Path('out/t1mirror.csv' if mirror else 'out/t1window.csv').resolve()
ui.filedialog.asksaveasfilename=lambda *a,**kw:str(path)
w._export_run_csv('Impedance')
wait()
print(path.read_text()[:500])
print(_load_impedance_csv(str(path)))
if mirror:
 def gamma(z):return (z-c.ETA0)/(z+c.ETA0)
 a=gamma(_load_impedance_csv(str(path)).sample(f))
 b=gamma(c.compute_stack_impedance(f,w._load_layers(),'pec'))
 print(a,b,abs(a-b),20*np.log10(abs(a)),20*np.log10(abs(b)))
 assert abs(a-b)>.99
else: assert abs(complex(*map(float,path.read_text().splitlines()[1].split(',')[1:]))/c.ETA0-complex(*z))<1e-6
