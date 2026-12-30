"""joined_parts.py CHECKOUT SEED SECONDS: files joined from two to four parts, each with its own azimuths, frequency step and band, with samples or whole blocks missing. The steps and weights of every look must be those of the same file without anything missing.
Wrong: a look whose coarsest step in azimuth or frequency is off by more than a quarter, or a sample whose weight is."""
import collections, sys, time, warnings
warnings.simplefilter('ignore'); sys.dont_write_bytecode = True; tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [tree]
import numpy as np
from GRIM_Backend.isar.support import look_steps, spacing_weights
rng = np.random.default_rng(seed); end = time.time()+seconds; tally = {}; shown = []; longest = 0.
def table(a, f, m): w = spacing_weights(a, f, m); return np.asarray(w(np.arange(len(a))), float)
while time.time() < end:
    da, df, nf = float(rng.choice([.1, .25, .5])), float(rng.choice([.01, .02])), int(rng.integers(60, 260)); parts = []; at = 0
    for _ in range(int(rng.integers(2, 5))):
        m = int(rng.choice([1, 1, 2, 3, 4, 5])); lo, hi = [(0, nf), (0, nf), (0, nf//2), (nf//2, nf), (nf//4, 3*nf//4)][int(rng.integers(5))]; n = int(rng.integers(12, 150)); step = int(rng.choice([1, 1, 2, 3])); parts.append((at, n, step, m, lo, hi)); at += n*step+int(rng.choice([0, 1, 7]))
    way = str(rng.choice(['one after the other', 'same sector'])); rows = {}
    for number, (at, n, step, m, lo, hi) in enumerate(parts):
        for k in range(n): rows.setdefault((at if way[0] == 'o' else 0)*3+3*k*step+(0 if way[0] == 'o' else number % 3), set()).update(range(lo, hi, m))
    turn = np.array(sorted(rows)); full = np.zeros((len(turn), nf), bool)
    for i, t in enumerate(turn): full[i, list(rows[t])] = True
    some = full.any(0); full = full[:, some]; f = (8+df*np.arange(nf)[some])*1e9; a = turn*da/3; lost = str(rng.choice(['nothing', '0.2%', '1%', '3%', '5%', '10%', 'a block', 'blocks and 1%'])); have = full.copy()
    if '%' in lost: have &= rng.random(full.shape) >= float(lost.replace('blocks and ', '')[:-1])/100
    if 'block' in lost:
        for _ in range(1 if lost == 'a block' else 3): i, j = int(rng.integers(len(a))), int(rng.integers(len(f))); have[i:i+int(rng.integers(3, max(4, len(a)//8))), j:j+int(rng.integers(3, max(4, len(f)//6)))] = False
    keep, cols = have.any(1), have.any(0)
    if keep.sum() < 10 or cols.sum() < 10: continue
    true, wtrue = look_steps(a, f, full)[1], table(a, f, full); begun = time.time()
    now, wnow = look_steps(a[keep], f[cols], have[np.ix_(keep, cols)])[1], table(a[keep], f[cols], have[np.ix_(keep, cols)]); longest = max(longest, time.time()-begun)
    ratio = now/true[:, keep]; off = ((ratio > 1.25) | (ratio < .8)); inside = have[np.ix_(keep, cols)]; w = (wnow/wtrue[np.ix_(keep, cols)]); w = w/np.median(w[inside]); woff = ((w > 1.25) | (w < .8))[inside]
    row = tally.setdefault((way, lost), []); row.append((off.any(0).mean(), woff.mean()))
    if max(row[-1]) > .02 and len(shown) < 6 and lost in ('0.2%', '1%', '3%', 'a block'): shown.append(f'   {way}, {lost}: {off[0].mean():.0%} of looks wrong in azimuth step, {off[1].mean():.0%} in frequency step, {woff.mean():.0%} of weights; {len(a)} looks, {len(f)} frequencies, parts (at, looks, step, every, band) {parts}')
print(tree.rsplit('/', 1)[-1], 'seed', seed, f'longest {longest:.2f} s')
for (way, lost), rows in sorted(tally.items(), key=lambda x: (x[0][0], ['nothing', '0.2%', '1%', '3%', '5%', '10%', 'a block', 'blocks and 1%'].index(x[0][1]))):
    r = np.array(rows); print(f'  {way:20s} missing {lost:14s} {len(r):4d} files: more than 2% of the looks with a wrong step in {(r[:, 0] > .02).sum():3d}, more than 2% of the weights wrong in {(r[:, 1] > .02).sum():3d}; on average {r[:, 0].mean():.1%} and {r[:, 1].mean():.1%}')
print('\n'.join(shown))
