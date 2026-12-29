"""A1: two lines that overlap by a little once one of them is mirrored. Is it refused, and what does it cost?"""
from kit import *


def lines(meet, more=0):
    """one line on each side from y = -10 to 9.4 in all; they overlap by 2*meet"""
    def points(x, a, b): return ''.join(f'side{x},{x},{y:.4f},0\n' for y in np.linspace(a, b, 2+more))
    p = WORK/f'lines{meet}{more}.csv'; p.write_text('line,x,y,z\n'+points(3, -10., -.3+meet)+points(-3, 9.4, -.3-meet)); return p


def run(csv, name):
    v = example(); v.add_line(EXAMPLE/'seam.grim', csv, mirror='x')
    try: r = built(v, name)
    except Exception as exc: return str(exc).splitlines()[0][:150]
    return r


whole = WORK/'whole.csv'; whole.write_text('line,x,y,z\nside,3,-10,0\nside,3,9.4,0\n'); ref = run(whole, 'ref'); truth = field(ref.output_path)[0]; alone = field(ref.features_only_output_path)[0]
for meet, more in ((.0, 0), (.1, 0), (.2, 0), (.3, 0), (.31, 0), (.35, 0), (.3, 1), (.3, 8), (.1, 8)):
    r = run(lines(meet, more), f'o{meet}{more}')
    if isinstance(r, str): print(f'overlap {2*meet:.2f} in of 10, {2+more} points each: refused: {r}'); continue
    f, az, el, fr = field(r.output_path); parts = field(r.features_only_output_path)[0]
    gap = {k: np.abs(db(f[k])-db(truth[k])) for k in ('VV', 'HH')}; top = max(gap.values(), key=np.max); worst = max(gap, key=lambda k: gap[k].max()); at = np.unravel_index(gap[worst].argmax(), gap[worst].shape)
    strong = {k: gap[k][db(truth[k]) > db(truth[k]).max()-30].max() for k in gap}
    print(f'overlap {2*meet:.2f} in of 10, {2+more} points each: built. Vehicle off by more than 3 dB at {sum(int((g > 3).sum()) for g in gap.values())} of {sum(g.size for g in gap.values())} samples in VV and HH, most {gap[worst].max():.1f} dB ({worst}, azimuth {az[at[0]]:g}, elevation {el[at[1]]:g}, {fr[at[2]]:g} GHz, true level {db(truth[worst])[at]+10*np.log10(4*np.pi):.1f} dBsm); within 30 dB of the peak at most {max(strong.values()):.2f} dB')
