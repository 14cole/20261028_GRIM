"""refused_in_tab.py CHECKOUT [GHZ=3]: four bodies of two solids that go into each other, through the whole run of the tab with "Solve the round body with GHOST": a tube 1.7 m long, 0.2 m across, with a boat tail of 20 degrees 12 mm inside, with a nose cone of 60 degrees 8 mm inside, with a flare of 30 degrees around its end, both flush at the rear, and the same flare 1 mm longer than the tube.
Told: what GRIM says, or how far the levels are from GHOST's exact solution of the true outline, elevation 0."""
import os, sys, tempfile, pathlib, struct, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
if __name__ == '__main__':
    tree = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:]); ghz = float(opt.get('GHZ', 3)); keep = sys.argv; sys.argv = ['x', tree, '0', '0']; here = pathlib.Path(__file__).resolve().parents[1]/'UPD-261'
    exec((here/'into_each_other.py').read_text(encoding='utf-8').split('OVER = [')[0].replace('pathlib.Path(__file__).with_name(', '(here/')); sys.argv = keep
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    from GRIM_Backend.datasets.grid import RcsGrid
    folder = pathlib.Path(tempfile.mkdtemp()); az = np.arange(0., 181., 1.); long = .4 * R / np.tan(np.radians(30)); print(tree.rstrip('/').split('/')[-1], f'{ghz:g} GHz')
    for name, kind, lean, by in (('boat tail of 20 degrees, 12 mm inside', 'boat tail', 20, .012), ('nose cone of 60 degrees, 8 mm inside', 'nose cone', 60, .008), ('flare of 30 degrees, flush at the rear', 'flare', 30, long), ('the same flare, 1 mm longer than the tube', 'flare', 30, long - 1e-3)):
        parts, _ = pair(kind, lean, by); q = np.concatenate([turned(p, SIDES, 0., 9.) for p in parts])[:, :, [2, 0, 1]].astype('<f4'); stl = folder/(name.split(',')[0].replace(' ', '_') + f'_{by*1e4:.0f}.stl')
        data = np.zeros(len(q), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); data['v'] = q; stl.write_bytes(b'\0' * 80 + struct.pack('<I', len(q)) + data.tobytes()); out = stl.with_suffix('.grim')
        try: estimate_body_from_mesh(str(stl), units='meters', output_grim=str(out), frequencies_ghz=[ghz], azimuths_deg=list(az), elevations_deg=[0.], round_body=True)
        except Exception as error: print(f'  {name}: {type(error).__name__}: {error}', flush=True); continue
        g = RcsGrid.load(str(out)); level_ = 10 * np.log10(np.maximum(np.asarray(g.rcs_power)[:, 0, 0, :], 1e-30)); pols = [str(p) for p in g.polarizations]; line = together(parts); a = np.radians(az); L = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
        f = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., SIDES), L, [ghz]))[:, 0, :2]; E = 20 * np.log10(np.abs(f) + 1e-12) + 10 * np.log10(4 * np.pi)
        for p, e in (('VV', E[:, 1]), ('HH', E[:, 0])):
            d = np.abs(level_[:, pols.index(p)] - e)[e > e.max() - 40]; print(f'  {name}: {p} within 3 dB of the exact solution {100 * (d <= 3).mean():.0f}%, most {d.max():.1f} dB', flush=True)
