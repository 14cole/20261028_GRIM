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
for k,t in dict(freq_mode='Discrete list',freq_list=', '.join(str(x) for x in j['fs']),angle_start=j['angle'],angle_stop=j['angle'],wave_pol=j['pol'].capitalize() if j['pol']=='both' else j['pol'].upper(),score_mode=INVERSE_SCORE_YIELD,requirement_db=j['limit'],top_n=3).items():getattr(w,'inv_'+k+'_var').set(str(t))
w.inv_uncertainty_var.set(False)
w.robust_settings.restore(dict(samples=64,seed=81107,repeats=2,levels=1))
expected=json.load(open('cases/optyield_keep.json'))
run(w._run_inverse_design)
xs=w.inverse_candidates
assert [list(pair(x)) for x in xs]==expected['before']
print('original',list(map(pair,xs)))
w._open_inverse_verification()
dialog=w._inverse_verification_dialog
run(dialog.run)
dialog.reject()
tick()
w.inv_top_n_var.set('1')
run(w._run_inverse_design)
print('reduced',list(map(pair,w.inverse_candidates)))
assert [list(pair(x)) for x in w.inverse_candidates]==expected['after']
w._open_inverse_verification()
tick()
print('after rerun rows',dialog.table.rowCount(),'action',dialog.select_button.isEnabled())
if dialog.table.rowCount()>=2 and dialog.select_button.isEnabled():
    dialog.table.sortItems(0,Qt.AscendingOrder)
    dialog.table.selectRow(1)
    i=dialog.current_result()
    print('requested',i+1,pair(xs[i]),'actual old design',[(q.get('sheet_resistance'),q['thickness_in']) for q in dialog.result['candidates'][i]['design']])
    dialog.select_button.click()
    tick()
    print('selection errors',errors,'accepted',dialog.resultCode() if hasattr(dialog,'resultCode') else not dialog.isVisible())
    if not errors:
        print('selected',w._selected_inverse_index()+1)
        w._apply_inverse_candidate()
        tick()
        actual=(w.layers[0].sheet_resistance,w.layers[1].thickness_in)
        print('applied',actual,'errors',errors)
        if not errors and actual!=pair(xs[i]):print('BUG selected stale result with different parameters')
