"""says.py CHECKOUT: up to which frequency a checkout calls meshes fine enough, on shapes whose right number is known. In GHz.

Right is the frequency at which the flats lie 1/100 of a wavelength inside the round skin, and "any" for a body of flat faces."""
import sys, math, time; from pathlib import Path; import numpy as np
tree = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(tree), str(tree / 'tools/GHOST')]
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.tests.test_assembly_mesh import prism, round_mesh, box
D = Path(__file__).resolve().parents[1] / 'drawings'; IN = .0254
C = .299792458 / 100
def say(name, t, right=None):
    begun = time.time(); shape = MeshShape(np.asarray(t, float)); made = time.time() - begun; f = shape.coarse_above_ghz()
    print(f"{name:58s} {len(t):7,d}   {'any' if math.isinf(f) else f'{f:.2f}':>10s}   {'' if right is None else ('any' if math.isinf(right) else f'{right:.2f}'):>8s}   {made:5.1f} s", flush=True)
tube = lambda r, L, n: round_mesh([(0.0, L / 2), (r, L / 2), (r, -L / 2), (0.0, -L / 2)], n) * IN
chord = lambda r, n: C / (r * IN * (1 - math.cos(math.pi / n)))          # 1/100 of a wavelength is the distance of the flat from the circle
print(f"{'':58s} {'triangles':>9s}   {'says':>10s}   {'right':>8s}")
for n in (6, 8, 12, 24, 48, 96): say(f'tube 8 in across, {n} sides', tube(4, 96, n), math.inf if n == 6 else chord(4, n))
say('box 10 x 40 x 2 in', box((.25, 1., .05)), math.inf)
a = np.linspace(0, math.pi, 25); say('sphere 8 in across, 24 steps from pole to pole, 48 around', round_mesh([(4 * math.sin(x), 4 * math.cos(x)) for x in a], 48) * IN, chord(4, 48))
say('cone 4 in radius 20 in long, 48 sides', round_mesh([(0, 20), (4, 0), (0, 0)], 48) * IN, chord(4, 48))
n12 = np.linspace(0, math.pi, 13); cap = [(4 * math.sin(x / 2), 44 + 4 * math.cos(x / 2)) for x in n12[::4]]; fine = [(4 * math.sin(x / 2), 44 + 4 * math.cos(x / 2)) for x in np.linspace(0, math.pi, 25)]
say('tube of 96 sides, round nose in 3 steps lengthwise', round_mesh(cap + [(4, -48), (0, -48)], 96) * IN, C / (4 * IN * (1 - math.cos(math.pi / 12))))
say('the same, round nose in 24 steps', round_mesh(fine + [(4, -48), (0, -48)], 96) * IN, chord(4, 96))
wedge = lambda h: prism([(-10, 0), (0, h), (10, 0), (0, -h)], 0, 40) * IN; hexa = lambda h, b: prism([(-10, 0), (-10 + b, h), (10 - b, h), (10, 0), (10 - b, -h), (-10 + b, -h)], 0, 40) * IN
say('wing, double wedge, 2 in thick', wedge(1), math.inf); say('wing, hexagon, bevels of 14 degrees', hexa(.5, 2), math.inf); say('wing, hexagon, bevels of 35 degrees', hexa(.7, 1), math.inf)
def foil(k, chord_=20., thick=.12):
    x = .5 * (1 - np.cos(np.linspace(0, math.pi, k + 1))); y = 5 * thick * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); up = [(chord_ * (.5 - a), chord_ * b) for a, b in zip(x, y)]
    return prism(up[::-1][:-1] + [(a, -b) for a, b in up][:-1], 0, 60) * IN
for k in (6, 12, 24, 48): say(f'wing, NACA 0012, 20 in chord, {k} steps', foil(k))
def front(radius, steps):
    a = np.linspace(math.pi / 2, -math.pi / 2, steps + 1); return prism([(-10, 0), (-8, radius)] + [(10 - radius + radius * math.cos(x), radius * math.sin(x)) for x in a] + [(-8, -radius)], 0, 40) * IN
for r, k in ((.5, 3), (.5, 4), (.5, 12), (.1, 3), (.1, 4)): say(f'flat wing, front rounded with {r} in, {k} steps', front(r, k), math.inf if k == 3 else C / (r * IN * (1 - math.cos(math.pi / 2 / k))))
say("GRIM's example rocket", read_surface_blocks(tree / 'GRIM_Backend/po/example/rocket.exo')[0] * IN, chord(3, 48))
# Skin so fine that it hardly bends from facet to facet counts as round too, or a few rounded edges would speak for the whole body.
say('very fine tube (720 sides) and a flat wing, front 0.1 in, 4 steps', np.concatenate([tube(4, 96, 720), front(.1, 4) + np.array([0, 60 * IN, 0])]), chord(4, 720))
single = lambda t: np.asarray(t, np.float32).astype(float); turn = np.linalg.qr(np.random.default_rng(1).normal(size=(3, 3)))[0]
say('double wedge, turned, 1,000 in from the origin, single precision', single(wedge(1) @ turn + 25.4), math.inf)
for name, n, r in (('canards', 48, 3), ('cruise', 48, 4), ('cruciform', 48, 3.5), ('codex', 48, 4)): say(f'CAD export with 48 sides, {name}', np.load(D / f'cad_{name}.npy'), chord(r, n))
