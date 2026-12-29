"""Round bodies as they are usually solved, to compare two versions of GHOST.
ghost_usual_bodies.py x run OUT.npz [NAME...]   |   ghost_usual_bodies.py x compare OLD.npz NEW.npz"""
from ghost_borkit import *
import sys
LAM = C0 / 1e9; ANGLES = np.arange(0., 180.01, 5.)
ogive = [(.35 * (1 - (z / .65) ** 2), z) for z in np.linspace(.65, -.65, 25)]
SHAPES = dict(cone=[(0, .6), (.35, -.6), (0, -.6)], doublecone=[(0, .7), (.35, 0), (0, -.7)], cylinder=[(0, .5), (.35, .5), (.35, -.5), (0, -.5)], ogive=ogive,
              needle=[(0, 1.), (.12, -1.), (0, -1.)], sphere=[(.4 * math.sin(t), .4 * math.cos(t)) for t in np.linspace(0, math.pi, 49)], rocket=[(0, 1.3), (.2, .6), (.2, -1.2), (0, -1.2)])
def grown(shape, d):
    """The same body, d wavelengths bigger along its normals (a coating); ends stay on the axis."""
    p = np.asarray(SHAPES[shape], float); t = np.diff(p, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.column_stack((-t[:, 1], t[:, 0])); n *= np.sign((n * (p[:-1] + p[1:]) / 2).sum(1))[:, None]; out = []
    for i, q in enumerate(p):
        a, b = (n[i - 1] if i else None), (n[i] if i < len(n) else None)
        if a is None: out.append((0., q[1] + d / b[1]))
        elif b is None: out.append((0., q[1] + d / a[1]))
        else: m = (a + b) / (1 + a @ b); out.append(tuple(q + d * m))
    return out
def body(kind, shape):
    pts = np.asarray(SHAPES[shape], float) * LAM
    if kind.startswith('metal'): return snapshot([(f'2 {-int(kind[5:] or 0)} 0 0 0', pts, False)])      # metal40 = 40 panels per wavelength
    if kind.startswith('ohm'): z = complex(kind[3:]); return snapshot([('2 0 1 0 0', pts, False)], f'1 constant {z.real} {z.imag} 0 0')
    if kind.startswith('coat'): e, u = kind[4:].split('/'); e, u = complex(e), complex(u); return snapshot([('3 0 0 1 0', np.asarray(grown(shape, .04)) * LAM, False), ('4 0 0 1 0', pts, False)], '', f'1 {e.real} {e.imag} {u.real} {u.imag}')
    e, u = kind[3:].split('/'); e, u = complex(e), complex(u); return snapshot([('3 0 0 1 0', pts, False)], '', f'1 {e.real} {e.imag} {u.real} {u.imag}')
CASES = [(k, s) for s in ('cone', 'doublecone', 'cylinder', 'ogive', 'needle', 'sphere', 'rocket') for k in ('metal', 'ohm200', 'ohm20-60j', 'coat4-0.4j/1', 'coat2-0.1j/1.5-0.5j', 'eps1.2/1', 'eps2.5/1', 'eps4-0.2j/1', 'eps9/1', 'eps2/2')]
if sys.argv[2] == 'run':
    out = {}; want = sys.argv[4:]; CASES += [(w.split()[1], w.split()[0]) for w in want if ' ' in w and (w.split()[1], w.split()[0]) not in CASES]
    for kind, shape in CASES:
        name = f'{shape} {kind}'
        if want and not any(w in name for w in want): continue
        for mode in ('checked', 'plain'):
            try: r = bor(body(kind, shape), 1., ANGLES, certified=mode == 'checked')
            except Exception as exc: print(name, mode, 'refused:', type(exc).__name__, str(exc)[:130], flush=True); continue
            out[f'{name}|{mode}'] = np.stack([r['VV'], r['HH']]); out[f'{name}|{mode}|s'] = r['seconds']; print(name, mode, f'peak {dbsm(np.abs(out[f"{name}|{mode}"]).max()):.1f} dBsm, {r["seconds"]:.1f} s', flush=True)
        np.savez(sys.argv[3], **out)
else:
    a, b = (np.load(p) for p in sys.argv[3:5]); keys = sorted({k for k in (*a.files, *b.files) if not k.endswith('|s')})
    for k in keys:
        if k not in a.files or k not in b.files: print(f'{k:44s} only in the {"new" if k in b.files else "old"} one'); continue
        x, y = a[k], b[k]; peak = np.abs(x).max(1, keepdims=True); strong = np.abs(x) > peak * 10 ** -1.5; d = np.abs(20 * np.log10(np.abs(y) / np.abs(x)))
        print(f'{k:44s} largest change {100 * (np.abs(y - x) / peak).max():7.3f}% of the peak, {d[strong].max():6.3f} dB within 30 dB of it; {float(a[k + "|s"]):5.1f} s -> {float(b[k + "|s"]):5.1f} s')
    s = [(float(a[k + '|s']), float(b[k + '|s'])) for k in keys if k in a.files and k in b.files]; print('time together', *np.sum(s, axis=0).round(1))
