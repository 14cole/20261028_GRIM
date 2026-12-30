"""Window-only check: cap ranking and warning in Results vs Run details."""
from optinv import *
from ibc import ui,io
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtCore import Qt
from unittest.mock import patch
app=QApplication([])
g=ui.ImpedanceGui()
g.resize(1400,900)
g.show()
j=jobs[-1]
g.layers=req(j,'peak',1).layer_snapshot
g._refresh_layers()
g._select_mode(g._mode_labels.index('Inverse Design'))
def tick():
 app.processEvents()
 time.sleep(.01)
for k,v in dict(inv_freq_mode='Discrete list',inv_freq_list='9.683',inv_angle_start='0',inv_angle_stop='0',inv_wave_pol='TE',inv_unc_t_pct=str(800/17),inv_unc_eps_pct='0',inv_unc_mu_pct='0',inv_requirement_db='-4.5',inv_top_n='1').items():
 getattr(g,k+'_var').set(v)
g.inv_uncertainty_var.set(True)
tick()
for keep in [1,202]:
 g.inv_top_n_var.set(str(keep))
 tick()
 print('before',keep,g.inv_notice.isHidden(),g.inv_selected_description.text())
 with patch.object(ui.messagebox,'showerror') as err:
  g.inv_run_btn.click()
  tic=time.monotonic()
  while g.job_is_running():
   tick()
   assert time.monotonic()-tic<180
  tick()
  assert not err.called,err.call_args_list
  print('after',keep,g.inv_selected_description.text(),g.inv_result_status.isHidden(),g._inverse_summary,flush=True)
  assert len(g.inverse_candidates)==keep
  print('visible warning',[(x.text()) for x in g.findChildren(QLabel) if x.isVisible() and 'limit was reached' in x.text()])
  assert g.inverse_result_metadata['complete']
  winner=g.inverse_candidates[0]
  assert vector(winner,j)==tuple(j['records'][3 if keep==1 else 6]['x'])
  if keep==1:continue
  g.inv_results_list.sortItems(2,Qt.DescendingOrder)
  g.inv_results_list.setCurrentRow(0)
  tick()
  g._apply_inverse_candidate()
  assert not err.called,err.call_args_list
  assert np.allclose([g.layers[0].sheet_resistance,g.layers[1].thickness_in],vector(winner,j),rtol=1e-12,atol=1e-15)
  state=g._collect_project_state()
  with tempfile.TemporaryDirectory(dir='out') as d:
   path=Path(d)/'trial.json'
   io.save_project_file(path,state)
   reload=io.load_project_file(path)
   print('saved',reload['layers'][0]['sheet_resistance'],reload['layers'][1]['thickness_in'])
   assert (reload['layers'][0]['sheet_resistance'],reload['layers'][1]['thickness_in'])==vector(winner,j)
