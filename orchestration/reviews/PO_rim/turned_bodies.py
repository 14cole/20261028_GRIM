"""The same irregular body turned, moved, scaled and written in single precision: turned_bodies.py CHECKOUT [fins]

A rocket body (36 sides, irregular) near the nose at 1.5 GHz. Turned about the vertical axis together with the looks, mirrored, moved by up
to 50 m, scaled by 0.01 and 40 with the wavelength, with its triangles in another order and their corners in another turn, and in single precision
as in an STL file, it must give the same VV and HH: the lean of the triangles may not depend on where a body stands or how a file lists it.
Turning may change a look by up to 0.2 dB, in every version: triangles that can be shadowed are cut into pieces, whose size goes by the box around
the body. With fins, looks in deep gaps of the pattern change by more, also in every version.
"""
import sys
from pathlib import Path

base = Path(__file__).resolve().with_name('irregular_rims.py')
text = base.read_text(encoding='utf-8')
__file__ = str(base)
exec(compile(text[:text.index("\nif __name__ == '__main__':")], str(base), 'exec'))
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape

lying = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)          # the nose is +y, as in GRIM's own example
mesh = lying(np.concatenate([rings(BODIES['rocket'], 36, .28, 1), *([fins()] if 'fins' in sys.argv else [])]))
angle = np.radians(np.concatenate([np.arange(0, 3, .25), np.arange(3, 31, 3.)]))
turn = np.radians(20)                                  # looks out of the fins' plane
looks = lying(np.stack([np.sin(angle) * np.cos(turn), np.sin(angle) * np.sin(turn), np.cos(angle)], 1))


def level(triangles, directions, ghz=1.5, bounces=1):
    field = MeshBody(MeshShape(triangles), bounces=bounces).fields(directions, [ghz], workers=1)[:, 0, :2]
    return 10 * np.log10(4 * np.pi * np.abs(field) ** 2 + 1e-30)


draw = np.random.default_rng(5)
plain, wrong = level(mesh, looks), 0


def tell(name, found, limit):
    global wrong
    off = np.abs(found - plain)
    look, pol = np.unravel_index(off.argmax(), off.shape)
    wrong += off.max() > limit
    print(f'{"right" if off.max() <= limit else "WRONG"}  {name:44s} largest change {off.max():.2e} dB, at {np.degrees(angle[look]):.2f} deg, {("VV", "HH")[pol]}, level {plain[look, pol]:.1f} dBsm', flush=True)


for degrees in (37.3, 123.4, 271.9):
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    q = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    tell(f'turned by {degrees:g} degrees', level(mesh @ q.T, looks @ q.T), .2)
tell('mirrored', level((mesh * [-1, 1, 1])[:, ::-1], looks * [-1, 1, 1]), .01)
for far in (1., 50.):
    tell(f'moved by {far:g} m', level(mesh + draw.normal(size=3) * far, looks), .01)
for scale in (.01, 40.):
    tell(f'{scale:g} times the size at the same wavelengths', level(mesh * scale, looks, 1.5 / scale) - 20 * np.log10(scale), .01)
order = draw.permutation(len(mesh))
first = draw.integers(0, 3, len(mesh))
tell('another order of triangles and corners', level(np.stack([mesh[np.arange(len(mesh)), (first + k) % 3] for k in range(3)], 1)[order], looks), .01)
tell('in single precision', level(mesh.astype(np.float32).astype(float), looks), .05)
tell('in single precision, 3 m from the origin', level((mesh + 3.).astype(np.float32).astype(float), looks), .05)
tell('in inches with 6 digits, as text files have', level(np.vectorize(lambda v: float(f'{v:.6g}'))(mesh / INCH) * INCH, looks), .05)
print(f'=== {wrong} WRONG', flush=True)
