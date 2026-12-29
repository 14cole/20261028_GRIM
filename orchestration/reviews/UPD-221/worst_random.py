"""worst_random.py CHECKOUT SEED SECONDS [shared|layers]: does the search of the tolerances find the highest reflection, and never more than there is?

Random stacks of 1 to 5 parts (sheets, dielectric and magnetic layers, some with little loss), 1 to 20 GHz, 0 to 80 degrees, both polarizations.
The truth is not FREDDY's: a solver that sets up every interface condition at once, on a dense grid of the tolerances, climbed from its ten highest points down to 1/500 of a tolerance.
Printed: how far the fixed tolerance cases and the search stay below it, and how far any reported value is from the field of a stack inside the tolerances.
"""
import sys, time, itertools
tree, seed, seconds, kind = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), (sys.argv[4:] or ['shared'])[0]
sys.path.insert(0, tree + '/tools/FREDDY')
import numpy as np
from ibc.compute import ConstantMaterial, LoadedLayer, UncertaintyConfig, build_uncertainty_scales
from ibc.worst_case import Scattering, SharedBox, LayerBox, highest
EPS0, MU0 = 8.854187817e-12, 4e-7*np.pi; C0, ETA0 = 1/np.sqrt(EPS0*MU0), np.sqrt(MU0/EPS0)


def level(f_ghz, theta, pol, stack):
    """Reflection over metal in dB. ``stack`` from the radar's side: ('sheet', ohms) or ('slab', eps, mu, meters), each value a number or one per case."""
    n = max([np.size(v) for part in stack for v in part[1:]]); k0 = 2*np.pi*f_ghz*1e9/C0; s, c = np.sin(np.radians(theta)), np.cos(np.radians(theta))
    y0 = (c if pol == 'te' else 1/c)/ETA0; slabs, sheets = [], [np.zeros(n, complex)]
    for part in stack:
        if part[0] == 'sheet': sheets[-1] = sheets[-1] + 1/np.broadcast_to(part[1], n); continue
        eps, mu, d = (np.broadcast_to(np.asarray(v)+0j, n) for v in part[1:]); kz = k0*np.sqrt(eps*mu - s*s); kz = np.where(kz.imag > 0, -kz, kz)
        slabs.append((kz/(k0*mu*ETA0) if pol == 'te' else k0*eps/(kz*ETA0), np.exp(-1j*kz*d))); sheets.append(np.zeros(n, complex))
    m, v = np.zeros((n, 2*len(slabs)+1, 2*len(slabs)+1), complex), np.zeros((n, 2*len(slabs)+1), complex)
    # Unknowns: the reflected wave and two waves in each slab. Rows: E and H at each surface, and E = 0 on the metal.
    row = 0
    if not slabs: return 0*sheets[0].real       # sheets on metal
    y, q = slabs[0]; m[:, 0, 0], m[:, 0, 1], m[:, 0, 2], v[:, 0] = 1, -1, -q, -1; m[:, 1, 0], m[:, 1, 1], m[:, 1, 2], v[:, 1] = -y0-sheets[0], -y, y*q, -y0+sheets[0]; row = 2
    for j in range(1, len(slabs)):
        (y, q), (y2, q2), s2 = slabs[j-1], slabs[j], sheets[j]; a = 2*j-1
        m[:, row, a], m[:, row, a+1], m[:, row, a+2], m[:, row, a+3] = q, 1, -1, -q2
        m[:, row+1, a], m[:, row+1, a+1], m[:, row+1, a+2], m[:, row+1, a+3] = (y-s2)*q, -y-s2, -y2, y2*q2; row += 2
    y, q = slabs[-1]; m[:, row, -2], m[:, row, -1] = q, 1
    return 20*np.log10(np.maximum(np.abs(np.linalg.solve(m, v[..., None])[:, 0, 0]), 1e-15))


