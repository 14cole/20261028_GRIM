"""Run one reference experiment in a fresh process to isolate peak RSS."""
import argparse
from time import perf_counter
import numpy as np
from . import reference
from .metrics import report, score
from orchestration.checks.full_wave import bodies


def main():
    p = argparse.ArgumentParser()
    p.add_argument('level', type=int)
    p.add_argument('order', type=int)
    p.add_argument('--ghz', type=float, default=.5)
    p.add_argument('--save')
    args = p.parse_args()
    t = bodies.ball_mesh(.1, args.level)
    r, v, h = bodies.looks_of(np.arange(0., 360., 10.), np.zeros(36))
    exact = bodies.ball_field(.1, args.ghz)
    when = perf_counter()
    field = reference.fields(t, args.ghz, np.vstack((r, r)), np.vstack((v, h)), order=args.order)
    report('reference', when, level=args.level, order=args.order, ghz=args.ghz,
           dof=3*len(t)//2, **score(field, exact))
    if args.save:
        np.save(args.save, field)


if __name__ == '__main__':
    main()
