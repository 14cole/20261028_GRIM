"""square_rear.py CHECKOUT [GHZ …]: a thin fin whose rear is cut square, seen from the front, against GHOST's exact 2-D solution.

PO with the rear as drawn (two edges of 90 degrees), with the last bit of the PO mesh drawn to one sharp edge, and, in versions with the rule for
small roundings (UPD-212), with that rule also joining the two edges of a square cut ("joined"). Fin 12 in deep, bare metal, its
front a wedge 1 in long, so that the rear decides. Looks from 0 to 30 degrees above its plane, in the direction of the front. Mean level less exact
(VV, field across the fin / HH, field along its edges) and share of looks within 3 dB. Then the levels in the plane and near it.
"""
import sys
from pathlib import Path
tree, asked = sys.argv[1], [float(v) for v in sys.argv[2:]] or [1.5, 3., 6., 10.]
source = Path(__file__).resolve().parents[1] / 'PO_rim/unswept_wing.py'; sys.argv = [str(source), tree]
exec(source.read_text().split("\nif __name__ == '__main__':")[0])
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
try: from GRIM_Backend.po.calculation import small_roundings
except ImportError: small_roundings = None
ANGLES[:] = [*np.arange(0., 30.1, 1.)]
CHORD = 12.


def fin(thick, rear):
    """Points from the rear over the top to the front and back below, in inches. rear: 'square', or the length over which it narrows to an edge."""
    h, back, front = thick/2, -CHORD/2, CHORD/2
    if rear == 'square': return np.array([[back, h], [front - 1, h], [front, 0], [front - 1, -h], [back, -h], [back, h]], float)
    return np.array([[back, 0], [back + rear, h], [front - 1, h], [front, 0], [front - 1, -h], [back + rear, -h], [back, 0]], float)


def level(section, ghz, joined=False):
    if small_roundings is None: return _level(section, ghz)
    before = small_roundings._DRAWN_EDGE; small_roundings._DRAWN_EDGE = 100. if joined else before
    try: return _level(section, ghz)
    finally: small_roundings._DRAWN_EDGE = before


def _level(section, ghz):
    up = np.radians(ANGLES); looks = np.stack([np.cos(up), 0*up, np.sin(up)], 1)
    field = MeshBody(MeshShape(wing(section)), bounces=1).fields(looks, np.array([ghz]), workers=1)[:, 0]
    return [20*np.log10(np.abs(field[:, k])/SPAN + 1e-12) + 10*np.log10(4*np.pi) for k in (0, 1)]


print(Path(tree).name, flush=True)
for thick in (.125, .25, .5):
    for ghz in asked:
        true = exact(fin(thick, 'square'), ghz); waves = thick*INCH*ghz/.299792458
        for name, rear in (('two edges', 'square'), ('one edge', max(2*thick, .5)), ('joined', 'square'))[:3 if small_roundings else 2]:
            got = level(fin(thick, rear), ghz, name == 'joined'); off = [g - t for g, t in zip(got, true)]
            mean = [10*np.log10(np.mean(10**(g/10))/np.mean(10**(t/10))) for g, t in zip(got, true)]
            print(f'{thick:5.3f} in = {waves:5.3f} wavelengths, {ghz:4g} GHz, {name:9s}: ' + '   '.join(
                f'{pol} {m:+6.1f} dB {np.mean(np.abs(o) <= 3):4.0%} | 0, 5, 10, 20 deg ' + ' '.join(f'{o[i]:+6.1f}' for i in (0, 5, 10, 20)) for pol, m, o in zip(('VV', 'HH'), mean, off)), flush=True)
