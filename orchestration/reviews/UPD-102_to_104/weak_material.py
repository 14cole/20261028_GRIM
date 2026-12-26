"""The numbers of the new sentence in NUMERICAL_METHODS.md: largest error of round bodies of a weak material. weak_material.py SHAPE EPS..."""
import os, sys, time
shape, es = sys.argv[1], [complex(a) for a in sys.argv[2:]]; sys.argv = sys.argv[:1]
exec(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', 'cross_review', 'scripts', 'ghost_floor.py')).read().split("db = lambda")[0])
p = [(round(a, 12), round(b, 12)) for a, b in SHAPES[shape]]
for e in es:
    # the geometry file takes real part, loss as a negative number
    text = lambda n: 'Title: test\n' + ''.join(f'Segment: edge{i}\nproperties: 3 -{n} 0 1 0\n' + ' '.join(map(str, (*a, *b))) + '\n' for i, (a, b) in enumerate(zip(p, p[1:]))) + f'IBCS_Resistances:\nDielectrics:\n1 {e.real} {e.imag} 1 0\n'
    def solve_with(n):
        q = solve(build_geometry_snapshot(*parse_geometry(text(n))), [6.], angles, geometry_units='meters', workers=1)
        return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in q['co_solved_samples'][k]] for k in ('VV', 'HH')]), q['metadata']['warnings']
    t0 = time.time(); ref, _ = solve_with(60); line = f'{shape}, eps {e}:'
    for n in (10, 14, 20, 30, 40):
        f, w = solve_with(n); line += f' {n} panels {100*abs(f-ref).max()/abs(ref).max():.0f} %{" WARNED" if w else ""}'
    print(line, f'[{time.time()-t0:.0f} s]', flush=True)
