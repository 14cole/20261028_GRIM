"""Benchmark pinned external baseline. Requires GRIM checkout, git, psutil.

Fetch the two named blobs using git as described in METHOD.md. No baseline
code enters the new solver. Execute only if you trust the pinned commit.
"""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys
from time import perf_counter,process_time

import numpy as np
from .metrics import report, score
from orchestration.checks.full_wave import bodies

ROOT = Path(__file__).resolve().parents[3]
REV = '9f3ea0a0147df0587cea2e44eb8eae80a0510d09'
REVISED = 'e84b8b4638921963881225dba30fc8de76e9ad83'
SHARP = '852b41e3eb7cfc5d68d114abf6c00bdba8b81469'
sys.path[:0] = [str(ROOT), str(ROOT/'tools/GHOST')]


def load(revision=REV):
    roots = {REV:'baseline',REVISED:'revised',SHARP:'sharp'}
    if revision not in roots:
        raise ValueError('Choose a pinned comparison commit')
    folder = Path('scratch')/roots[revision]
    (folder/'native').mkdir(parents=True, exist_ok=True)
    name = 'full_wave.windows-amd64.dll' if sys.platform == 'win32' else 'full_wave.linux-x86_64.so'
    for file in ['full_wave.py', 'native/'+name]:
        blob = subprocess.check_output(['git', 'show', revision+':GRIM_Backend/po/calculation/'+file])
        (folder/file).write_bytes(blob)
    spec = importlib.util.spec_from_file_location('baseline', folder/'full_wave.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture(name, ghz):
    from GRIM_Backend.geometry.surface import read_surface_blocks
    if name == 'rocket':
        t = read_surface_blocks(str(ROOT/'GRIM_Backend/assembly/example/rocket.stl'))[0]
        return t*(.0254*100/60), np.arange(360.), np.zeros(360), None
    path = Path('scratch/fixtures')/name
    t = read_surface_blocks(str(path.with_suffix('.stl')))[0]
    with np.load(path.with_suffix('.npz')) as data:
        return t, data['az'], data['el'], data['field'][:, list(data['ghz']).index(ghz)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('ghz', type=float)
    p.add_argument('--factor', type=float, default=1.)
    p.add_argument('--plan', action='store_true')
    p.add_argument('--limit', type=float, default=11., help='GiB, allocation guard')
    p.add_argument('--record-guard',action='store_true',help='Report a memory refusal as a JSON plan')
    p.add_argument('--compare')
    p.add_argument('--save')
    version = p.add_mutually_exclusive_group()
    version.add_argument('--revised',action='store_true',help='Use the second pinned comparator')
    version.add_argument('--sharp',action='store_true',help='Use the third pinned comparator')
    args = p.parse_args()
    revision = SHARP if args.sharp else REVISED if args.revised else REV
    base = load(revision)
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    t, az, el, truth = fixture(args.name, args.ghz)
    r, _, _ = bodies.looks_of(az, el)
    start,work = perf_counter(),process_time()
    shape = MeshShape(t)
    skin = base.skin_of(shape)
    side = base.Size.of(shape).side(args.ghz)*args.factor
    mesh = base.even(skin, side)
    system = base.System(mesh, args.ghz, threads=4)
    gib = base._bytes(system.size, len(r))/2**30
    if args.plan or gib > args.limit:
        if args.record_guard:
            return report('plan',start,name=args.name,ghz=args.ghz,dof=int(system.size),
                          rev=revision,side=side,estimated_GiB=gib,over_limit=bool(gib>args.limit),
                          limit_GiB=args.limit,elapsed_cpu_s=process_time()-work)
        print(dict(case=args.name, ghz=args.ghz, dof=system.size, side=side, GiB=gib))
        if not args.plan:
            raise SystemExit('Baseline exceeds memory budget')
        return
    made = perf_counter()
    system.fill()
    filled = perf_counter()
    system.factor()
    factored = perf_counter()
    field = system.fields(r)
    done = perf_counter()
    if args.compare:
        truth = np.load(args.compare)[:, :2]
    scores = score(field[:, :2], truth) if truth is not None else {'truth': 'pending'}
    report('baseline', start, name=args.name, ghz=args.ghz, rev=revision, dof=system.size,
           factor=args.factor, side=side, mesh_s=made-start, fill_s=filled-made,
           elapsed_cpu_s=process_time()-work,limit_GiB=args.limit,estimated_GiB=gib,
           factor_s=factored-filled, fields_s=done-factored, **scores)
    if args.save:
        np.save(args.save, field)


if __name__ == '__main__':
    main()
