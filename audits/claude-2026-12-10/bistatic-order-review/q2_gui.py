"""Drive the real GHOST Solver tab headless (Qt offscreen): 2D -> Bistatic -> chosen workflow/order/density.
python q2_gui.py <tree> <geo> <freqs,> <workflow single|check> <order 1|2|3> <density geometry|ppw:N|ppp:N> <out_prefix> [floor_off]
Records the request the widgets submit, dialogs shown, final status text, result metadata, factorised matrix sizes,
then reopens every exported .grim from disk and records what a reader sees."""
import sys, os, json, time, shutil, glob
from pathlib import Path
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tree, geo, freqs, workflow, order, density, out = sys.argv[1:8]
floor_off = "floor_off" in sys.argv[8:]
sys.path.insert(0, tree + "/tools/GHOST"); sys.path.insert(0, str(Path(__file__).parent))
from fixtures import INC, OBS
import numpy as np
work = Path(out + "_gui"); shutil.rmtree(work, ignore_errors=True); work.mkdir(parents=True)
shutil.copy(geo, work / Path(geo).name)
os.environ["HOME"] = str(work.resolve())           # keep any Documents/GRIM Outputs default inside the work folder
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer
app = QApplication([])
dialogs = []
for kind in ("critical", "warning", "information", "question"):
    setattr(QMessageBox, kind, staticmethod(lambda parent, title, text, *a, _k=kind, **k: (dialogs.append([_k, title, text]), QMessageBox.StandardButton.Ok)[1]))
import scipy.linalg as sl
sizes = []; _lu = sl.lu_factor
def spy(a, *args, **kw):
    sizes.append(int(a.shape[0])); return _lu(a, *args, **kw)
sl.lu_factor = spy
from ghost_backend.ui.solver import SolverTab
tab = SolverTab()
rec = dict(tree=Path(tree).name, geo=Path(geo).name, workflow=workflow, order=int(order), density=density, floor_off=floor_off)
def pick(combo, data):
    i = combo.findData(data); assert i >= 0, (data, [combo.itemData(j) for j in range(combo.count())]); combo.setCurrentIndex(i)
tab.edit_geo_path.setText(str((work / Path(geo).name).resolve()))
tab.cmb_units.setCurrentText("meters")
pick(tab.cmb_solver_kind, "2d"); pick(tab.cmb_scatter_mode, "bistatic")
rec["workflow_items"] = [[tab.cmb_mesh_workflow.itemText(j), tab.cmb_mesh_workflow.itemData(j), bool(tab.cmb_mesh_workflow.model().item(j).isEnabled())] for j in range(tab.cmb_mesh_workflow.count())]
pick(tab.cmb_mesh_workflow, workflow)
w = tab.bistatic_options_widget
rec["order_row_visible"] = bool(w.mesh_form.isRowVisible(w.order)); rec["density_row_visible"] = bool(w.mesh_form.isRowVisible(w.density_row))
rec["widget_enabled"] = bool(w.isEnabled()); rec["order_items"] = [w.order.itemText(j) for j in range(w.order.count())]
pick(w.order, int(order))
mode, _, n = density.partition(":")
pick(w.density_mode, {"geometry": "geometry", "ppw": "panels_per_wavelength", "ppp": "panels_per_primitive"}[mode])
if mode == "ppw": w.panels_per_wavelength.setValue(int(n))
if mode == "ppp": w.panels_per_primitive.setValue(int(n))
if floor_off: w.enforce_mesh_density.setChecked(False)
tab.cmb_freq_mode.setCurrentIndex(0); tab.edit_freq_list.setText(freqs)
tab.cmb_elev_mode.setCurrentIndex(0); tab.edit_elev_list.setText(", ".join(str(a) for a in INC))
tab.cmb_obs_mode.setCurrentIndex(0); tab.edit_obs_angles.setText(", ".join(str(a) for a in OBS))
tab.chk_export_after_solve.setChecked(True); tab.edit_output.setText(str((work / "export.grim").resolve()))
try:
    rec["request"] = tab._capture_run_setup()
except Exception as e:
    rec["request_error"] = str(e)
for name in ("lbl_run_policy", "lbl_mesh_workflow"):
    if hasattr(tab, name): rec[name] = getattr(tab, name).text()
t0 = time.monotonic(); tab._run_solver()
deadline = time.monotonic() + 900
while tab._job_is_active() and time.monotonic() < deadline:
    app.processEvents(); time.sleep(0.02)
for _ in range(200): app.processEvents(); time.sleep(0.005)
rec["seconds"] = round(time.monotonic() - t0, 2); rec["dialogs"] = dialogs; rec["status"] = tab.lbl_status.text(); rec["lu_sizes"] = sizes
r = tab.last_result
if r is not None:
    m = r.get("metadata", {})
    rec["meta"] = {k: m.get(k) for k in ("polynomial_degree", "linear_node_count", "panel_count", "panel_count_min", "panel_count_max", "mesh_convergence_certified",
                                           "survey_mode", "certified_entry_point", "panels_per_wavelength", "panels_per_primitive", "linear_backend", "warnings", "frequency_execution")}
    rec["meta"]["execution_options"] = m.get("execution_options")
    from ghost_backend.runs.quality import specified_mesh_lines
    try: rec["specified_mesh_lines"] = specified_mesh_lines(m)
    except Exception as e: rec["specified_mesh_lines"] = "ERR " + str(e)
for name in ("txt_summary", "txt_result_summary", "result_summary", "txt_log"):
    if hasattr(tab, name):
        try: rec[name] = getattr(tab, name).toPlainText()[:3000]
        except Exception: pass
# Reopen exports from disk
from ghost_backend.io.grim import load_grim_npz
files = sorted(str(p) for p in work.rglob("*.grim")); rec["exports"] = []
for f in files:
    d = load_grim_npz(f); e = dict(file=os.path.relpath(f, work), keys=sorted(d.files))
    for k in d.files:
        a = np.asarray(d[k])
        if a.dtype.kind in "fiuc" and a.size <= 64: e[k] = a.tolist() if a.dtype.kind != "c" else [str(x) for x in a.ravel()]
        elif a.dtype.kind in "US" and a.size <= 8: e[k] = [str(x)[:6000] for x in a.ravel()]
        else: e[k + "_shape"] = list(a.shape)
    np.savez(out + "_export%d.npz" % len(rec["exports"]), **{k: np.asarray(d[k]) for k in d.files if np.asarray(d[k]).dtype.kind in "fiuc"})
    rec["exports"].append(e)
Path(out + ".json").write_text(json.dumps(rec, indent=1, default=str))
print(json.dumps({k: rec.get(k) for k in ("workflow", "order", "density", "seconds", "status", "dialogs", "lu_sizes", "request_error")}, default=str)[:1500])
print("meta", json.dumps(rec.get("meta"), default=str)[:1200]); print("exports", [(e["file"], e["keys"]) for e in rec["exports"]][:3])
