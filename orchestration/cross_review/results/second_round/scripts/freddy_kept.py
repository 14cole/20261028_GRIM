"""Is the best recipe of a 0 to 1 % fiber mix missed? Own mixing formula, own coating formula, own count of the recipes tried."""
import sys, os, time, tempfile
from pathlib import Path
import numpy as np
c0, e0, ETA = 299792458., 8.8541878128e-12, 376.730313668
def depolar(r):                      # long axis of a prolate spheroid of aspect ratio r, then the two short ones
    e = np.sqrt(1-1/r**2); z = (1-e*e)/e**2*(np.arctanh(e)/e-1); return np.array([z, (1-z)/2, (1-z)/2])
def mix(host, inside, share, r):     # Maxwell-Garnett, randomly oriented
    d = inside-host; n = depolar(r)[:, None]; a = d/(host+n*d)
    return host*(1+share/3*a.sum(0)/(1-share/3*(n*a).sum(0)))
def level(eps, f, t):
    k = 2*np.pi*f*1e9/c0*np.sqrt(eps); z = 1j*np.tan(k*t*.0254)/np.sqrt(eps); return 20*np.log10(abs((z-1)/(z+1)))
f = np.round(np.arange(11.75, 12.2501, .05), 9); host = 2.9-.03j+0*f; fiber = 1-1j*6e4/(2*np.pi*f*1e9*e0)
shares = np.linspace(0, .01, 20001); worst = np.array([level(mix(host, fiber, s, 300.), f, .1).max() for s in shares]); k = worst.argmin()
print(f'own scan: best {worst[k]:.2f} dB at {100*shares[k]:.4f} %; at 0.05 % {worst[1000]:.2f} dB, at 0 % {worst[0]:.2f}, at 0.37 % {worst[7400]:.2f}')
from PySide6.QtWidgets import QApplication
from ibc import ui, design_search
app = QApplication([]); gui = ui.ImpedanceGui(); folder = Path(tempfile.mkdtemp(dir='.')).resolve()
fg = np.linspace(1, 20, 381)
for n, e in {'epoxy': 2.9-.03j+0*fg, 'fiber': 1-1j*6e4/(2*np.pi*fg*1e9*e0)}.items():
    (folder/f'{n}.csv').write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+'\n'.join(f'{g*1e9:.9g},{a.real:.12g},{a.imag:.12g},1,0' for g, a in zip(fg, e)))
def comp(n, lo, hi, parts=1., **k): return dict(file=str(folder/f'{n}.csv'), parts=parts, min=lo, max=hi, density=0., **k)
tried = []; real = design_search.combine_mix if hasattr(design_search, 'combine_mix') else None
print('counts through', 'combine_mix' if real else 'no combine_mix in design_search')
msgs = []
for name in ('showerror', 'showwarning', 'showinfo'): setattr(ui.messagebox, name, lambda *a, _n=name, **k: msgs.append((_n, a)))
print('samples asked for:', gui.mix_max_evals_var.get(), '| refine', gui.mix_refine_var.get(), '| goal', gui.mix_perf_limit_var.get() if hasattr(gui, 'mix_perf_limit_var') else '')
gui.mix_objective_var.set('Find a recipe for target stack performance'); gui.mix_perf_angle_start_var.set('0'); gui.mix_perf_angle_stop_var.set('0')
gui.mix_rule_var.set(next(l for l in ui.MIX_RULE_LABEL_OPTIONS if ui.normalize_mix_rule(l) == 'maxwell-garnett') if hasattr(ui, 'normalize_mix_rule') else gui.mix_rule_var.get())
gui.mix_target_step_var.set('0.05'); gui.mix_thickness_var.set('0.1'); gui.mix_target_start_var.set('11.75'); gui.mix_target_stop_var.set('12.25')
gui.mix_perf_angle_start_var.set('0'); gui.mix_target_start_var.set('8'); gui.mix_target_stop_var.set('12'); gui.mix_target_step_var.set('0.5'); gui.mix_thickness_var.set('0.12')
(folder/'iron.csv').write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+'\n'.join(f'{g*1e9:.9g},12,-0.6,3,-2.5' for g in fg)); (folder/'carbon.csv').write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'+'\n'.join(f'{g*1e9:.9g},40,-30,1,0' for g in fg))
for seed in (1,2,3):
    gui.mix_components = [comp('epoxy', 40, 100), comp('iron', 0, 50), comp('carbon', 0, 20)]
    gui.mix_seed_var.set(str(seed)); msgs.clear(); gui._run_mix_design(); end = time.monotonic()+40
    while gui.job_is_running() and time.monotonic() < end: app.processEvents(); time.sleep(.003)
    app.processEvents(); rows=[gui.mix_results_list.item(i).text() for i in range(gui.mix_results_list.count())]
    print(f'seed {seed}: keep {gui.mix_top_n_var.get()}, {len(rows)} lines, {len({r.split(":",1)[1] for r in rows})} different texts;', gui.status_var.get()[:90], msgs[:1])
    for r in rows[:10]: print('   ', r[:150])
    print('    fractions in %', [tuple(round(100*x,3) for x in c.fractions) for c in gui.mix_candidates][:10])