rng = np.random.default_rng(seed); end = time.time()+seconds; rows, wrong, worst = [], [], []
grid = np.array(list(itertools.product(np.linspace(-1, 1, 25), np.linspace(-1, 1, 9), np.linspace(-1, 1, 9))))
turns = np.array([t for t in itertools.product((-1, 0, 1), repeat=3) if any(t)], float)
while time.time() < end:
    f, theta, pol = float(rng.uniform(1, 20)), float(rng.choice([0, 0, 20, 45, 60, 80])), str(rng.choice(['te', 'tm'])); parts = []
    for _ in range(rng.integers(1, 6)):
        if rng.random() < .4: parts.append(('sheet', float(rng.uniform(50, 1500))))
        loss = 10**rng.uniform(-3, -.3); mu = 1. if rng.random() < .6 else complex(rng.uniform(1, 3), -rng.uniform(.01, 1.5)); parts.append(('slab', rng.uniform(1.05, 16)*(1-1j*loss), mu, rng.uniform(.0005, .009)))
    layers = [LoadedLayer(0., False, 0., None, None, True, p[1]) if p[0] == 'sheet' else LoadedLayer(p[3], False, 0., ConstantMaterial(complex(p[1]), complex(p[2])), None) for p in parts]
    if kind == 'shared':
        half = np.array([rng.choice([2, 5, 10]), rng.choice([0, 3, 5, 10]), rng.choice([0, 3, 5])])/100.; size = 3; far, dirs = grid, turns
        def stack(x):
            t, e, m = (1 + x*half).T; return [p if p[0] == 'sheet' else ('slab', p[1]*e, p[2]*m, p[3]*t) for p in parts]
        config = UncertaintyConfig(True, *(100*half)); box = SharedBox([f], layers, config); fixed = box.positions(np.array(build_uncertainty_scales(config))); full = np.zeros((len(fixed), 3)); full[:, box.active] = fixed; lift = lambda x: np.stack([x[:, list(box.active).index(k)] if k in box.active else 0*x[:, 0] for k in range(3)], 1) if len(box.active) else np.zeros((len(x), 3))
        starts = box.starts
    else:
        from ibc.compute import LayerConfig
        from ibc.robust_design import bound_scenarios, load_design
        from ibc.tolerance_analysis import PreparedStudy, parameters_from_layers
        INCH = .0254; specs, widths = [], []
        for p in parts:
            if p[0] == 'sheet': bounds = dict(sheet_resistance=float(rng.choice([5, 10]))); specs.append(LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=p[1], tolerances={k: {'bound': b} for k, b in bounds.items()}))
            else:
                e, m = complex(p[1]), complex(p[2]); bounds = dict(thickness=float(rng.choice([3, 5, 10])), eps_real=5., eps_imag=10.); specs.append(LayerConfig(p[3]/INCH, False, '', '', 0., material_source='constant', constant_eps_real=e.real, constant_eps_imag=e.imag, constant_mu_real=m.real, constant_mu_imag=m.imag, tolerances={k: {'bound': b} for k, b in bounds.items()}))
            widths.append(bounds)
        params = parameters_from_layers(specs); size = len(params); study = PreparedStudy(load_design(specs), [f], [theta], (pol,), params); fixed = full = bound_scenarios(64, size, 12345); box = LayerBox(study, fixed); starts = box.starts; lift = lambda x: x
        order = [(q.layer, q.key) for q in params]
        def stack(x):
            out = []
            for i, (p, w) in enumerate(zip(parts, widths)):
                d = {k: x[:, order.index((i, k))]*b/100 for k, b in w.items()}
                if p[0] == 'sheet': out.append(('sheet', p[1]*(1+d['sheet_resistance'])))
                else: e = complex(p[1]); out.append(('slab', e.real*(1+d['eps_real'])+1j*(e.imag+abs(e.imag)*d['eps_imag']), p[2], p[3]*(1+d['thickness'])))
            return out
        far = np.vstack([rng.uniform(-1, 1, (3000, size)), rng.choice([-1., 1.], (1500, size)), np.zeros((1, size)), full]); dirs = np.vstack([np.eye(size), -np.eye(size), rng.choice([-1., 0., 1.], (24, size))])
    evaluate = Scattering([f], [theta], pol, box); (found,), (place,) = highest(evaluate, [0], starts)
    of_fixed = level(f, theta, pol, stack(full)); of_far = level(f, theta, pol, stack(far)); top = -np.inf
    for i in np.argsort(-of_far)[:10]:
        x, value, step = far[i], of_far[i], .25
        while step > .002:
            near = np.clip(x + step*dirs, -1, 1); got = level(f, theta, pol, stack(near)); k = got.argmax()
            if got[k] > value + 1e-10: x, value = near[k], got[k]
            else: step /= 2
        top = max(top, value)
    mine = float(level(f, theta, pol, stack(lift(place[None])))[0]); inside = np.all(np.abs(place) <= 1+1e-12)
    wrong.append(abs(mine-found)); top = max(top, mine); rows.append((top-of_fixed.max(), top-found))
    if top-found > .3 or not inside or abs(mine-found) > 1e-6: worst.append((top-found, f'{f:.2f} GHz {theta:g} deg {pol}, true {top:.2f}, fixed cases {of_fixed.max():.2f}, search {found:.2f} dB, my value there {mine:.2f}, {size} tolerances: ' + ' '.join(f'{p[1]:.0f}ohm' if p[0] == 'sheet' else f'({p[1]:.3g} mu {p[2]:.3g} {1e3*p[3]:.2f}mm)' for p in parts)))
rows = np.array(rows)
for text in sorted(worst, reverse=True)[:8]: print('  ', text[1])
for k, name in enumerate(('fixed cases', 'search')): x = rows[:, k]; print(f'=== {kind}, seed {seed}, {len(rows)} stacks, {name:11s}: below the truth by at most {x.max():.2f} dB, more than 0.1 dB in {np.mean(x > .1):.1%}, 0.3 dB in {np.mean(x > .3):.1%}, 1 dB in {np.mean(x > 1):.1%}')
print(f'=== reported value less the field there: at most {max(wrong):.1e} dB')
