"""f6_rounded_profiles.py: a joint around a round body whose two profiles are drawn with other points and 0.001 in (or 0.1 mm).

Each vehicle has one true joint, 0.2 in deep. How many gaps are drawn, and is the vehicle refused?
"""
import os, sys, collections
import numpy as np
from rv import tree
import GRIM_Backend
sys.path.insert(0, os.path.join(list(GRIM_Backend.__path__)[0], 'tests'))
import test_assembly_features as T
IN = 0.0254


class Case(T.RingGaps):
    def runTest(self): pass


def skin(z, L, R, nose, tail, end):                      # z from the tip; an ogive nose, a tube and a boat tail
    rho = (R * R + nose * nose) / (2 * R)
    return np.where(z < nose, np.sqrt(np.maximum(rho ** 2 - (nose - np.minimum(z, nose)) ** 2, 0)) + R - rho,
                    np.where(z > L - tail, R - (R - end) * (np.clip(z - L + tail, 0, None) / tail) ** 2, R))


def draw(shape, points, joint, unit, digits):
    L, R, nose, tail, end = shape
    z = np.r_[nose * (1 - np.cos(np.linspace(0, np.pi / 2, points))), np.linspace(L - tail, L, points // 2)]
    rho = skin(z, *shape)
    if joint:
        at, wide, deep = joint; here = skin(np.array(at), *shape)
        z = np.r_[z, at, at, at + wide, at + wide]; rho = np.r_[rho, here, here - deep, here - deep, here]
    order = np.argsort(z, kind='stable'); out = np.stack([rho[order], L / 2 - z[order]], 1)
    if digits is not None: out = np.round(out / unit, digits) * unit
    out[0, 0] = 0; out = np.r_[out, [[0, out[-1, 1]]]]; return out[np.r_[True, np.any(np.diff(out, axis=0) != 0, axis=1)]]


t = Case(); t.setUp(); r = np.random.default_rng(3); r2 = np.random.default_rng(3)
print(tree())
for name, unit, digits in [('exact', 1., None), ('0.0001 in', IN, 4), ('0.001 in', IN, 3), ('0.1 mm', 1., 4), ('0.01 mm', 1., 5)][slice(*map(int, sys.argv[1:3])) if len(sys.argv) > 2 else slice(None)]:
    counts = collections.Counter(); refused = collections.Counter(); rings = []; example = None
    r = np.random.default_rng(3)
    for case in range(int(sys.argv[3]) if len(sys.argv) > 3 else 12):
        L = r.uniform(1., 4.); shape = (L, L * r.uniform(.04, .08), L * r.uniform(.2, .35), L * r.uniform(.08, .15), L * .03)
        joint = (L * r.uniform(.45, .7), 0.5 * IN, 0.2 * IN); a, b = int(r.integers(60, 120)), int(r.integers(60, 120))
        t.round('tube.grim', draw(shape, a, None, unit, digits)); t.round('notched.grim', draw(shape, b, joint, unit, digits), 0.02)
        t.round('third.grim', draw(shape, int(r.integers(60, 120)), None, unit, digits)); T.write_stl(t.dir / 'tube.stl', T.revolved([tuple(p) for p in draw(shape, 90, None, 1., None)]) @ T.CAD2AXIS); t.body('other.grim', t.AZIMUTHS)
        for vehicle, options in (('body is the file without the gap', dict(body='tube.grim')), ('body is a round body solved from a third drawing', dict(body='third.grim')), ('body with its own mesh', dict(body='other.grim', surface_mesh=str(t.dir / 'tube.stl')))):
            try:
                plan = t.ringed(options.pop('body'), t.ring, **options); n = len(plan.ring_paths_cad_m['Joint']); counts[vehicle, 'gaps drawn', n] += 1
                example = next((str(w)[:230] for w in plan.validation_warnings if 'already in the shape' in str(w)), example)
                refused[vehicle, 'with a question'] += any('already in the shape' in str(w) for w in plan.validation_warnings)
            except ValueError as e: refused[vehicle, 'refused'] += 1; example = str(e)[:220]
    print(f'  profiles with {name}:')
    for vehicle in ('body is the file without the gap', 'body is a round body solved from a third drawing', 'body with its own mesh'):
        drawn = sorted(k[2] for k, v in counts.items() if k[0] == vehicle for _ in range(v))
        print(f'      {vehicle}: gaps drawn {drawn}; wrong question {refused[vehicle, "with a question"]}, refused {refused[vehicle, "refused"]}')
    if example: print('         e.g.:', example)
t.doCleanups()
