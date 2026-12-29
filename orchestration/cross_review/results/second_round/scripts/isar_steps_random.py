"""Random sweeps with parts of different step sizes: Mask Cut and ISAR against the exact field of each target. isar_steps_random.py SEED SECONDS [N for one case]
Azimuth: 1 to 4 parts with steps of 0.1 to 1 degree, through 0/360 or not, some with jitter, single missing looks or a second pass with an offset; frequency: 1 to 3 parts.
Three targets inside the area that the coarsest steps support. Reported: Include and Exclude of one target in every part of the sweep, and the image's level at each target and elsewhere."""
import sys, time, warnings; warnings.simplefilter('ignore')
src = open(__import__('pathlib').Path(__file__).with_name('isar_mask_base.py'), encoding='utf-8').read().split("f = np.arange(8, 12.0001, .04)")[0]
exec(src)
seed, seconds, only = int(sys.argv[1]), float(sys.argv[2]), (int(sys.argv[3]) if len(sys.argv) > 3 else None); end = time.time() + seconds; number = 0; worst = []; count = dict(cases=0, refused=0, panels=0, include=0, exclude=0, image=0, false=0)
def parts(r, steps, most, looks):
    """values, and the part each belongs to"""
    base, out, own, at = r.choice(steps), [0.], [0], 0.; n = r.integers(1, most + 1)
    for i in range(n):
        step = base / r.choice([1, 1, 2, 2.5, 3, 4, 5]); k = int(r.integers(6, looks))
        for _ in range(k): at += step; out.append(at); own.append(i)
    return np.array(out), np.array(own), base
