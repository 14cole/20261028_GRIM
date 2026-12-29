"""Offscreen FREDDY only. Use model edits at the bound variables + explicit notice refresh."""
import json,time,threading,sys
from t1 import c
from ibc import ui,analysis_workflow as aw
from PySide6.QtWidgets import QApplication
from pathlib import Path
app=QApplication([])
w=ui.ImpedanceGui()
w.show()
w._select_mode(w._mode_labels.index('Impedance'))
app.processEvents()
ui.messagebox.showerror=lambda *a,**k:print(a,k)
base='t9solo' if 'race' in sys.argv else 't9model'
p=Path('out',base+'.csv').resolve()
if 'race' not in sys.argv:w.setUpdatesEnabled(False)
def write(i):
 p.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+''.join(f'{f},{3+4*i},-0.1,1,0\n' for f in [9000000000,10000000000]))
write(0)
w.layers=[c.LayerConfig(.09,False,str(p),'',0)]
w._refresh_layers()
for var,v in zip([w.f_start_var,w.f_stop_var,w.f_step_var],[9.37,9.57,.2]):var.set(str(v))
def wait():
 end=time.time()+90
 while w.job_is_running():
  app.processEvents()
  time.sleep(.01)
  assert time.time()<end
 app.processEvents()
panel=w.analysis_panels['Impedance']
def start():
 w._compute_impedance()
 wait()
 assert panel.result
start()
actions=json.load(open('cases/t9.json'))
def stale():
 panel.show_notice()
 return 'Setup changed' in panel.notice.text()
print('initial',stale(),panel.notice.text())
def model():
 for i,(a,edit,replace,air,step,expect) in enumerate(actions):
  if i%300==0:print('step',i,flush=True)
  if a in ('restore','edit'):w.layers[0].thickness_in=.11 if edit else .09
  if a in ('restore','replace'):write(replace)
  if a in ('restore','backing'):w.backing_var.set('air' if air else 'pec')
  if a in ('restore','step'):w.f_step_var.set('.1' if step else '.2')
  if a=='touch':p.touch()
  if a=='angle':w.angle_stop_var.set(str(i%82))
  if a=='switch':
   for m in ['Off Angle','Impedance']:w._select_mode(w._mode_labels.index(m))
  if a=='exportname':w.output_var.set('out/name'+str(i)+'.csv')
  if a=='run':start()
  if stale()!=expect:return i,a,expect,panel.notice.text()
import sys
if "race" not in sys.argv:print("random",len(actions),"first failure",model())
import tempfile,types
with tempfile.TemporaryDirectory(dir='out') as td:
 q=Path(td)/'fault.py'
 q.write_text(Path(aw.__file__).read_text().replace('return file_digest(path)','return str(path)'))
 m=types.ModuleType('ibc.mutant')
 m.__package__='ibc'
 exec(compile(q.read_text(),str(q),'exec'),vars(m))
 old=aw.solved_layers
 aw.solved_layers=m.solved_layers
 write(0)
 start()
 write(1)
 print('fault, missed warning',not stale())
 assert not stale()
 aw.solved_layers=old
# Deterministic race. Pause before worker opens material file, then restore after export.
w.layers[0].thickness_in=.09
w.backing_var.set('pec')
w.f_step_var.set('.2')
orig=w._load_layers
def reference():
 return c.compute_stack_impedance(9.37,orig(),'pec')
zB=reference()
write(0)
zA=reference()
go=threading.Event()
def hold(*args,**kw):
 assert go.wait(60)
 return orig(*args,**kw)
w._load_layers=hold
w._compute_impedance()
write(1)
go.set()
wait()
print('material B, stale?',stale())
write(0)
print('material restored to A, stale?',stale())
path=Path('out',base+'export.csv').resolve()
ui.filedialog.asksaveasfilename=lambda *a,**kw:str(path)
w._export_run_csv('Impedance')
wait()
z=complex(*map(float,path.read_text().splitlines()[1].split(',')[1:]))
print('A,B,export',zA,zB,z,'stale?',stale())
