"""freddy_changed.py CHECKOUT OUT [design|mix|project|away]: does FREDDY say at the results of Inverse Design and Material Mix that the setup has changed since the search, and only then?
Inside GRIM's real window. Start: PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST:CHECKOUT/tools/FREDDY AT_MOST=110 PYTHON -W ignore freddy_changed.py CHECKOUT OUT PART"""
import re, sys, time
from pathlib import Path
import numpy as np
from probe_kit import Probe, leave
PART = sys.argv[3] if len(sys.argv) > 3 else 'design'; OUT = Path(sys.argv[2]).resolve(); FILES = OUT/f'files_{PART}'; FILES.mkdir(parents=True, exist_ok=True)
p = Probe('freddy', limit=110); W = p.window(); W._confirm_python_script_close = lambda *_: True
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel
def tab(label): W.main_tabs.setCurrentIndex([W.main_tabs.tabText(i) for i in range(W.main_tabs.count())].index(label)); p.pump()
tab('FREDDY'); gui = W.freddy_integration.workspace
ui = sys.modules[type(gui).__module__]; LayerConfig = ui.LayerConfig          # GRIM loads FREDDY under a name of its own
messages = []
for name in ('showerror', 'showwarning', 'showinfo'):
    if hasattr(ui.messagebox, name): setattr(ui.messagebox, name, lambda *a, _n=name, **k: messages.append(' '.join(str(x) for x in a)[:160]))
ui.messagebox.askyesno = lambda *a, **k: True
right = wrong = 0


def finish(limit=80): p.pump(lambda: not gui.job_is_running(), what='the search', timeout=limit); p.pump()
def said():
    """the visible labels of FREDDY's page that speak of a change"""
    return [l.text() for l in gui.findChildren(QLabel) if l.isVisible() and re.search(r'chang|since|outdated|out of date|earlier', l.text(), re.I)]
def back(): QApplication.sendEvent(W, QEvent(QEvent.Type.WindowActivate)); p.pump()          # the user returns to the window; Qt passes this on to the visible widgets only
def check(what, expected):
    global right, wrong
    now = said(); ok = bool(now) == expected and len(now) < 2; right += ok; wrong += not ok
    print(('  ' if ok else 'WRONG ')+f'{what}: {now if now else "nothing is said"}')
def table(path, eps, mu=1-0j): path.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+'\n'.join(f'{g*1e9:.9g},{eps.real:g},{eps.imag:g},{mu.real:g},{mu.imag:g}' for g in np.linspace(1, 20, 39))); return path
foam, load, iron = table(FILES/'foam.csv', 1.1-.01j), table(FILES/'loaded.csv', 4-.8j), table(FILES/'iron.csv', 12-.6j, 3-2.5j)
def page(name): gui._select_mode(gui._mode_labels.index(name)); p.pump()
def results(): gui.inverse_workspace_tabs.setCurrentIndex(1); p.pump()
def setup(): gui.inverse_workspace_tabs.setCurrentIndex(0); p.pump()


def stack(**tolerances):
    gui.layers = [LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=377., inv_rs_min=300., inv_rs_max=500., inv_rs_accuracy=50.),
                  LayerConfig(.2, False, str(foam), '', 0., inv_t_min_in=.15, inv_t_max_in=.35, inv_t_accuracy_in=.025, tolerances=tolerances), LayerConfig(.03, False, str(load), '', 0.)]
    gui._refresh_layers()
def design(run=True):
    page('Inverse Design'); setup()
    for key, value in dict(target_start='6', target_stop='12', target_step='1', angle_start='0', angle_stop='30', angle_step='15').items(): getattr(gui, f'inv_{key}_var').set(value)
    if run: search()
def search(): gui.inv_run_btn.click(); finish(); results()


def turned(name, change, undo, expected=True, look=results):
    """a change, then its opposite"""
    change(); look(); check(name, expected); undo(); look(); check(f'{name}, taken back', False)
def variable(name, value, expected=True):
    held = getattr(gui, f'inv_{name}_var'); old = held.get(); turned(f'{name}: {old!r} -> {value!r}', lambda: (setup(), held.set(value)), lambda: (setup(), held.set(old)), expected)
def replaced(path, eps):
    old = path.read_bytes(); return lambda: (time.sleep(.02), table(path, eps)), lambda: (time.sleep(.02), path.write_bytes(old))


