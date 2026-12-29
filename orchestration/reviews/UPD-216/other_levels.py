"""other_levels.py CHECKOUT [GHZ [PART OF A NAME …]]: the bodies of other_solids.py without fins or wings, with "Solve the round body with GHOST" (and PO alone),
less GHOST's exact solution of the true outline. Azimuths 0 to 180 degrees from the nose in steps of 1, elevation 0. Mean level in sectors, VV / HH, and looks within 3 dB.
"""
import sys, pathlib, tempfile
tree, ghz, wanted = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.5, sys.argv[3:]
sys.argv = [sys.argv[0], tree]; source = pathlib.Path(__file__).with_name('other_solids.py'); __file__ = str(source)
chosen = wanted; exec(source.read_text().split("\nif __name__ == '__main__':")[0]); wanted = chosen
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
az = np.arange(0, 181, 1.); looks = np.stack([np.sin(np.radians(az)), 0*az, np.cos(np.radians(az))], 1); folder = tempfile.mkdtemp()
print(pathlib.Path(tree).name, ghz, 'GHz', flush=True)
for name, (parts, true) in cases.items():
    if 'fin' in name or 'wing' in name or 'none' in name or 'duct' in name or wanted and not any(w in name for w in wanted): continue
    true = np.array(true, float); true = true if true[0, 1] > true[-1, 1] else true[::-1]
    ref = rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), true, np.zeros(len(true)-1, int), 1., 0., 36), looks, [ghz])[:, 0, 1::-1]
    path = write_stl(folder + '/body.stl', np.concatenate(parts)@np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]).T/.0254); print(name, flush=True)
    for rnd in (False, True):
        begun = time.time()
        try: made = estimate_body_from_mesh(path, units='inches', output_grim=folder + '/body.grim', frequencies_ghz=[ghz], azimuths_deg=az, elevations_deg=[0.], round_body=rnd)
        except Exception as e: print('    with GHOST REFUSED:', str(e)[:150], flush=True); continue
        F = np.load(made['output'])['rcs_complex'][:, 0, 0, :2]; P = lambda X, q: 10*np.log10(np.mean(np.abs(X[q])**2, axis=0)); off = np.abs(db(F) - db(ref)) < 3; text = []
        for lo, hi in ((0, 30), (31, 75), (76, 105), (106, 149), (150, 180)):
            q = (az >= lo) & (az <= hi); a, b = P(F, q) - P(ref, q); text.append(f'{lo}-{hi}: {a:+.1f}/{b:+.1f} {np.mean(off[q]):4.0%}')
        print('   ', 'with GHOST' if rnd else 'PO alone  ', ' | '.join(text), f'| all {np.mean(off):.0%}, {time.time()-begun:.0f} s', flush=True)
