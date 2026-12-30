"""seams_random.py CHECKOUT SEED SECONDS OUT.npz: narrow filled seams (0.1 to 1.5 mm wide, 0.5 to 6 mm deep) in panels of 0.3 to 1.2 m, 2 to 10 GHz, less the same panel without the seam: Automatic against cubic meshes with 1.3 times the reference density."""
import os, sys, time
sys.argv, args = [sys.argv[0], sys.argv[1]], sys.argv[2:]
S = os.path.dirname(os.path.abspath(__file__)); exec(open(S+'/seam_in_panel.py').read().split("for case, ghz in zip(")[0])
seed, limit, out = int(args[0]), float(args[1]), args[2]; begun = time.time(); rows = []; k = 0
while time.time()-begun < limit:
    rng = np.random.default_rng([seed, k]); k += 1; u = rng.uniform; ghz = float(rng.choice([2., 3., 5., 8., 10.])); a = float(np.exp(u(np.log(min(300, 2500/ghz)), np.log(min(1200, 4000/ghz))))); h = a*u(.08, .2); w, d = 10**u(-1, .18), 10**u(-.3, .78)
    case = f'{a:.0f}x{h:.0f}@{u(-.35, .35)*a:.1f}:{w:.2f}x{d:.2f}:{u(2, 6):.3g}:{-u(0, .3):.3g}'; there, plain = drawn(case); told.clear()
    try:
        auto = [keep(solve_monostatic_rcs_2d_certified(s, [ghz], LOOKS, geometry_units='meters', execution_options=dict(automatic_options(), **OPTIONS))) for s in (there, plain)]
        ref = [field(solve_monostatic_rcs_2d(scale_snapshot_panel_density(s, 1.3), [ghz], LOOKS, geometry_units='meters', execution_options=dict(basis_order=3, mesh_strategy='global', factorization='dense', **OPTIONS))) for s in (there, plain)]
    except Exception as e: print(case, ghz, type(e).__name__, str(e)[:100]); continue
    wave = 2*np.pi*ghz*1e9/299792458.; level = lambda f: db(f)-10*np.log10(4*wave)+10*np.log10(wave/np.pi); x, got = ref[0]-ref[1], auto[0]-auto[1]
    for p in (0, 1): rows.append(np.stack([np.full(len(LOOKS), k), np.full(len(LOOKS), p), level(x[p]), db(x[p])-db(ref[1][p]).max(), db(got[p])-db(x[p]), db(x[p])-db(x[p]).max(), np.full(len(LOOKS), 1. if told[0].split('/')[1] == told[1].split('/')[1] else 0.)], 1))
    np.savez(out, rows=np.concatenate(rows))
print(f'seed {seed}: {k} panels')
