"""one random case in detail: SEED CASE -- Include per part for the case itself, and for even sweeps with the coarsest steps."""
import sys
from pathlib import Path
whole = Path('/home/user/20261028_GRIM/orchestration/cross_review/results/second_round/scripts/isar_steps_random.py').read_text(encoding='utf-8')
head = whole.split("seed, seconds, only =")[0].replace("Path(__file__)", "Path('/home/user/20261028_GRIM/orchestration/cross_review/results/second_round/scripts/isar_steps_random.py')").replace("__import__('pathlib').Path", "__import__('pathlib').Path")
exec(head)
body = whole.split("while time.time() < end")[1].split("\n", 1)[1].split("    where = f'case")[0]
partsdef = "def parts" + whole.split("def parts")[1].split("while time.time()")[0]
exec(partsdef)
for token in sys.argv[1:]:
    seed, want = (int(v) for v in token.split(':'))
    code = "for number in range(want, want+1):\n" + body.replace("    number += 1; r =", "    r =") + "    CASE = (az, own, f, fown, F, pts, q, start, look, rel, box, across, along, steps, fsteps)\n"
    exec(code); az, own, f, fown, F, pts, q, start, look, rel, box, across, along, steps, fsteps = CASE
    print(f'case {token}: box {box:.2f} m, area {across:.2f} x {along:.2f} m, places {np.round(q, 2).tolist()}, levels {[round(t[2], 1) for t in pts]}')
    print('  az parts', [(round(float(np.median(np.diff(az[own == i]))), 3), int((own == i).sum())) for i in range(own.max()+1)], 'f parts', [(round(float(np.median(np.diff(f[fown == i]))*1e3), 1), int((fown == i).sum())) for i in range(fown.max()+1)])
    def cut(name, rel, f, own):
        F = [field_canon([t], rel, f) for t in pts]; stored = 90 + rel; d = grid(stored, 0., f, sum(F))
        img, band = mask_image(d, aperture_mode='coherent'); x, y = pts[0][:2]
        con = band['image_contract']; best = min(((abs((peak(band, X, Y, .35*box)[0] if np.isfinite(peak(band, X, Y, .35*box)[0]) else 99.) - pts[0][2]), X, Y) for X, Y in ((x, y), (np.cos(np.pi/2)*x + y, -x), (-y, x))), key=lambda v: v[0]); _, X, Y = best
        poly = [(X-box, Y-box), (X+box, Y-box), (X+box, Y+box), (X-box, Y+box)]; inc = np.asarray(finish_cut(img, poly, include=True, name='c')[1].rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); out = []
        for i in range(own.max()+1):
            k = (own == i); k[:2] = k[-2:] = False
            if k.sum() < 3: continue
            a, b = F[0][k][:, 2:-2], inc[k][:, 2:-2]; c = np.vdot(a, b)/np.vdot(a, a); out.append(f'{20*np.log10(abs(c)):+.1f} dB (error {20*np.log10(np.linalg.norm(b-a)/np.linalg.norm(a)):.0f})')
        print(f'  {name:42s}', ' | '.join(out), flush=True)
    cut('as it is', rel, f, own)
    ca, cf = max(np.median(np.diff(az[own == i])) for i in range(own.max()+1)), max(np.median(np.diff(f[fown == i])) for i in range(fown.max()+1))
    ea, ef = np.arange(rel[0], rel[-1]+1e-9, ca), np.arange(f[0], f[-1]+1e-9, cf); eo = own[np.minimum(np.searchsorted(rel, ea), len(rel)-1)]
    cut('even in both, the coarsest steps', ea, ef, eo); cut('azimuth as it is, even frequencies', rel, ef, own); cut('even azimuths, frequencies as they are', ea, f, eo)
