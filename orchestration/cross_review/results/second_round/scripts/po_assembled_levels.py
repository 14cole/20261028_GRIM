"""Rocket bodies put together from solids, "Solve the round body with GHOST": how far off is the result?

usage: po_assembled_levels.py x [GHZ [PART OF A CASE'S NAME ...]]     run in a folder of its own that holds the folder "out"
Right: GHOST's solution of the whole outline (the case "one solid"; for the hollow body open at the rear, GHOST's solution of its own outline).
"""
from po_assembled_outline import *
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; wanted = sys.argv[3:]; az = np.arange(0, 181, 1.); looks = np.stack([np.sin(np.radians(az)), 0*az, np.cos(np.radians(az))], 1)
P = lambda X, q: 10*np.log10(4*np.pi*np.mean(np.abs(X[q])**2, axis=0))
def exact(line):
    line = np.asarray(line, float); return rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line, np.zeros(len(line)-1, int), 1., 0., 36), looks, [ghz])[:, 0, 1::-1]      # at elevation 0 the file's VV is the field square to the plane of look and axis
hollow = np.concatenate([line[:-2], [[R, H], [R, 0], [R-.002, 0], [R-.002, .5], [0, .5]]]); right = {}
for name, parts in cases.items():
    if 'fins' in name or wanted and not any(w in name for w in wanted): continue
    own = 'open' in name
    if own not in right: right[own] = exact(hollow if own else line)
    ref = right[own]; T = np.concatenate(parts); p = write_stl('out/two.stl', T@np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]).T/.0254); print(name)
    for rnd in (False, True):
        begun = time.time()
        try: r = estimate_body_from_mesh(p, units='inches', output_grim='out/two.grim', frequencies_ghz=[ghz], azimuths_deg=az, elevations_deg=[0.], round_body=rnd)
        except Exception as e: print('   ', 'with GHOST' if rnd else 'PO alone  ', 'REFUSED:', str(e)[:200]); continue
        F = np.load(r['output'])['rcs_complex'][:, 0, 0, :2]; spent = time.time()-begun; said = r.get('warnings')
        print('   ', 'with GHOST' if rnd else 'PO alone  ', ' | '.join(f'{lo}-{hi}: {a:+.1f}/{b:+.1f}' for lo, hi in ((0, 30), (31, 75), (76, 105), (106, 149), (150, 180)) for a, b in [P(F, (az >= lo) & (az <= hi))-P(ref, (az >= lo) & (az <= hi))]),
              f'dB VV/HH, {100*np.mean(np.abs(db(F)-db(ref)) < 3):.0f}% within 3 dB, {spent:.0f} s', '| '+' | '.join(str(x)[:110] for x in said) if said else '', flush=True)