if PART == 'design':
    FIRST = gui.inv_score_mode_var.get(); stack(); design(); print(f'{len(gui.inverse_candidates)} candidates listed, score {FIRST!r}'); check('after the search', False)
    for name, value in dict(target_start='7', target_stop='13', target_step='0.5', angle_start='5', angle_stop='45', angle_step='30', wave_pol='TM', requirement_db='-15', unc_t_pct='3', unc_eps_pct='9', uncertainty=False).items(): variable(name, value)
    for name, value in dict(top_n='3', percentile='20').items(): variable(name, value, False)
    turned('frequencies as a list', lambda: (setup(), gui.inv_freq_mode_var.set('Discrete list'), gui.inv_freq_list_var.set('6,8,10')), lambda: (setup(), gui.inv_freq_mode_var.set('Uniform sweep')))
    for i, (field, value, counts) in enumerate((('inv_rs_max', 600., True), ('inv_rs_accuracy', 25., True), ('sheet_resistance', 450., False))):
        old = getattr(gui.layers[0], field); turned(f'sheet {field}', lambda: (setattr(gui.layers[0], field, value), gui._refresh_layers()), lambda: (setattr(gui.layers[0], field, old), gui._refresh_layers()), counts)
    turned('fixed layer thicker', lambda: (setattr(gui.layers[2], 'thickness_in', .04), gui._refresh_layers()), lambda: (setattr(gui.layers[2], 'thickness_in', .03), gui._refresh_layers()))
    turned('searched layer thicker', lambda: (setattr(gui.layers[1], 'thickness_in', .25), gui._refresh_layers()), lambda: (setattr(gui.layers[1], 'thickness_in', .2), gui._refresh_layers()), False)
    kept = list(gui.layers)
    turned('layer taken out', lambda: (gui.layers.pop(), gui._refresh_layers()), lambda: (gui.layers.append(kept[2]), gui._refresh_layers()))
    turned('two layers exchanged', lambda: (gui.layers.reverse(), gui._refresh_layers()), lambda: (gui.layers.reverse(), gui._refresh_layers()))
    turned('all layers taken out', lambda: (gui.layers.clear(), gui._refresh_layers()), lambda: (gui.layers.extend(kept), gui._refresh_layers()))
    for name, path in (('foam', foam), ('loaded foam', load)): turned(f'{name}.csv replaced on disk, back to the window', *replaced(path, 1.3-.02j), look=back)
    old = foam.read_bytes(); turned('foam.csv deleted, back to the window', foam.unlink, lambda: foam.write_bytes(old), look=back)
    turned('foam.csv written again as it was', lambda: (time.sleep(.02), foam.write_bytes(old)), lambda: None, False, look=back)
    turned('unit of thickness', lambda: getattr(gui, 'thickness_unit_var', gui.inv_top_n_var).get(), lambda: None, False)
    messages.clear(); gui.inv_results_list.setCurrentRow(2); gui.inv_apply_btn.click(); p.pump(); page('Inverse Design'); results(); check(f'after Apply Selected of number 3 (messages {messages})', False)
    for other in ('Impedance', 'Off Angle', 'Material Mix', 'Inverse Design'): page(other)
    results(); check('after a look at the other pages', False)
    setup(); gui.inv_requirement_db_var.set('-14'); search(); check('after a new search with another target', False); setup(); gui.inv_requirement_db_var.set('-10'); results(); check('back to the old target', True); search(); check('after one more search', False)
    # tolerances for each layer
    INVERSE_SCORE_ROBUST = ui.INVERSE_SCORE_MODE_OPTIONS and next(o for o in ui.INVERSE_SCORE_MODE_OPTIONS if o.startswith('Per-layer tolerances: worst'))
    stack(thickness=dict(bound=5.)); setup(); gui.inv_score_mode_var.set(INVERSE_SCORE_ROBUST); results(); check('another score', True); search(); check('after a search with tolerances for each layer', False)
    turned('tolerance 5 -> 6 %', lambda: gui.layers[1].tolerances['thickness'].__setitem__('bound', 6.), lambda: gui.layers[1].tolerances['thickness'].__setitem__('bound', 5.), look=lambda: (setup(), results()))
    # stopped and gone on with
    stack(); setup(); gui.inv_score_mode_var.set(FIRST); design(run=False); gui.inv_target_step_var.set('0.1'); gui.inv_angle_step_var.set('5'); gui.layers[1].inv_t_accuracy_in = .001; gui.layers[0].inv_rs_accuracy = 4.; gui._refresh_layers(); gui.inv_run_btn.click(); end = time.time()+.8
    while time.time() < end and gui.job_is_running(): p.pump(); time.sleep(.01)
    gui.inv_stop_btn.click(); finish(); results(); print(f'stopped with {len(gui.inverse_candidates)} candidates: {gui.inv_result_status.text()[:120]!r}, messages {messages}'); check('after a stopped search', False)
    setup(); gui.inv_requirement_db_var.set('-12'); results(); check('target changed after the stop', True); setup(); gui.inv_requirement_db_var.set('-10'); results(); check('and back', False)
    W.grab().save(str(OUT/'design.png'))
