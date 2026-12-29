"""'Use current Plotting setup' with one azimuth at the seam of a closed active file, although both files have that direction."""
import sys, os, traceback
from ppt_ui import *
from ppt_kit import *
u = Ui('f6'); F = [8., 9., 10.]
u.add('closed -180..180', make(np.arange(-180, 181., 10), f=F, seed=1)); u.add('0..350', make(np.arange(0, 360., 10), f=F, seed=2)); u.add('0..360', make(np.arange(0, 361., 10), f=F, seed=3)); u.add('open -180..170', make(np.arange(-180, 180., 10), f=F, seed=4))
try:
    for names, cuts in ((['0..350', 'closed -180..180'], (-180., 180., -170.)), (['0..360', 'closed -180..180'], (-180., 180.)), (['closed -180..180', '0..360'], (0., 180., 360.)), (['closed -180..180', 'open -180..170'], (-180., -170.)), (['0..350', 'open -180..170'], (-180., -170.))):
        for az in cuts:
            u.tab('Plotting'); u.select(*names); u.choose(az=[az], el=[0.], f='all', pol=['VV']); u.draw('frequency'); left = {n: np.round(y, 2).tolist() for n, x, y, t in u.curves()}
            e = u.handover(); right = None if e else {n: np.round(s.y, 2).tolist() for n, s in zip(u.used(), u.plots()[0].series)}
            print(f'{names} active {names[-1]!r}, azimuth {az:g}: Plotting draws {len(left)} curves; report', 'REFUSED ' + e if e else 'same' if left == right else ('DIFFERENT', left, right))
except Exception: traceback.print_exc()
[print(q['where'], q['error'], q.get('trace', '')[-900:]) for q in u.p.problems[:4]]
leave(0)
