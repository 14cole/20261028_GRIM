"""Offscreen GUI repetition of M: compute, export CSV, check and inspect displayed details."""
from t4_run import f,c,cases,folder
from ibc import ui
from PySide6.QtWidgets import QApplication,QMessageBox
from ghost_backend.twod.geometry import _load_impedance_csv
import time

app=QApplication([])
w=ui.ImpedanceGui()
w.show()
app.processEvents()
ui.messagebox.showerror=lambda *a,**kw: print(a,kw)
r=cases[0]
e,m=complex(r['eps']),complex(r['mu'])
w.layers=[c.LayerConfig(float(r['d_inches']),False,'','',0,material_source='constant',
          constant_eps_real=e.real,constant_eps_imag=e.imag,constant_mu_real=m.real,constant_mu_imag=m.imag)]
w._refresh_layers()
for var,x in zip([w.f_start_var,w.f_stop_var,w.f_step_var],[f,f,.01]):var.set(str(x))
def wait():
    end=time.monotonic()+180
    while w.job_is_running():
        app.processEvents()
        time.sleep(.02)
        assert time.monotonic()<end
    app.processEvents()
    print(w.status_var.get())
w._compute_impedance()
wait()
path=folder/'t4_gui.csv'
ui.filedialog.asksaveasfilename=lambda *a,**kw:str(path)
w._export_run_csv('Impedance')
wait()
print(path.read_text())
assert abs(_load_impedance_csv(str(path)).sample(f)-complex(r['scalar_ohm']))<1.e-5
w._check_ghost_coating()
wait()
panel=w.analysis_panels['Impedance']
seen=[]
QMessageBox.information=lambda win,title,text:seen.append(text)
panel.show_details()
print(seen[0])
print('TE 60 degrees internal row',next(x for x in panel.coating['angles'] if x['angle_deg']==60 and x['polarization']=='TE'))
