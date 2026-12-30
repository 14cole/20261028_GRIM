"""Actual Material Mix worker and selected-file handoff. Fresh non-integrated Qt."""
from optmix import *
from ibc import ui
from ibc.ui_options import MIX_OBJECTIVE_PERFORMANCE,MIX_SCORE_MODE_OPTIONS
from PySide6.QtWidgets import QApplication
import tempfile,time
app=QApplication([])
w=ui.ImpedanceGui()
w.show()
app.processEvents()
ui.messagebox.showerror=lambda *a,**kw:print('ERROR',a,kw)
ui.messagebox.showwarning=lambda *a,**kw:print('WARNING',a,kw)
j=D['robust'][1]
with tempfile.TemporaryDirectory(dir='out') as folder:
    base=Path(folder).resolve()
    components=[]
    for letter in ('a','b'):
        e,m=j[letter]; p=base/f'{letter}.csv'
        p.write_text('frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n'+''.join(f'{f},{e},{-e*j["l"]},{m},{-m*j["l"]}\n' for f in (8,9)))
        components.append(w._coerce_mix_component(dict(file=str(p),parts=50,min=0,max=100)))
    w.mix_components=components
    for key,value in dict(rule='Wiener parallel — arithmetic laminate',objective=MIX_OBJECTIVE_PERFORMANCE,thickness='.857',target_start='8.7',target_stop='8.7',target_step='.1',perf_target='-11',perf_angle_start='0',perf_angle_stop='0',max_evals='3',seed='413908',refine=False,score_mode=MIX_SCORE_MODE_OPTIONS[0],uncertainty=True,unc_t_pct='35',unc_eps_pct='0',unc_mu_pct='0').items():
        getattr(w,'mix_'+key+'_var').set(value)
    w._refresh_mix_components_list()
    for k in [1,2]:
        w.mix_top_n_var.set(str(k))
        w._run_mix_design()
        end=time.monotonic()+120
        while w.job_is_running():
            app.processEvents();time.sleep(.02)
            assert time.monotonic()<end
        app.processEvents()
        print(k,w.status_var.get(),w.mix_results_list.item(0).text())
        assert ('PASS' if k==2 else 'MISS') in w.mix_results_list.item(0).text()
        q=base/f'trial{k}.csv'
        ui.filedialog.asksaveasfilename=lambda *a,**kw:str(q)
        w._export_mix_material()
        app.processEvents()
        print(q.read_text())
