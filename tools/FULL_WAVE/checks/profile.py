"""Time the metal path from raw triangles through the complex output."""
import argparse
from time import perf_counter
import numpy as np

from .metrics import report, score
from .baseline import fixture
from fullwave.assembly import fluxes, waves, Operator
from fullwave.materials import C0
from fullwave.files import frame
from fullwave.symmetry import detect, symmetric_mesh, sectors, Symmetry, fold_looks
from fullwave.direct import solve_blocks, Stats, row_plan
from fullwave.solver import cost
from fullwave.topology import prepare_pec, orient, contacts, norm


def main():
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('ghz', type=float)
    p.add_argument('--spacing', type=float, default=.18)
    p.add_argument('--grading', type=float, default=.75)
    p.add_argument('--minimum', type=int, default=1400)
    p.add_argument('--share', type=float, default=.03)
    p.add_argument('--fit', action='store_true')
    p.add_argument('--high', action='store_true')
    p.add_argument('--no-symmetry', action='store_true')
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--save')
    p.add_argument('--plan', action='store_true')
    p.add_argument('--compare')
    args = p.parse_args()
    t, az, el, truth = fixture(args.name, args.ghz)
    comparison = 'exact' if args.name=='ball' else 'GHOST'
    if truth is None:
        comparison = 'baseline'
        truth = np.load(f'scratch/base-rocket-{args.ghz:g}.npy')[:, :2] if not args.plan else None
    if args.compare:
        comparison, truth = args.compare, np.load(args.compare)[:, :2]
    start = perf_counter()
    original = prepare_pec(t)
    s = detect(original) if not args.no_symmetry else Symmetry(np.zeros(3))
    area = norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])).sum()/2
    wave = C0/(args.ghz*1e9)
    h = min(args.spacing*wave, np.sqrt(3.45*area/args.minimum))
    k = 2*np.pi/wave
    m = symmetric_mesh(original, s, h, grading=args.grading, max_faces=max(50000,600000//s.order))
    if args.fit:
        from fullwave.remesh import fit_surface
        m = fit_surface(m, original, s, h)
    orient(m)
    if len(contacts(m)):
        raise ValueError('Meshing introduced an intersection')
    a, e = fluxes(m)
    blocks = sectors(m, s, a, e)
    n = a.shape[1]
    base = row_plan(blocks)[0]
    peak = max(len(q.rows) for q in blocks)
    r, pol = frame(az, el)
    r, pol, unfold = fold_looks(s, k, r, pol)
    need = cost(n, len(base), [len(q.rows) for q in blocks], len(r), args.threads, args.high)[0]/2**30
    if args.plan or need>12.:
        print(dict(name=args.name, ghz=args.ghz, dof=n, sector=s.order, GiB=need, h=h,
                   rows=len(base), blocks=[len(q.rows) for q in blocks]))
        return
    stats = Stats()
    stats.record('geometry', start)
    o = Operator(m, a, k, share=args.share, high=args.high)
    tic = perf_counter()
    b, w = waves(m, a, k, r, pol, share=args.share, threads=args.threads)
    stats.record('excitation', tic)
    out = solve_blocks(o, blocks, b, w, threads=args.threads, stats=stats)
    out = unfold(out)
    f = out[:, [0, 1, 0, 1], [0, 1, 1, 0]]
    report('metal', start, name=args.name, ghz=args.ghz, h=h, spacing=args.spacing, grading=args.grading,
           minimum=args.minimum, share=args.share, high=args.high, fit=args.fit, dof=n, sectors=s.order,
           rows=len(base), max_block=peak, comparison=comparison, stages=stats.seconds,
           residual=stats.residual, cross_asymmetry=float(abs(f[:, 2]-f[:, 3]).max()/abs(f).max()),
           **score(f[:, :2], truth))
    if args.save:
        np.save(args.save, f)


if __name__=='__main__':
    main()
