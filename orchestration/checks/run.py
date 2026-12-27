#!/usr/bin/env python3
"""Run every test file and every probe against a checkout.

    python run.py CHECKOUT OUTPUT_FOLDER [--jobs 4] [--only NAME,...|K/N] [--repeat N] [--tests | --probes]

Each file runs in its own process, several at once. --only 2/3 runs the second of three shares of all files. Results go to
OUTPUT_FOLDER/tests/*.json and OUTPUT_FOLDER/probes/*.{json,npz}, and those of a second and later round to
OUTPUT_FOLDER/round2 and so on. A file that fails runs once more at the end, alone: some tests only fail beside
others, on a busy machine. The run still counts as failed then.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
CDB = pathlib.Path(r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe')
# Test folder -> folder its imports are relative to.
SUITES = {'GRIM_Backend/tests': '.', 'tools/GHOST/tests': 'tools/GHOST', 'tools/FREDDY/tests': 'tools/FREDDY'}
# Longest first keeps all processors busy to the end.
SLOW = ('test_twod_fmm', 'test_plot_window', 'test_isar_body_frame', 'test_assembly_grim', 'test_po_solver', 'test_assembly_mesh', 'test_twod_automatic_sheet_retry', 'test_twod_skeleton', 'test_twod_compression_experiments',
        'test_twod_sheet_dielectric', 'test_twod_sheet_pair', 'test_twod_compression',
        'test_assembly_features', 'test_twod_geometries', 'test_twod_sheet_refinement', 'test_twod_mirror')


def jobs_for(tree, out, args):
    jobs = []
    if not args.probes:
        taken = set()
        for folder, base in SUITES.items():
            for path in sorted((tree / folder).glob('test_*.py')):
                start = os.path.relpath(tree / folder, tree / base)
                # Two suites can have a file of the same name, and both can run at the same moment.
                target = out / 'tests' / (f'{path.stem}.json' if path.stem not in taken else f'{path.stem}-{pathlib.Path(base).name}.json')
                taken.add(path.stem)
                jobs.append((path.stem, [sys.executable, str(HERE / 'run_test_file.py'), start, path.name,
                                         str(target)], tree / base, target))
    if not args.tests:
        for path in sorted((HERE / 'probes').glob('probe_*.py')):
            name = path.stem.removeprefix('probe_')
            target = out / 'probes' / f'{name}.json'
            jobs.append((name, [sys.executable, str(path), str(tree), str(out / 'probes')], tree, target))
    jobs.sort(key=lambda j: SLOW.index(j[0]) if j[0] in SLOW else len(SLOW))
    share = re.fullmatch(r'(\d+)/(\d+)', args.only)
    if share:
        return jobs[int(share[1]) - 1::int(share[2])]
    return [j for j in jobs if not args.only or j[0] in args.only.split(',')]


def native_stacks(pid):
    """Where every thread of a hanging process stands, below Python too. Needs Windows' own debugger."""
    if not CDB.exists():
        return ''
    env = dict(os.environ, _NT_SYMBOL_PATH='srv*' + tempfile.gettempdir() + r'\symbols*https://msdl.microsoft.com/download/symbols')
    try:
        seen = subprocess.run([str(CDB), '-p', str(pid), '-c', '~*k 45;!locks;qd'], env=env, capture_output=True, timeout=240)
        return seen.stdout.decode('utf-8', 'replace')
    except subprocess.TimeoutExpired:
        return 'the debugger took too long'


def run(job, limit, one):
    name, command, cwd, target = job
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONDONTWRITEBYTECODE='1', PYTHONHASHSEED='0',
               OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', OMP_NUM_THREADS='1',
               PYTHONPATH=str(HERE), PYTHONIOENCODING='utf-8', TEST_LIMIT=str(one))
    start = time.time()
    with tempfile.TemporaryFile() as log:
        child = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            code, note = child.wait(limit), ''
        except subprocess.TimeoutExpired:
            note = f'\n{native_stacks(child.pid)}\nstopped after {limit} s'
            child.kill()
            child.wait()
            code = -1
        log.seek(0)
        text = log.read().decode('utf-8', 'replace') + note
    target.with_suffix('.log').write_text(text, encoding='utf-8')
    return name, code, time.time() - start, text, target


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('checkout', type=pathlib.Path)
    parser.add_argument('output', type=pathlib.Path)
    parser.add_argument('--jobs', type=int, default=os.cpu_count())
    parser.add_argument('--limit', type=int, default=1500, help='seconds for one file')
    parser.add_argument('--one', type=int, default=600, help='seconds for one test; a longer one ends its file and tells where it stands')
    parser.add_argument('--only', default='', help='names of files, or a share such as 2/3')
    parser.add_argument('--repeat', type=int, default=1, help='rounds, to catch a fault that comes and goes')
    parser.add_argument('--tests', action='store_true')
    parser.add_argument('--probes', action='store_true')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tree, out = args.checkout.resolve(), args.output.resolve()
    jobs = [job for n in range(args.repeat) for job in jobs_for(tree, out / f'round{n + 1}' if n else out, args)]
    start, bad, failed = time.time(), [], []
    if not jobs:
        raise SystemExit('nothing to run')
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for name, code, seconds, text, target in pool.map(lambda j: run(j, args.limit, args.one), jobs):
            state = 'ok' if code == 0 else f'FAILED ({code})'
            last = next((x for x in reversed(text.splitlines()) if x.strip()), '')
            print(f'{state:12s} {seconds:6.1f} s  {name}  {last[:110] if code else ""}', flush=True)
            if code or not target.exists():
                bad.append(name)
                failed.append((name, text))
    summary = {'files': len(jobs), 'failed': bad, 'seconds': round(time.time() - start, 1)}
    name = 'summary-tests.json' if args.tests else 'summary-probes.json' if args.probes else 'summary.json'
    (out / name).write_text(json.dumps(summary, indent=1), encoding='utf-8')
    # A remote run can only be read through its log, so the reasons belong there too.
    for name, text in failed:
        print(f'\n---- {name}\n' + '\n'.join(text.splitlines()[-300:]), flush=True)
    print(f"\n{len(jobs) - len(bad)}/{len(jobs)} files passed in {summary['seconds']} s", flush=True)
    if len(jobs) > len(set(bad)):
        for job in jobs_for(tree, out / 'alone', args):
            if job[0] in bad:
                name, code, seconds, text, target = run(job, args.limit, args.one)
                good = code == 0 and target.exists()
                print(f'{name}, alone: {"right" if good else "FAILED again"} after {seconds:.1f} s' + ('' if good else '\n' + '\n'.join(text.splitlines()[-300:])), flush=True)
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
