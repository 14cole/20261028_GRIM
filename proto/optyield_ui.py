"""FREDDY window only. Rank by failure %, Verify, select and apply."""
from optyield_check import *
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from ibc import ui
import time
app=QApplication([])
w=ui.ImpedanceGui()
w.show()
errors=[]
ui.messagebox.showwarning=ui.messagebox.showerror=lambda *a,**kw:errors.append(str(a))
def tick():
    app.processEvents()
    time.sleep(.02)
def run(f):
    f();tick()
    deadline=time.monotonic()+220
    while w.job_is_running():
        tick()
        assert time.monotonic()<deadline
    for _ in range(8):tick()
    assert not errors,errors
j=next(q for q in fdata['plans'] if q['name']==(sys.argv[1] if len(sys.argv)>1 else 'tm'))
w.layers=configure(j)
w._refresh_layers()
for k,t in dict(freq_mode='Discrete list',freq_list=', '.join(str(x) for x in j['fs']),angle_start=j['angle'],angle_stop=j['angle'],wave_pol=j['pol'].capitalize() if j['pol']=='both' else j['pol'].upper(),score_mode=INVERSE_SCORE_YIELD,requirement_db=j['limit'],top_n=5).items():getattr(w,'inv_'+k+'_var').set(str(t))
w.inv_uncertainty_var.set(False)
w.robust_settings.restore(dict(samples=256,seed=81107,repeats=3,levels=1))
run(w._run_inverse_design)
xs=w.inverse_candidates
print('ranking',[(pair(x),x.score_db) for x in xs],flush=True)
assert len(xs)==5
assert ix(j,xs[0])==np.argmin([q['fail'] for q in j['rows']])
w._open_inverse_verification()
dialog=w._inverse_verification_dialog
for key,val in [('seed',81107),('samples',256),('levels',1),('repeats',3)]:dialog.fields[key].setText(str(val))
run(dialog.run)
report=dialog.result
print('verify',report['yield_seeds'],report['target_db'],report['polarizations'],flush=True)
for q in report['candidates']:
    x=xs[q['candidate_index']]
    i=ix(j,x)
    y=100-np.mean([expectations(j,s,256)[i] for s in report['yield_seeds']])
    margin=-j['rows'][i]['gap']
    print('candidate',q['candidate_index']+1,pair(x),y,margin)
    assert abs(q['yield_estimate']['mean_pass_pct']-y)<1e-8
    assert abs(q['worst_margin_db']-margin)<1e-6
def apply(label):
    i=dialog.current_result()
    print(label,'order',[dialog.table.item(k,0).text() for k in range(len(xs))],'selected',i+1,flush=True)
    dialog.select_button.click()
    tick()
    assert not errors,errors
    print('search table',w._selected_inverse_index()+1)
    w._apply_inverse_candidate()
    tick()
    assert not errors,errors
    actual=(round(w.layers[0].sheet_resistance,8),round(w.layers[1].thickness_in,8))
    print('applied',actual,'as requested by verified card',pair(xs[i]),flush=True)
    assert actual==pair(xs[i])
apply('default')
w._open_inverse_verification()
tick()
dialog.table.sortItems(3,Qt.DescendingOrder)
dialog.table.selectRow(0)
apply('yield sort')
