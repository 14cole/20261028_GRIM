"""rays_shown.py CHECKOUT [CHECKOUT ...]: the rays that the PO Solver tab shows, on the example rocket: how far is the normal that a ray turns at from the flat face it hits on a fin?
Twelve looks, 4,000 rays each. Each checkout in a process of its own."""
import subprocess
import sys

sys.dont_write_bytecode = True
if len(sys.argv) > 2:
    for tree in sys.argv[1:]:
        print(subprocess.run([sys.executable, '-W', 'ignore', __file__, tree], capture_output=True, text=True).stdout, end='', flush=True)
    sys.exit()
import numpy as np

tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation.ray_view import RayView                  # noqa: E402

t, block, names = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')
view, met, real = RayView(t), [], RayView._normal
fin = np.isin(block, [number for number in np.unique(block) if (block == number).sum() == 352])
assert fin.sum() == 352 and len(view.shape.triangles) == len(t)


def seen(self, face, point):
    normal = real(self, face, point)
    lean = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', normal, self.shape.normals[face]), -1, 1)))
    met.append(lean[fin[face]])
    return normal


RayView._normal = seen
twice = [view.paths(az, el).share(2) for az in (20., 50., 80., 110., 140., 170.) for el in (0., 12.)]
met = np.concatenate(met)
print(f'{tree.rstrip("/").rsplit("/", 1)[-1]}: {len(met)} bounces on fins, normal of the ray off the flat face by {np.median(met):.2f} deg in the middle, more than 1 deg in {(met > 1).mean():.0%}, at most {met.max():.1f} deg; '
      f'rays that bounce twice or more, on average {np.mean(twice):.1%}')
