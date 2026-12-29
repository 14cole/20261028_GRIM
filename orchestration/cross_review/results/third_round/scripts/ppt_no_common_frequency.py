"""Frequency sweeps of files that share no frequency, or only one: what does "Use current Plotting setup" do?

usage: ppt_no_common_frequency.py CHECKOUT OUT
"""
from ppt_ui import *
from ppt_kit import *
u = Ui('none'); flat = lambda f, v: make([0., 90.], [0.], f, ['VV'], level=[v+i for i in range(len(f))]*2)
u.add('A', flat([8., 8.5, 9.], -10)); u.add('B', flat([10., 10.5, 11.], -20)); u.add('C', flat([9., 9.5, 10.], -30))


def run(names, f, text):
    u.tab('Plotting'); u.select(*names); u.choose(az=[0.], el=[0.], f=f, pol=['VV'])
    print('\n' + text); print('  status:', u.draw('frequency'))
    shown = {n: [(float(a), float(b)) for a, b in zip(x, np.round(y, 2))] for n, x, y, t in u.curves()}; print('  Plotting', shown)
    err = u.handover()
    if err: print('  REFUSED:', err); return
    plots = u.plots(); print('  plots', len(plots), '| list of frequencies', u.ppt.frequency_list.count(), '| error', u.ppt._last_error, '| warnings', u.ppt._last_plan_warnings)
    for q in plots:
        for n, s in zip(u.used(), q.series): print('  Report  ', n, [(float(a), float(b)) for a, b in zip(s.x, np.round(s.y, 2))], 'x', q.x_limits)


try:
    run(['A', 'B'], [10., 10.5, 11.], 'A and B share none; B is active, all of its frequencies')
    run(['A', 'C'], [9., 9.5, 10.], 'A and C share 9 GHz; C is active, all of its frequencies')
    run(['A', 'C'], [9.5, 10.], 'A and C share 9 GHz; C is active, only 9.5 and 10 GHz')
    run(['A', 'B', 'C'], [9., 9.5, 10.], 'three files, none shared by all; C is active, all of its frequencies')
except Exception:
    import traceback; traceback.print_exc()
leave(0)
