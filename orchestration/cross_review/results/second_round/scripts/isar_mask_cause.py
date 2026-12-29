"""Is support.sampling_limits the cause? The same cuts with the step taken from the coarsest part (changed in memory only)."""
import sys
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_two_steps.py'), encoding='utf-8').read().split("for m in ({}")[0].replace("[(.5, .3, 0., .3)], [(-.2, -.4, 0., 1.)]", "[(.3, .2, 0., .3)], [(-.35, -.3, 0., 1.)]").replace(".35, y", ".25, y").replace("y-.35", "y-.25").replace("y+.35", "y+.25").replace("x-.35", "x-.25").replace("x+.35", "x+.25")
exec(src)
from GRIM_Backend.isar import support, mask_operator, masking
def go(tag):
    print(tag)
    run('0.5 deg', C_, f, aperture_mode='coherent')
    run('0.5 deg with 0.2 deg in 10..20', U(*C_, *np.arange(10, 20.01, .2)), f, aperture_mode='coherent')
    run('0.5 deg with 0.1 deg in 10..20', U(*C_, *np.arange(10, 20.01, .1)), f, aperture_mode='coherent')
go('GRIM as it is')
def coarse(az, fr, el=0.):
    s = C0/(4*abs(np.cos(np.radians(el)))); return s/(np.max(fr)*np.radians(np.diff(np.unique(az)).max())), s/np.diff(np.unique(fr)).max()
for m in (support, mask_operator): m.sampling_limits = coarse
go('with the coarsest step in support.sampling_limits')
