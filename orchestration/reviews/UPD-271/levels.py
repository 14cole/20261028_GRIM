"""levels.py CHECKOUT SEED COUNT [GHZ=1] [EL=0,20] [any option of UPD-268/cruise_missiles.py]

Does the check box "Solve the round body with GHOST" put the right thing into the result of a missile whose body it only finds now? With it a run is PO of the whole mesh, less PO of the round body,
plus GHOST's solution of the round body. So what the check box changes on the whole missile must be what it changes on the bare body alone, which every version finds. Four runs through the entry the tab uses
for each of the random missiles of cruise_missiles.py, turned in space at random: missile and bare body, each with and without the check box. Told: how far the level with the check box is from
(missile without it + change on the bare body), all looks, VV and HH.
"""
import os, struct, sys, tempfile, time
import numpy as np
keep = list(sys.argv); opt = dict(a.split('=') for a in keep[4:] if '=' in a); ghz = float(opt.pop('GHZ', 1)); el = [float(v) for v in opt.pop('EL', '0,20').split(',')]
here = os.path.dirname(os.path.abspath(__file__)); script = os.path.join(here, '..', 'UPD-268', 'cruise_missiles.py'); made = []
source = open(script, encoding='utf-8').read(); mark = 'shape = MeshShape(t)'; assert source.count(mark) == 1
source = source.replace(mark, 'keep_these(t, parts[0] @ q + away, wide / R, len(turn)); shape = MeshShape(parts[0])')      # only the meshes are wanted here
sys.argv = [script, *keep[1:4], *[a for a in keep[4:] if not a.startswith(('GHZ=', 'EL='))]]
say, out = print, sys.stdout; sys.stdout = open(os.devnull, 'w')
exec(compile(source, script, 'exec'), {'__file__': script, '__name__': 'missiles', 'keep_these': lambda *a: made.append(a)}); sys.stdout = out
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
folder = tempfile.TemporaryDirectory(); begun = time.time(); az = np.arange(0., 360., 3.)


def run(t, check, name):
    """(look, VV HH) in meters."""
    a = np.zeros(len(t), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); a['v'] = t; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a['n'] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    path = os.path.join(folder.name, name); open(path + '.stl', 'wb').write(b'\0' * 80 + struct.pack('<I', len(t)) + a.tobytes())
    got = estimate_body_from_mesh(path + '.stl', units='meters', output_grim=path + f'_{check:d}.grim', frequencies_ghz=[ghz], azimuths_deg=az, elevations_deg=el, round_body=check)
    return np.load(got['output'])['rcs_complex'][:, :, 0, :2].reshape(-1, 2)


level = lambda f: 20 * np.log10(np.maximum(np.abs(f), 1e-9)) + 10 * np.log10(4 * np.pi); worst = []
for i, (whole, bare, wide, fins) in enumerate(made):
    try: with_, without, b_with, b_without = run(whole, True, f'w{i}'), run(whole, False, f'w{i}'), run(bare, True, f'b{i}'), run(bare, False, f'b{i}')
    except ValueError as e: say(f'  {i}: {str(e)[:120]}'); continue
    right = without + b_with - b_without; d = np.abs(level(with_) - level(right)); near = level(right) > level(right).max(axis=0) - 30; changed = np.abs(level(with_) - level(without)); worst.append(d[near].max())
    say(f'  {i}, wing {wide:.1f} radii each side, {fins} fins, {len(whole)} triangles: the check box moves the levels by {np.median(changed):.1f} dB (median), {changed[near].max():.1f} at most within 30 dB of the peak; off by {d[near].max():.3f} dB at most there, {d.max():.3f} anywhere', flush=True)
say(f'{os.path.basename(keep[1])}, seed {keep[2]}, {ghz:g} GHz, {len(worst)} of {len(made)} missiles run with the check box: at most {max(worst, default=0.):.3f} dB off within 30 dB of the peak; {time.time() - begun:.0f} s')
