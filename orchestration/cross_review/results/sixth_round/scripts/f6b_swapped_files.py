"""f6b_swapped_files.py ROUNDING VEHICLES [SEED]: which of the two files of a joint has the gap? GRIM sorts the chosen files by their outlines.

The same random round vehicles as in f6_rounded_profiles.py, each with one true joint 0.2 in deep and 0.5 in wide. ROUNDING: 0 exact, 1 0.0001 in, 2 0.001 in, 3 0.1 mm, 4 0.01 mm.
Where the order comes out wrong, the vehicle is built with it, and the field of the joint is compared with file with the joint minus file without it.
"""
import os, sys, collections
import numpy as np
from rv import tree
sys.argv, own = sys.argv[:1], sys.argv[1:]
import importlib.util
import GRIM_Backend
sys.path.insert(0, os.path.join(list(GRIM_Backend.__path__)[0], 'tests'))
import test_assembly_features as T
from GRIM_Backend.assembly.gaps import sort_pair
IN = 0.0254
source = open('f6_rounded_profiles.py').read().split("t = Case()")[0]; exec(compile(source, 'f6_rounded_profiles.py', 'exec'))
name, unit, digits = [('exact', 1., None), ('0.0001 in', IN, 4), ('0.001 in', IN, 3), ('0.1 mm', 1., 4), ('0.01 mm', 1., 5)][int(own[0])]
t = Case(); t.setUp(); r = np.random.default_rng(int(own[2]) if len(own) > 2 else 3); wrong = 0; seen = collections.Counter(); told = {}
for case in range(int(own[1])):
    L = r.uniform(1., 4.); shape = (L, L * r.uniform(.04, .08), L * r.uniform(.2, .35), L * r.uniform(.08, .15), L * .03)
    joint = (L * r.uniform(.45, .7), 0.5 * IN, 0.2 * IN); a, b, c = (int(r.integers(60, 120)) for _ in range(3))
    clean, notched = t.dir / f'clean{case}.grim', t.dir / f'joint{case}.grim'
    t.round(clean.name, draw(shape, a, None, unit, digits)); t.round(notched.name, draw(shape, b, joint, unit, digits), 0.02)
    found = [sort_pair(pair) == (str(notched), str(clean)) for pair in ((notched, clean), (clean, notched))]
    if all(found): continue
    wrong += 1; pair = sort_pair((notched, clean) if not found[0] else (clean, notched))
    T.write_stl(t.dir / 'tube.stl', T.revolved([tuple(p) for p in draw(shape, 90, None, 1., None)]) @ T.CAD2AXIS); t.body('other.grim', t.AZIMUTHS); t.round('third.grim', draw(shape, c, None, unit, digits))
    for vehicle, body, options in (('body is the file without the joint', clean.name, {}), ('body is a round body from a third drawing', 'third.grim', {}), ('body with its own mesh', 'other.grim', dict(surface_mesh=str(t.dir / 'tube.stl')))):
        try:
            plan = t.ringed(body, t.pair(os.path.basename(pair[0]), os.path.basename(pair[1])), **options); added = T.amplitude(t.features(plan)); truth = T.amplitude(T.load(notched)) - T.amplitude(T.load(clean))
            sign = 'opposite sign' if abs(added + truth).max() < 1e-9 * abs(truth).max() else 'right' if abs(added - truth).max() < 1e-9 * abs(truth).max() else 'other'
            asked = [str(w) for w in plan.validation_warnings if 'Joint' in str(w)]; seen[vehicle, f'built, joint with {sign}' + (', with a question' if asked else ', without a word')] += 1; told.setdefault((vehicle, 'question'), asked[:1])
        except ValueError as e: seen[vehicle, 'refused'] += 1; told.setdefault((vehicle, 'refused'), str(e)[:260])
print(f'{tree()} profiles with {name}: files sorted the wrong way around in {wrong} of {own[1]} vehicles')
for key in sorted(seen): print('     ', *key, seen[key])
for key, text in told.items(): print('         ', *key, text)
t.doCleanups()
