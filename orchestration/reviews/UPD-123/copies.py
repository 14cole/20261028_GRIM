"""UPD-123: copies of one 3-D part at the points of a CSV, against the exact field of the turned and moved part.

    PYTHONPATH=orchestration/checks:TREE:TREE/tools/GHOST python copies.py TREE OUT

The part is three short wires over a plate, "solved" with and without them as SENTRi writes it, and subtracted in GRIM.
"""
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))

# In the axes of the solved model: place in meters, direction, size. +Z is away from the skin.
WIRES = [((.012, .006, .004), (.8, .1, .3), .3 - .1j), ((-.008, .015, .010), (-.2, .9, .39), .15j), ((.004, -.012, .018), (.1, .1, .99), -.2)]


def seen(view, ghz, wires=WIRES, turn=np.eye(3), at=np.zeros(3)):
    """The exact field of the wires, turned and then moved to a place on the vehicle."""
    d, v, h = view
    return sum(size * channels(turn @ np.array(along), v, h) * np.exp(2j * wavenumber(ghz) * (d @ (turn @ np.array(place, float) + at)))[..., None]
               for place, along, size in wires)


def solved(name, step=1., lowest=0., polarizations=('pp', 'tt', 'pt', 'tp')):
    """The response of the part alone, from two SENTRi tables of a model that has its origin at the part."""
    phi, theta = np.arange(0., 360. + step, step), np.arange(0., 90. - lowest + step, step)
    view = looks(phi, 90. - theta, (90., 0, 0))                 # phi counts from the model's +X
    column = dict(tt=0, pp=1, tp=2, pt=2)

    def table(file, wires):
        lines = ['freq_MHz,theta_deg,phi_deg,' + ','.join(f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in polarizations)]
        plate = .05 * np.exp(1j * .3) * np.array([1., 1., .1])
        blocks = []
        for ghz in GHZ:
            f = np.sqrt(4 * np.pi) * (seen(view, ghz, wires or [(np.zeros(3), (0, 0, 1), 0)]) + plate)[..., [column[c] for c in polarizations]]
            a, t = np.meshgrid(phi, theta, indexing='ij')
            cells = np.stack([20 * np.log10(np.abs(f)), np.degrees(np.angle(f))], -1).reshape(a.size, -1)
            blocks.append(np.column_stack([np.full(a.size, 1000 * ghz), t.ravel(), a.ravel(), cells]))
        np.savetxt(p.work / file, np.concatenate(blocks), delimiter=',', header=lines[0], comments='', fmt='%.17g')
        return RcsGrid.read_SENTRi(str(p.work / file)).convert_sentri_elevation_to_grim()

    table('with.csv', WIRES).coherent_subtract(table('without.csv', [])).save(p.work / name)


def turned(normal, angle=None, roll=None):
    """Columns: where the model's X, Y and Z point on the vehicle. The angle counts like azimuth: 0 = +x, 90 = +y, the nose."""
    z = unit(np.array(normal, float))
    x = np.array(roll, float) if roll is not None else np.array([0., 1., 0.]) if angle is None else np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle)), 0.])
    x = unit(x - (x @ z) * z)
    return np.column_stack([x, np.cross(z, x), z])


def truth(places, behind=None, az=AZ, el=EL, one_sided=True):
    """places: (at in meters, normal, turn as a matrix)."""
    view = looks(az, el)
    total = 0
    for at, normal, turn in places:
        at, normal = np.array(at, float), unit(np.array(normal, float))
        lit = ((view[0] @ normal > 0) | (not one_sided)) & (~behind(at[None], view[0])[0] if behind else True)
        total = total + np.stack([seen(view, f, turn=turn, at=at) * lit[..., None] for f in GHZ], 2)
    return total
