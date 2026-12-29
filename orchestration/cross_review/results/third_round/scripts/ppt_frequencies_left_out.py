"""Frequencies left out in Plotting that only one of two files has: does the report leave them out?"""
import sys, os
from ppt_ui import *
from ppt_kit import *
u = Ui('f2')
fa, fb = [8., 8.5, 9., 9.5, 10.], [8., 9., 10.]
u.add('A', make([0., 90.], [0.], fa, ['VV'], level=[-10, 30, -11, -30, -12, -10, 30, -11, -30, -12]))
u.add('B', make([0., 90.], [0.], fb, ['VV'], level=[-13, -14, -15, -13, -14, -15]))
def run(names, f, text):
    u.tab('Plotting'); u.select(*names); u.choose(az=[0.], el=[0.], f=f, pol=['VV'])
    print('\n' + text); print('  status:', u.draw('frequency'))
    for n, x, y, t in u.curves(): print('  Plotting', n, [(float(a), float(b)) for a, b in zip(x, np.round(y, 2))])
    print('  view', u.w.plot_ax.get_xlim(), u.w.plot_ax.get_ylim())
    err = u.handover()
    if err: print('  REFUSED:', err); return
    for q in u.plots():
        for n, s in zip(u.used(), q.series): print('  Report  ', n, [(float(a), float(b)) for a, b in zip(s.x, np.round(s.y, 2))], 'x', q.x_limits, 'y', q.y_limits)
    print('  warnings', u.ppt._last_plan_warnings, u.ppt._active_selection_notices())
try:
    run(['B', 'A'], [8., 9., 10.], 'A is active; 8.5 (30 dBsm) and 9.5 GHz (-30 dBsm) left out')
    run(['A', 'B'], [8., 9., 10.], 'B is active, all of its frequencies')
    run(['A'], [8., 9., 10.], 'A alone')
    run(['B', 'A'], fa, 'A is active, all of its frequencies')
except Exception:
    import traceback; traceback.print_exc()
leave(0)
