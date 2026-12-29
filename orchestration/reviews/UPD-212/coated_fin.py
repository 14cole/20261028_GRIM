"""Coated thin fins with a round front edge against GHOST's 2-D solver (surface impedance).  usage: coated_fin.py CHECKOUT

A long fin 12 in deep with a half-round front in 3, 6, 12 and 24 flat facets and a sharp rear edge, coated all over. PO less exact, mean from 0 to 30 degrees
from the plane of the fin in dB, and share of looks from 0 to 60 degrees within 3 dB. HH has its field along the front edge, VV square to the fin.
"""
import math, sys, tempfile, warnings
from pathlib import Path
source = Path(__file__).resolve().parent.parent/'PO_thin_edges/thin_edges.py'
space = {'__file__': str(source), '__name__': 'fins'}; exec(compile(source.read_text().split("\nif __name__ == '__main__':")[0], str(source), 'exec'), space); globals().update({k: v for k, v in space.items() if not k.startswith('__')})
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
def exact(section, ghz, z):
    text = 'title: fin\nsegment: fin 2\nproperties: 2 -20 0 1 0\n'+''.join(f'{a[0]*INCH:.12g} {a[1]*INCH:.12g} {b[0]*INCH:.12g} {b[1]*INCH:.12g}\n' for a, b in zip(section, section[1:]))+f'IBCS_Resistances:\n1 constant {z.real:g} {z.imag:g} 0 0\nDielectrics:\n'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'fin.geo'; path.write_text(text); snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_2d(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [ghz], ANGLES.tolist(), geometry_units='meters')
    return [np.array([row['rcs_db'] for row in solved['co_solved_samples'][pol]])+10*math.log10(2*ghz/.299792458) for pol in ('VV', 'HH')]
def coated(section, ghz, z):
    field = np.abs(MeshBody(MeshShape(wings['wing'](section)), bounces=1).fields(LOOKS, [ghz], workers=1, impedance=np.array([[z/376.730313668]]))[:, 0, :2])
    return (20*np.log10(np.maximum(field, 1e-9)/SPAN)+10*math.log10(4*math.pi)).T
if __name__ == '__main__':
    for z in (100+0j, 50+100j, 377+0j):
        for thick in (.25, .5):
            for ghz in (1.5, 3., 6., 10.):
                right = exact(fin_section(12, thick, 24), ghz, z); got = [coated(fin_section(12, thick, n), ghz, z) for n in (3, 6, 12, 24)]
                print(f'{sys.argv[1][-4:]} {z.real:g}{z.imag:+g}j ohm, {thick:g} in thick, {ghz:g} GHz (3, 6, 12, 24 facets): '+' | '.join(f'{name} '+' '.join(told(each[pol]-right[pol]) for each in got) for pol, name in ((1, 'HH'), (0, 'VV'))), flush=True)
