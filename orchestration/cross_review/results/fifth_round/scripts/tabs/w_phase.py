"""Phase and polarization views when the selection can't be used: what the figure shows, what PPT says."""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
exec(open(sys.argv[3]).read().split("full = dict(")[0])
full = dict(az='all', el=[0.], f=[10.], pol=['VV'])
def titles(): return [a.get_title()[:80].replace('\n', ' / ') for a in w.plot_figure.axes]
def tell(step):
    ia = w._plot_contexts['plotting'].inline_analysis
    print('%-44s %-70s axes %s | summary %r unavailable=%s' % (step, state('plotting'), titles(), ia.summary.text()[:120] if ia else None, ia.summary.property('unavailable') if ia else None))
for mode in ('phase_analysis', 'polarization'):
    u.choose(**full); u.draw(mode); wait(); tell(mode)
    u.choose(f=[]); wait(); tell('no frequency'); u.draw(mode); wait(); tell('clicked')
    u.choose(f=[11.]); wait(); tell('11 GHz, not clicked'); u.draw(mode); wait(); tell('clicked')
    u.choose(pol=[]); u.draw(mode); wait(); tell('no polarization, clicked'); u.choose(pol=['VV'], az=[]); u.draw(mode); wait(); tell('no azimuth, clicked')
    w.table.clearSelection(); u.p.pump(); u.draw(mode); wait(); tell('no dataset, clicked'); u.select('Two', 'One')