while time.time() < end and (only is None or number <= only):
    number += 1; r = np.random.default_rng([seed, number])
    az, own, base = parts(r, [.25, .5, 1.], 4, 50); f, fown, fbase = parts(r, [.02, .04, .05], 3, 30); f = 9 + f
    if len(az) > 220 or az[-1] < 5 or az[-1] > 60 or f[-1] - 9 < .4 or f[-1] > 11 or len(f) > 90: continue
    kind = ''
    steps = np.diff(az); fsteps = np.diff(f)
    if r.random() < .25: z = r.uniform(.05, .2); local = np.minimum(np.r_[steps[0], steps], np.r_[steps, steps[-1]]); az = az + r.uniform(-z, z, len(az))*local; kind += f' jitter {z:.2f}'
    if r.random() < .25 and len(az) > 30: keep = np.ones(len(az), bool); keep[r.choice(np.arange(3, len(az)-3), max(1, len(az)//40), replace=False)] = False; az, own = az[keep], own[keep]; kind += f' {np.sum(~keep)} looks missing'
    if r.random() < .15 and own.max() == 0: off = r.uniform(.03, .45); two = az + off*steps.mean(); az, own = np.r_[az, two], np.r_[own, own]; o = np.argsort(az); az, own = az[o], own[o]; kind += f' second pass {off:.2f} of a step on'
    coarse_az, coarse_f = max(steps[max(0, i-1)] for i in range(1, len(steps)+1)), fsteps.max()
    across = C0/(4*f[-1]*1e9*np.radians(coarse_az)); along = C0/(4*coarse_f*1e9)
    span = np.radians(az[-1] - az[0]); thin = max(.6*C0/(2*9.5e9*span), .6*C0/(2*(f[-1]-9)*1e9)); box = min(max(2.6*thin, .12), .45*min(across, along)); room = .8*min(across, along) - box
    if room < 1.5*box: continue
    for _ in range(60):
        q = r.uniform(-room, room, (3, 2)); gap = min(np.hypot(*(q[i]-q[j])) for i in range(3) for j in range(i))
        if gap > 3.2*box and np.hypot(*q.T).max() < room: break
    else: continue
    start = r.choice([0., -az[-1]/2, r.uniform(0, 360), 360 - az[-1]/2]); look = az[0]/2 + az[-1]/2
    rel = az - look; pts = [(x, y, r.uniform(-12, 5), r.uniform(0, 6.28)) for x, y in q]
    # the field in the frame of the look at the middle, stored at the wanted azimuths
    F = [field_canon([t], rel, f) for t in pts]; stored = (start + az) % 360
    order = np.argsort(stored); d = grid(stored[order], 0., f, sum(F)[order])
    where = f'case {number}: az steps {[float(v) for v in sorted(set(np.round(steps, 3)))]} f steps {[float(v) for v in sorted(set(np.round(fsteps*1e3, 1)))]} MHz, {len(az)}x{len(f)}, span {az[-1]:.0f}, start {start:.0f}{kind}'
    try: img, band = mask_image(d, aperture_mode='coherent')
    except SystemExit as e: count['refused'] += 1; print('refused', where, str(e)[:110], flush=True); continue
    count['cases'] += 1
    con = band['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2])
    # the frame may be turned by the stored azimuths: find the turn from the strongest places instead of trusting it
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); turn = np.radians(start + look)
    best = None
    for name, t in dict(same=0., look=turn, back=-turn, center=np.radians(((start+look+180) % 360)-180)).items():
        c, s_ = np.cos(t), np.sin(t); place = [(c*x + s_*y, -s_*x + c*y) for x, y, *_ in pts]; lev = [peak(band, *p_, .35*box)[0] - t_[2] for p_, t_ in zip(place, pts)]; v = np.nanmax(np.abs(lev)) if np.isfinite(lev).all() else 99
        if best is None or v < best[0]: best = (v, place, lev, name)
    v, place, lev, name = best; bad_image = v > 1.5; count['image'] += bad_image
    m = np.array(band['magnitude'], float); XX, YY = np.meshgrid(X, Y, indexing='ij')
    for (x, y) in place: m[np.hypot(XX-x, YY-y) < 2.2*box] = np.nan
    false = 20*np.log10(np.nanmax(m)) - max(t[2] for t in pts) if np.isfinite(m).any() else -99.; count['false'] += false > -12
    A = 0; x, y = place[A]; poly = [(x-box, y-box), (x+box, y-box), (x+box, y+box), (x-box, y+box)]; text = []
    try: inc, exc = (np.asarray(finish_cut(img, poly, include=k, name='c')[1].rcs)[:, 0, :, 0]/np.sqrt(4*np.pi) for k in (True, False))
    except Exception as e: count['refused'] += 1; print('cut refused', where, f'{type(e).__name__}: {e}'[:120], flush=True); continue
    if len(inc) != len(az):
        count['panels'] += 1; worst.append((99., where + f' | SPLIT, first image has {len(inc)} looks; steps ' + ' '.join(f'{v:.3f}' for v in np.diff(az)))); continue
    inside = np.abs(rel) < .38*(az[-1] - az[0]);  # any cut loses level at the ends of a sweep, also with even steps
    back = np.argsort(order); inc, exc = inc[back], exc[back]; fi = np.abs(f - f.mean()) < .4*np.ptp(f); w = [0., -99.]
    for i in range(own.max() + 1):
        k = (own == i) & inside
        if k.sum() < 4: continue
        one, rest = F[A][k][:, fi], (sum(F) - F[A])[k][:, fi]; a = 20*np.log10(abs(np.vdot(one, inc[k][:, fi])/np.vdot(one, one))); b = 20*np.log10(np.linalg.norm(exc[k][:, fi] - rest)/np.linalg.norm(one)); w = [max(w[0], abs(a), key=abs), max(w[1], b)]; text.append(f'{a:+.1f}/{b:.0f}')
    count['include'] += abs(w[0]) > 1.; count['exclude'] += w[1] > -10
    if bad_image or false > -12 or abs(w[0]) > 1. or w[1] > -10 or only: worst.append((abs(w[0]), where + f' | targets {np.round(lev, 1)} ({name}), elsewhere {false:.0f} dB | Include, error of Exclude by part ' + ' '.join(text) + f' | box {box:.2f} m, area {across:.2f} x {along:.2f} m'))
print({k: int(v) for k, v in count.items()}, f'(include: more than 1 dB off, exclude: more than -10 dB of it left or lost of the others, image: a target more than 1.5 dB off, false: above -12 dB elsewhere)')
for _v, t in sorted(worst, key=lambda q: -q[0])[:int(__import__('os').environ.get('SHOW', 14))]: print('  ' + t[:700])
