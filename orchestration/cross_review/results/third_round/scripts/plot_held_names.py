"""Frequency curves held over several azimuth sectors: names in the legend; PBP bands under Hold."""
import sys
from plot_gui import *
import plot_kit as kit
f = np.round(np.arange(8, 9.0001, .05), 9)
pts = [(.3, .1, 0, 0.), (-.2, .2, -3, 1.)]
def save(name, az, **kw):
    V = kit.field(pts, az, f); g = kit.grid(az, f, V, **kw); path = p.work/f'{name}.grim'; g.save(str(path)); return path
def leg():
    out = []
    for a in (w.plot_axes or [w.plot_ax]):
        L = a.get_legend()
        if L is not None and L.get_visible(): out += [t.get_text() for t in L.get_texts()]
    return out
def lines(): return [(l.get_label(), l.get_color()) for a in (w.plot_axes or [w.plot_ax]) for l in a.lines]
def hold(on): w.btn_hold.setChecked(on); p.pump()
def draw(which): getattr(w, which)(); wait()
def new(): hold(False); w._clear_plot(); p.pump()
S = np.arange(-180, 180.01, 1.); C = np.arange(0, 360, 1.)
load(save('both', S), save('circle', C))
w.chk_plot_legend.setChecked(True)
stat = w.analysis_controls.combo_sweep_aggregation
stat.setCurrentIndex(stat.findData('median')); p.pump()
sector = lambda axis, ok: [float(a) for a in axis if ok(a)]
def series(title, row, *selections, plot='_plot_frequency', pol='VV'):
    new(); rows(row); print('---', title)
    for i, s in enumerate(selections):
        pick(pol, None, None if plot != '_plot_elevation_sweep' else 8., s); hold(i > 0); draw(plot)
    print('   ', leg(), '|', say()[:140])
near = sector(S, lambda a: -10 <= a <= 10); tail = sector(S, lambda a: abs(a) >= 170); tail_one = sector(S, lambda a: a >= 170 or a < -170 or a == -170)
side = sector(S, lambda a: 80 <= a <= 100)
series('nose, side, tail of -180..180 (both ends stored)', 0, near, side, tail)
series('nose, tail without the -180 row', 0, near, [a for a in tail if a != -180])
series('whole circle and nose, both ends stored', 0, S.tolist(), near)
series('0..359: nose through 0, side, tail', 1, sector(C, lambda a: a <= 10 or a >= 350), sector(C, lambda a: 80 <= a <= 100), sector(C, lambda a: 170 <= a <= 190))
series('0..359: whole circle and nose', 1, C.tolist(), sector(C, lambda a: a <= 10 or a >= 350))
series('same ends, other looks', 0, near, [-10., 0., 10.])
series('one look and a sector', 0, [0.], near)
series('three single looks', 0, [0.], [5.], [10.])
series('elevation sweep, two sectors', 0, near, side, plot='_plot_elevation_sweep')
N = np.arange(0, 360.01, 1.); load(save('0to360', N))
nose = sector(N, lambda a: a <= 10 or a >= 350); beam = sector(N, lambda a: 80 <= a <= 100)
series('0..360, both ends stored: nose +-10, beam', 2, nose, beam)
series('0..360, both ends stored: whole circle, nose +-10', 2, N.tolist(), nose)
end()
