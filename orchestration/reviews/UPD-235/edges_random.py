"""edges_random.py CHECKOUT SEED SECONDS [coated] [trial] [GHZ=1.5]: the edges that count at that frequency (length times share, by height, radius and faces) of the random rockets of rings_and_coatings.py, as one solid and as an assembly. Faster than the levels.
Printed: every rocket in which an edge of more than 5% of its rim is there in one and not in the other. THIN: with a wall of a ring below 0.03% of the length."""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); ghz = float(([x[4:] for x in sys.argv if x.startswith('GHZ=')] or ['1.5'])[0])
D = pathlib.Path(__file__).parent; sys.path.insert(0, str(D)); src = (D/'rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; exec(src)
end = time.time()+seconds; k, wrong, thin, thinwrong = 0, 0, 0, 0; said = []
while time.time() < end:
    one, many, text = design(np.random.default_rng([seed, k])); got = []
    for t, c in (one, many):
        b = MeshBody(MeshShape(t, skin=c) if coated else MeshShape(t), bounces=1); e = b.edges_at(np.array([ghz])); s = (e.share @ e.rungs)[:, 0]; out = {}
        for i in np.flatnonzero(s > 1e-3):
            rad = np.hypot(*e.middle[i, :2]); w = np.r_[e.middle[i, :2]/max(rad, 1e-12), 0.]; n = sorted((round(float(x@w)), round(float(x[2]))) for x in e.faces[i])
            if abs(np.degrees(e.angle[i])-180) > 60 and e.length[i] < .2*rad*2*np.pi/len(c)**.5*0+1e-3: continue
            q = (float(e.middle[i, 2]), float(rad), str(n)); hit = next((p for p in out if abs(p[0]-q[0]) < 2e-3 and abs(p[1]-q[1]) < 3e-3 and p[2] == q[2]), q); out[hit] = out.get(hit, 0.)+s[i]*e.length[i]
        got.append(out)
    bad = []
    for x, y, sign in ((got[0], got[1], 1), (got[1], got[0], -1)):
        for p, v in x.items():
            u = sum(v2 for p2, v2 in y.items() if abs(p[0]-p2[0]) < 2e-3 and abs(p[1]-p2[1]) < 3e-3 and p2[2] == p[2]); rim = 2*np.pi*p[1]
            if v-u > .05*rim: bad.append(f'{p[0]*1e3:.0f}/{p[1]*1e3:.0f} {p[2]} {(v if sign > 0 else u)/rim:.2f}->{(u if sign > 0 else v)/rim:.2f}')
    is_thin = 'THIN' in text; thin += is_thin; wrong += bool(bad) and not is_thin; thinwrong += bool(bad) and is_thin
    if bad: said.append(f'    {k}: {"; ".join(sorted(set(bad)))} | {text}')
    k += 1
print(f'{tree.rsplit("/", 1)[-1]}, seed {seed}{", trial" if "trial" in sys.argv else ""}{", coated" if coated else ""}, {ghz:g} GHz: {k} rockets, {thin} of them THIN; other edges than the one solid in {wrong} of {k-thin}, and in {thinwrong} of {thin} THIN'); print('\n'.join(said))
