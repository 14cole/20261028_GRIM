"""How long the tab needs to read large placement files: it now looks for the mirror image of every point and line.

    large_files.py CHECKOUT [LIMIT IN SECONDS]

Files of one long line, many short lines and many points. A minute at most for a file; what takes longer is stopped and said.
"""
import multiprocessing
import sys
import tempfile
import time
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

POINTS = 'placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z'
LINES = 'line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,n1x,n1y,n1z,n2x,n2y,n2z'


def write(path, header, rows):
    path.write_text('\n'.join([header, *(','.join(map(str, row)) for row in rows)]) + '\n')


def files(folder, name):
    kind, count = name
    rng = np.random.default_rng(count)
    if kind == 'points':
        at = rng.uniform(.1, 5., (count, 3))
        write(folder / 'p.csv', POINTS, [[f'p{i}', 'cavity', *a, 0, 0, 1, 0, 1, 0] for i, a in enumerate(at)])
        return dict(point_locations_csv=folder / 'p.csv')
    if kind == 'one line':                                      # a digitized seam along the vehicle
        y = np.linspace(-5, 5, count + 1)
        at = np.stack([1. + .3 * np.sin(y), y, .2 * np.cos(y)], 1)
        rows = [['seam 1', 'seam', i + 1, *a, *b, 0, 0, 1, 0, 0, 1] for i, (a, b) in enumerate(zip(at, at[1:]))]
    elif kind == 'a hatch':                                     # a round hatch on the center line, digitized
        turn = np.linspace(.1, .1 + 2 * np.pi, count + 1)
        at = np.stack([.4 * np.sin(turn), .6 * np.cos(turn), 0 * turn], 1)
        rows = [['hatch', 'seam', i + 1, *a, *b, 0, 0, 1, 0, 0, 1] for i, (a, b) in enumerate(zip(at, at[1:]))]
    elif kind == 'both sides':                                  # the same seam left and right, digitized one by one
        rows = []
        for side in (1, -1):
            y = np.linspace(-5, 5, count // 2 + (1 if side > 0 else 4))
            at = np.stack([side * (1. + .3 * np.sin(y)), y, .2 * np.cos(y)], 1)
            rows += [[f'seam {side}', 'seam', i + 1, *a, *b, 0, 0, 1, 0, 0, 1] for i, (a, b) in enumerate(zip(at, at[1:]))]
    else:                                                       # rows of rivets or panel gaps, ten segments each
        rows = []
        for line in range(count // 10):
            y = np.linspace(0, .5, 11) + rng.uniform(-5, 5)
            x, z = rng.uniform(.1, 2.), rng.uniform(-.5, .5)
            rows += [[f'l{line}', 'seam', i + 1, x, a, z, x, b, z, 0, 0, 1, 0, 0, 1] for i, (a, b) in enumerate(zip(y, y[1:]))]
    write(folder / 'l.csv', LINES, rows)
    return dict(line_locations_csv=folder / 'l.csv')


def read(name, out):
    from ghost_backend.assembly import workflow
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        chosen = files(Path(folder), name)
        started = time.perf_counter()
        workflow.discover_feature_dataset_ids(**chosen)
        out.put(time.perf_counter() - started)


if __name__ == '__main__':
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 40.
    for name in (('points', 2000), ('points', 20000), ('one line', 8000), ('short lines', 20000), ('a hatch', 500), ('a hatch', 2000), ('a hatch', 8000), ('both sides', 2000), ('both sides', 8000)):
        out = multiprocessing.Queue()
        job = multiprocessing.Process(target=read, args=(name, out))
        job.start()
        job.join(limit)
        if job.is_alive():
            job.terminate()
            print(f'{name[0]:12s} {name[1]:6d} rows: stopped after {limit:.0f} s', flush=True)
        else:
            print(f'{name[0]:12s} {name[1]:6d} rows: {out.get():6.2f} s', flush=True)
