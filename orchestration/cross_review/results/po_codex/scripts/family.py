"""family.py CHECKOUT CODEX_CORE OUT GHZ MODEL...: Codex's calibration bodies (core/models.py of its branch codex/po-solver-investigation-91c53fe8, folder CODEX_CORE) in the PO Solver of a checkout, alone and with "Solve the round body with GHOST", against its full-wave levels (absolute.csv there).
The orchestrator's own full-wave solver (../../fifth_round/scripts/po/mom.py) gives the same levels on the same triangles.
Printed: looks within 3 dB (VV and HH, only those that settled within 0.5 dB in the reference); then, for each two models, how often a change of more than 3 dB goes the other way."""
import sys, csv, pathlib, warnings; warnings.simplefilter('ignore')
tree, core, out, ghz, kinds = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]).resolve(), float(sys.argv[4]), sys.argv[5:]
sys.path[:0] = [tree, tree+'/tools/GHOST', str(core)]
import numpy as np, models
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
out.mkdir(parents=True, exist_ok=True); rows = [r for r in csv.DictReader(open(core/'absolute.csv')) if float(r['GHz']) == ghz and r['pol'] in ('VV', 'HH') and r['mode'] == 'all']
def stl(path, T):
    n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; data = np.zeros(len(T), dtype=[('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]); data['n'], data['v'] = n, T.reshape(-1, 9); path.write_bytes(b'\0'*80+np.uint32(len(T)).tobytes()+data.tobytes())
got = {}
for kind in kinds:
    mesh = out/f'{kind}.stl'; stl(mesh, models.model(kind, 1)); ref, sure = np.full((18, 4, 2), np.nan), np.zeros((18, 4, 2), bool)
    for r in rows:
        if r['model'] == kind: w = list(models.A).index(int(r['az'])), list(models.E).index(int(r['el'])), ('VV', 'HH').index(r['pol']); ref[w], sure[w] = float(r['ref_dBsm']), r['stable'] == '1'
    levels = {}
    for way, round_ in (('PO alone', False), ('round body with GHOST', True)):
        result = out/f'{kind}_{ghz:g}_{int(round_)}.grim'; result.unlink(missing_ok=True); order = np.argsort(models.A)
        estimate_body_from_mesh(str(mesh), units='meters', output_grim=str(result), frequencies_ghz=[ghz], azimuths_deg=models.A.astype(float).tolist(), elevations_deg=models.E.astype(float).tolist(), round_body=round_)
        z = np.load(result); names = [str(x) for x in z['polarizations']]; f = z['rcs_complex'][:, :, 0]; level = 20*np.log10(np.abs(np.stack([f[:, :, names.index('VV')], f[:, :, names.index('HH')]], 2))+1e-30)+10*np.log10(4*np.pi); levels[way] = level; d = (level-ref)[sure]
        print(f'{tree.rsplit("/", 1)[-1]}, {ghz:g} GHz, {kind:9s} {way:22s}: {np.mean(np.abs(d) <= 3):4.0%} of {sure.sum()} looks within 3 dB, median {np.median(np.abs(d)):.1f}, 90% within {np.quantile(np.abs(d), .9):.1f} dB; {np.sum(d < -3)} too low, {np.sum(d > 3)} too high', flush=True)
    got[kind] = ref, sure, levels
for a in kinds:
    for b in kinds[kinds.index(a)+1:]:
        both = got[a][1] & got[b][1]; true = (got[b][0]-got[a][0])[both]; big = np.abs(true) > 3
        print(f'   {a} -> {b}: {big.sum()} of {both.sum()} looks change by more than 3 dB; the other way: '+', '.join(f'{way} {np.sum((got[b][2][way]-got[a][2][way])[both][big]*true[big] < 0)}' for way in got[a][2]))
