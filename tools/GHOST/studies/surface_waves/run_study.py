"""Run the GHOST surface-wave examples from a source checkout."""

import argparse
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=('all', 'traveling', 'creeping'), default='all',
                        help='The creeping case also runs the GHOST cylinder comparison.')
    parser.add_argument('--out', type=Path, help='New output directory. Defaults to a dated directory in the current folder.')
    args = parser.parse_args()

    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = (args.out or Path(f'surface-waves-{stamp}')).resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(f'Output already exists: {out}. Choose a new directory.')
    print(f'Writing to {out}', flush=True)

    if args.case in ('all', 'traveling'):
        from traveling_wave import run
        print('Evaluating the guided traveling wave in a straight slab.', flush=True)
        run(out)
    if args.case in ('all', 'creeping'):
        from creeping_wave import run as trace_cylinder
        from cylinder_cases import run as solve_cylinders
        print('Evaluating the exterior field along the cylinder.', flush=True)
        trace_cylinder(out)
        print('Checking GHOST backscatter against the circular-cylinder series.', flush=True)
        solve_cylinders(out)
    print(f'Study complete. Results are in {out}', flush=True)


if __name__ == '__main__':
    main()
