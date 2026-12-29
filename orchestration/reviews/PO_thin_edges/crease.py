"""crease.py CHECKOUT [GHZ …]: what the crease of a shallow bevel adds, against GHOST's exact 2-D solution.

A fin 12 in deep with a sharp front whose bevels begin at a crease of 10 to 30 degrees, bare metal. PO with the crease as an edge, as GRIM finds it when
it is a single bend, and without it, as GRIM leaves it out if a rounding with small steps lies at the other end of the same flat side. Looks from 0 to 90
degrees above the plane of the fin, from the front. Mean level less exact in parts of 30 degrees (VV / HH) and share of looks within 3 dB.
"""
import sys
from pathlib import Path
tree, asked = sys.argv[1], [float(v) for v in sys.argv[2:]] or [1.5, 3., 6., 10.]
source = Path(__file__).resolve().parents[1] / 'PO_rim/unswept_wing.py'; sys.argv = [str(source), tree]
exec(source.read_text().split("\nif __name__ == '__main__':")[0])
from GRIM_Backend.po.calculation import mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
ANGLES[:] = [*np.arange(0., 90.1, 2.)]
CHORD, up = 12., np.arange(0., 90.1, 2.)


def fin(thick, long):
    h, back, front = thick/2, -CHORD/2, CHORD/2
    return np.array([[back, h], [front - long, h], [front, 0], [front - long, -h], [back, -h], [back, h]], float)


def level(section, ghz, crease):
    before = mesh_estimate.CREASE_DEG; mesh_estimate.CREASE_DEG = before if crease else 89.
    try: shape = MeshShape(wing(section))
    finally: mesh_estimate.CREASE_DEG = before
    a = np.radians(ANGLES); looks = np.stack([np.cos(a), 0*a, np.sin(a)], 1)
    field = MeshBody(shape, bounces=1).fields(looks, np.array([ghz]), workers=1)[:, 0]
    return [20*np.log10(np.abs(field[:, k])/SPAN + 1e-12) + 10*np.log10(4*np.pi) for k in (0, 1)]


print(Path(tree).name, flush=True)
for thick, long in ((.25, .7), (.25, .35), (.5, 1.), (1., 2.)):
    for ghz in asked:
        true = exact(fin(thick, long), ghz)
        for name, crease in (('with the crease', True), ('without', False)):
            got = level(fin(thick, long), ghz, crease); text = []
            for low in (0, 30, 60):
                s = (up >= low) & (up <= low + 30)
                text.append(' / '.join(f'{10*np.log10(np.mean(10**(g[s]/10))/np.mean(10**(t[s]/10))):+5.1f} {np.mean(np.abs(g[s] - t[s]) <= 3):4.0%}' for g, t in zip(got, true)))
            print(f'{thick:.2f} in thick, crease of {np.degrees(np.arctan(thick/2/long)):.0f} deg, {ghz:4g} GHz, {name:15s}: ' + '  |  '.join(text), flush=True)
