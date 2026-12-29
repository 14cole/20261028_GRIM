"""Noise-free magnetic samples with one Lorentz line, round numbers: branch right or wrong, note or none. Written to a file for comparison."""
import sys, os, pickle, itertools
import numpy as np
from freddy_slab import slab
from ibc.s_parameters import extract, SParameters, SampleSetup
out = {}
for (lo, hi, fc), e, dm, f0, gam, d in itertools.product(((12.4, 18., 9.488), (8.2, 12.4, 6.557), (2., 18., 0.)), (4., 6., 8.5, 12.), (1., 2., 3.), (8., 10., 12., 14.), (2., 4., 8.), (.003, .005, .008)):
    q = np.linspace(lo, hi, 101); eps = np.full(101, e*(1-.002j)); mu = 1+dm*f0**2/(f0**2-q**2+1j*gam*q)
    s11, s21 = slab(q, eps, mu, d, fc) if fc else slab(q, eps, mu, d)
    if abs(s21).min() < 3e-3: continue
    try: x = extract(SParameters(q, s11, s21), SampleSetup(d, cutoff_ghz=fc, s_error=1e-4) if fc else SampleSetup(d, s_error=1e-4))
    except ValueError as err: out[(lo, hi, fc, e, dm, f0, gam, d)] = ('refused', str(err)[:60]); continue
    bad = np.median(abs(x.eps*x.mu-eps*mu)/abs(eps*mu)) > .1; note = any('ncertain' in t for t in x.notes); anynote = tuple(t[:90] for t in x.notes)
    out[(lo, hi, fc, e, dm, f0, gam, d)] = ('wrong' if bad else 'right', note, x.branch, complex(eps[50]), complex(mu[50]), complex(x.eps[50]), complex(x.mu[50]), anynote, float(abs(s21).min()))
name = 't18_old.pkl' if os.environ.get('OLD') else 't18_new.pkl'; pickle.dump(out, open(name, 'wb')); print(name, len(out), 'wrong', sum(v[0] == 'wrong' for v in out.values()), 'wrong with no note at all', sum(v[0] == 'wrong' and not v[7] for v in out.values()))
if name == 't18_old.pkl':
    new = pickle.load(open('t18_new.pkl', 'rb')); worse = [k for k in out if out[k][0] == 'right' and new[k][0] == 'wrong']; better = [k for k in out if out[k][0] == 'wrong' and new[k][0] == 'right']
    print('right this morning, wrong now', len(worse), ', of these with no note at all now', sum(not new[k][7] for k in worse), '| wrong this morning, right now', len(better))
    for k in sorted(worse, key=lambda k: (bool(new[k][7]), -new[k][8]))[:5]: print('  ', k, '\n      exact', out[k][3:5], '\n      now', new[k][5:8], 'branch', new[k][2], '\n      this morning', out[k][5:8], 'branch', out[k][2])
