"""Benchmark matrix: every case and backend in a fresh process, one at a time.

    python matrix.py --out results/matrix.jsonl --refs /tmp/refs \
        --cases airfoil:1 airfoil:3 --methods dense hmatrix skeleton --threads 4 [--repeat 2]

Results are appended; runs that the file already holds are skipped, so an
interrupted series continues. Fields are compared with the dense solution of the
same case, saved under ``--refs`` by the first dense run. Without one (too large
for dense LU) the H-matrix at its default 1e-12 is the reference. Run it on a
quiet machine: the load average at the start of each run is recorded.
``skeleton@1e-7`` is one solve at that tolerance, returned whatever its error
estimate. ``hmatrix-batch64`` is the default backend with 64 instead of 256 angles at a
time, as the skeleton solver takes at most 128. ``dense`` factors the whole
matrix, for an independent reference; ``dense-mirror`` is what the package does,
which splits symmetric scenes of 3,072 unknowns or more. ``+condition`` after any
of these requests a condition number, as the GUI does. ``+checked`` solves on a
series of meshes until the result has converged, as the GUI and the run scripts
do unless told otherwise, with their P2 and P3 elements, condition numbers and,
for ``dense``, the split of symmetric scenes.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
START = float(os.environ.get('GHOST_SKELETON_TOLERANCE', 1e-10))      # tolerance of the first attempt
LOOSENED = ['--batch', '64', '--plugin', str(HERE/'loosened.py')+':install']
for setting in ('tol=1e-8', 'leaf=64', 'rhs=1e-12', 'refine=1e-12', 'pre=1e-8', 'upgrade=1e-10'):
    LOOSENED += ['--param', setting]
SINGLE = ['--batch', '64', '--plugin', str(HERE/'tracks/single/plug.py')+':install']
METHODS = {                         # factorization, environment, harness options
    'dense': ('dense', {}, []),
    'dense-mirror': ('dense', {}, ['--mirror']),
    'hmatrix': ('compressed', {}, []),
    'hmatrix-batch64': ('compressed', {}, ['--batch', '64']),
    'hmatrix-loosened': ('compressed', {}, LOOSENED),
    'hmatrix-single': ('compressed', {}, SINGLE),
    'skeleton': ('compressed', {'GHOST_COMPRESSED_FORMAT': 'skeleton'}, []),
}


def method_of(label):
    for option in ('condition', 'checked'):
        if label.endswith('+'+option):
            method, environment, extra = method_of(label[:-len('+'+option)])
            return method, environment, extra+['--'+option]
    if '@' not in label:
        return METHODS[label]
    return 'compressed', {'GHOST_COMPRESSED_FORMAT': 'skeleton', 'GHOST_SKELETON_TOLERANCE': label.split('@')[1]}, [
        '--plugin', str(HERE/'tuned.py')+':install', '--param', 'accept=1']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True); p.add_argument('--refs', required=True)
    p.add_argument('--cases', nargs='+', required=True); p.add_argument('--methods', nargs='+', required=True)
    p.add_argument('--threads', type=int, default=4); p.add_argument('--degree', type=int, default=1)
    p.add_argument('--angles', type=int, default=361)
    p.add_argument('--repeat', type=int, default=1); p.add_argument('--timeout', type=float, default=3600)
    a = p.parse_args()
    out, refs = Path(a.out), Path(a.refs)
    out.parent.mkdir(parents=True, exist_ok=True); refs.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add((r['case'], r['label'], r['threads'], r['degree'], r['angles'], r['run'], r.get('start', 1e-10)))
    for run in range(a.repeat):
        for case in a.cases:
            for label in a.methods:
                if (case, label, a.threads, a.degree, a.angles, run, START) in done:
                    continue
                method, environment, extra = method_of(label)
                plain, checked = label.replace('+checked', ''), '+checked' in label
                stem = '%s.%s.%d' % (case.replace(':', '_'), 'checked' if checked else 'p%d' % a.degree, a.angles)
                dense, fine = refs/(stem+'.dense.npz'), refs/(stem+'.hmatrix.npz')
                report = refs/'last.json'
                report.unlink(missing_ok=True)
                command = [sys.executable, str(HERE/'harness.py'), case, method, '--threads', str(a.threads),
                           '--degree', str(a.degree), '--angles', str(a.angles), '--json', str(report), '--verbose', *extra]
                own = dense if plain == 'dense' else fine if plain == 'hmatrix' else None
                if own is not None and not own.exists():
                    command += ['--save', str(own)]
                reference = next((x for x in (dense, fine) if x.exists() and x != own), None)
                if reference is not None:
                    command += ['--ref', str(reference)]
                load = os.getloadavg()[0]
                try:
                    code = subprocess.run(command, env=dict(os.environ, **environment), stdout=subprocess.DEVNULL,
                                          stderr=subprocess.PIPE, text=True, timeout=a.timeout)
                    failure = '' if code.returncode == 0 else code.stderr[-400:]
                except subprocess.TimeoutExpired:
                    failure = 'timeout'
                row = json.loads(report.read_text()) if report.exists() and not failure else dict(failure=failure)
                row.update(case=case, label=label, threads=a.threads, degree=a.degree, angles=a.angles, run=run, start=START,
                           load=load, reference=None if reference is None else reference.name)
                with out.open('a') as f:
                    f.write(json.dumps(row)+'\n')
                print(case, label, row.get('dofs'), '%.1f s' % row['seconds'] if 'seconds' in row else failure,
                      '%.0f MiB' % row['peak_mib'] if 'peak_mib' in row else '', flush=True)


if __name__ == '__main__':
    main()