elif PART == 'mix':
    page('Material Mix'); gui.mix_components = [dict(file=str(q), parts=50., min=lo, max=hi, density=0., units='volume_percent') for q, lo, hi in ((foam, 40, 100), (load, 0, 60), (iron, 0, 40))]
    for name, value in dict(target_start='8', target_stop='12', target_step='0.5', max_evals='60').items(): getattr(gui, f'mix_{name}_var').set(value)
    for objective in ui.MIX_OBJECTIVE_OPTIONS if hasattr(ui, 'MIX_OBJECTIVE_OPTIONS') else (ui.MIX_OBJECTIVE_FORWARD, ui.MIX_OBJECTIVE_PERFORMANCE):
        gui.mix_objective_var.set(objective); p.pump(); messages.clear()
        if objective == ui.MIX_OBJECTIVE_PROPERTY: gui.mix_prop_source_var.set(ui.MIX_PROP_SOURCE_OPTIONS[1]); gui.mix_prop_file_var.set(str(load))
        gui._run_mix_design(); finish(); print(f'--- {objective}: {len(gui.mix_candidates)} recipes, preview {gui.mix_preview is not None}, messages {messages}'); check('after the run', False)
        for q in (foam, load, iron): turned(f'{q.name} replaced on disk, back to the window', *replaced(q, 1.7-.2j), look=back)
        old = iron.read_bytes(); turned('iron.csv deleted, another page and back', iron.unlink, lambda: iron.write_bytes(old), look=lambda: (page('Impedance'), page('Material Mix')))
        if gui.mix_candidates: turned('iron.csv replaced, then another recipe chosen', *replaced(iron, 9-.1j), look=lambda: (gui.mix_results_list.setCurrentRow(-1), gui.mix_results_list.setCurrentRow(0), p.pump()))
        replaced(iron, 9-.1j)[0](); back(); check('iron.csv replaced', True); gui._run_mix_design(); finish(); check('after a new run', False)
        replaced(iron, 12-.6j)[0](); back(); check('replaced once more', True); gui.mix_thickness_var.set('0.17' if gui.mix_thickness_var.get() != '0.17' else '0.18'); p.pump(); check(f'thickness changed on the page: {gui.mix_results_list.count()} lines left', bool(gui.mix_candidates or gui.mix_preview is not None))
    W.grab().save(str(OUT/'mix.png'))
elif PART == 'project':
    stack(); design(); check('after the search', False); saved = FILES/'project.json'; state = gui._collect_project_state(); replaced(foam, 1.5-.1j)[0](); back(); check('foam.csv replaced', True)
    gui._apply_project_state(state); p.pump(); page('Inverse Design'); results(); check(f'project loaded: {len(gui.inverse_candidates)} candidates', False)
    search(); check('after a new search', False); replaced(foam, 1.1-.01j)[0](); tab('Plotting'); tab('FREDDY'); check('foam.csv replaced while another tab of GRIM was open', True)
elif PART == 'away':
    stack(); design(); count = [0]
    space = type(gui)._ensure_inverse_result_current.__globals__; real = space['search_identity']; space['search_identity'] = lambda *a, **k: (count.__setitem__(0, count[0]+1), real(*a, **k))[1]
    for where in ('FREDDY', 'Plotting', 'PPT'): tab(where); count[0] = 0; back(); print(f'GRIM shows {where} (FREDDY visible: {gui.isVisible()}): on return to the window the setup with its material files is compared {count[0]} times')
print(f'=== {PART}: {right} right, {wrong} wrong; problems {p.problems[:3]}'); leave(bool(wrong))
