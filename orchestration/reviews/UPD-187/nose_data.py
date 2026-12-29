"""Levels over the azimuth near the nose of a rocket body: exact, PO alone and with GHOST. nose_data.py CHECKOUT OUT.npz GHZ"""
import sys
from pathlib import Path
base = Path('/home/user/20261028_GRIM/orchestration/reviews/PO_rim/irregular_rims.py')
text = base.read_text(encoding='utf-8')
__file__ = str(base)
exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'))
out, ghz = sys.argv[2], float(sys.argv[3])
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
angles = np.round(np.arange(-30, 30.01, .25), 2)
sides = 36 if ghz < 2 else 72
mesh = rings(BODIES['rocket'], sides, .28, 1)
faces = np.stack([mesh[..., 0], mesh[..., 2], -mesh[..., 1]], -1) / INCH         # the nose is +y
faces[..., 1] += 0
normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
data = np.zeros(len(faces), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
data['n'], data['v'] = normal / np.linalg.norm(normal, axis=1)[:, None], faces
kept = {'angles': angles, 'triangles': len(faces)}
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / 'body.stl'
    path.write_bytes(bytes(80) + np.uint32(len(faces)).tobytes() + data.tobytes())
    for name, round_body in (('alone', False), ('ghost', True)):
        grim = Path(folder) / f'{name}.grim'
        estimate_body_from_mesh(str(path), units='inches', output_grim=str(grim), frequencies_ghz=[ghz], azimuths_deg=(90 + angles).tolist(), elevations_deg=[0.], round_body=round_body)
        grid = RcsGrid.load(str(grim))
        print(name, grid.rcs.shape, [str(x) for x in grid.polarizations], grid.azimuths[:3], flush=True)
        kept[name] = np.asarray(grid.rcs)[:, 0, 0, :]
        kept['pols'] = [str(x) for x in grid.polarizations]
        kept['azimuths'] = np.asarray(grid.azimuths)
ASPECTS = np.unique(np.abs(angles))
true = exact(BODIES['rocket'], ghz, None)
kept['exact_aspects'], kept['exact'] = ASPECTS, true
np.savez(out, **kept)
