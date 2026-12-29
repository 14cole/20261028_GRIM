"""low_step_in_tab.py CHECKOUT OUT [MM ...]: does the PO Solver tab take a rocket with a low band around its tube?
A rocket 2 m long, 0.1 m in radius, with a band 0.2 m long that stands out by so many mm. Prints what the tab says about the mesh, and the level of a run without the window."""
import sys, os, pathlib, warnings; warnings.simplefilter('ignore')
sys.path[:0] = [sys.argv[1], sys.argv[1]+'/tools/GHOST', str(pathlib.Path(__file__).resolve().parents[2]/'checks')]
import time
import numpy as np
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree, out = sys.argv[1], pathlib.Path(sys.argv[2]).resolve(); out.mkdir(parents=True, exist_ok=True); heights = [float(x) for x in sys.argv[3:]] or [0., 1., 3., 5., 8., 20.]
def rocket(high):
    R, H = 100., 1600.; line = [(0., 2000.)]+[(R*(1-(1-t)**2), H+400*(1-t)) for t in np.linspace(.1, .9, 9)]+[(R, H)]
    if high: line += [(R, 900.), (R+high, 900.), (R+high, 700.), (R, 700.)]
    line += [(R, 0.), (0., 0.)]; n = 48; turn = 2*np.pi*np.arange(n)/n; c, s = np.cos(turn), np.sin(turn); T = []
    for (r1, z1), (r2, z2) in zip(line, line[1:]):
        for i in range(n):
            j = (i+1) % n; a, b, d, e = (np.array([r*x[k], z, r*y[k]]) for r, z, k in ((r1, z1, i), (r1, z1, j), (r2, z2, j), (r2, z2, i)) for x, y in ((s, c),))
            if r1: T.append([a, b, d] if r2 == 0 else [a, b, d])
            if r2: T.append([a, d, e])
    return np.array(T)/1e3
def stl(path, T):
    n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; data = np.zeros(len(T), dtype=[('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]); data['n'], data['v'] = n, T.reshape(-1, 9); path.write_bytes(b'\0'*80+np.uint32(len(T)).tobytes()+data.tobytes())
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from GRIM_Backend.po.workspace import MeshSurvey
wrong = 0
for high in heights:
    path = out/f'band_{high:g}.stl'; T = rocket(high); stl(path, T); survey = MeshSurvey(str(path)); survey._thread.join(); said = survey.problem or 'ok'; wrong += bool(survey.problem)
    result = out/f'band_{high:g}.grim'; result.unlink(missing_ok=True)
    try: estimate_body_from_mesh(str(path), units='meters', output_grim=str(result), frequencies_ghz=[1.5], azimuths_deg=[80.], elevations_deg=[0.]); run = f"{20*np.log10(np.abs(np.load(result)['rcs_complex'].ravel()[0])*np.sqrt(4*np.pi)):.1f} dBsm" 
    except Exception as error: run = f'refused: {error}'
    print(f'{tree.rsplit("/", 1)[-1]}: band {high:g} mm high: the tab says: {said!r}, tried ways {len(survey.speeds)}; a run gives {run}', flush=True)
print(f'=== {wrong} of {len(heights)} meshes can not be used in the tab')
