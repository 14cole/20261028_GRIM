"""Run the pinned production solver on a dedicated Windows VM, without numerical overrides."""
import csv
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import psutil
import scipy

PRODUCT = Path('product').resolve()
STUDY = Path('study/audits/claude-2026-12-04/certified-retry').resolve()
OUT = Path('results').resolve()
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(PRODUCT / 'tools/GHOST'))

def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2), encoding='utf-8')

def git(*args):
    return subprocess.check_output(['git', '-C', str(PRODUCT), *args], text=True).strip()

def native():
    from ghost_backend.twod.assembly.native import far, library_path, near, table
    assert near.available() and far.tile_library() and table.library()
    assert git('rev-parse', 'HEAD') == os.environ['PRODUCT_SHA']
    assert sys.platform == 'win32'
    libs = {k: Path(library_path(k)) for k in ('near', 'far', 'table')}
    info = dict(product=git('rev-parse', 'HEAD'), tree=git('rev-parse', 'HEAD:tools/GHOST'),
                workflow=os.environ['GITHUB_SHA'], platform=platform.platform(), python=sys.version,
                numpy=np.__version__, scipy=scipy.__version__, logical=psutil.cpu_count(),
                physical=psutil.cpu_count(logical=False), ram_gib=psutil.virtual_memory().total / 2**30,
                libraries={k: {'name': p.name, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for k,p in libs.items()})
    write('host.json', info)

def observe(command):
    rows = []
    started = time.perf_counter()
    process = subprocess.Popen(command)
    proc = psutil.Process(process.pid)
    with (OUT/'tree-rss.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(('time_ns','working_set_bytes','private_committed_bytes'))
        while process.poll() is None:
            total = private = 0
            try:
                for child in [proc] + proc.children(recursive=True):
                    try:
                        m = child.memory_info()
                        total += m.rss
                        private += m.private
                    except psutil.Error:
                        pass
            except psutil.Error:
                pass
            point = (time.time_ns(), total, private)
            writer.writerow(point)
            rows.append(point)
            time.sleep(0.05)
    info = dict(exit_code=process.returncode, wall_seconds=time.perf_counter()-started,
                peak_tree_gib=max(r for _,r,_ in rows) / 2**30,
                peak_private_committed_gib=max(p for _,_,p in rows) / 2**30)
    phase_file = OUT/'job.phases.jsonl'
    if phase_file.exists():
        phases = [json.loads(l) for l in phase_file.read_text().splitlines()]
        info['phases'] = []
        for start,end in zip(phases[::2], phases[1::2]):
            assert start['event']=='start' and end['event']=='end'
            samples = [(r,p) for t,r,p in rows if start['time_ns'] <= t <= end['time_ns']]
            info['phases'].append(dict(**start, seconds=(end['time_ns']-start['time_ns'])/1e9,
                                       peak_tree_gib=max((r for r,_ in samples), default=0)/2**30,
                                       peak_private_committed_gib=max((p for _,p in samples), default=0)/2**30))
    write('cost.json', info)
    assert process.returncode==0

def main(case):
    native()
    if case == 'suite':
        env = dict(os.environ, PYTHONPATH=str(PRODUCT/'tools/GHOST'))
        with (OUT/'suite.txt').open('wb') as f:
            rc = subprocess.run([sys.executable,'-m','unittest','discover','-s','tools/GHOST/tests','-v'],
                                env=env, cwd=PRODUCT, stdout=f, stderr=subprocess.STDOUT).returncode
        print((OUT/'suite.txt').read_text(encoding='utf-8', errors='replace'))
        raise SystemExit(rc)
    if case == 'chevron6':
        geo, freq, budget, mode, ref = 'chevron', '410', '6', 'automatic', 'chev410_6'
    elif case in ('strip525','funded-strip'):
        geo, freq, ref = 'strip_p30','382','strip382_13'
        budget, mode = ('5.25','automatic') if case == 'strip525' else ('13','dense')
    else:
        raise ValueError(case)
    args = [sys.executable, str(Path(__file__).with_name('observe.py')), str(STUDY/'cert.py'), str(PRODUCT),
            str(STUDY/'results'/(geo+'.geo')), freq, str(OUT/'job'), '--budget', budget, '--mode', mode]
    observe(args)
    job = json.loads((OUT/'job.json').read_text())
    summary = {k:job.get(k) for k in ('outcome','message','quality_gate','mesh_convergence_certified','panel_count',
                                      'linear_node_count','polynomial_degree','mesh_convergence','adaptive')}
    if job['outcome'] == 'published':
        other = json.loads((STUDY/'results'/(ref+'.json')).read_text())
        same = all(job.get(k)==other.get(k) for k in ('panel_count','linear_node_count','polynomial_degree'))
        summary['reference_mesh_counts_match']=same
        if same:
            with np.load(OUT/'job.npz') as a, np.load(STUDY/'results'/(ref+'.npz')) as b:
                assert all(a[k].shape==b[k].shape==(180,) for k in ('TE','TM'))
                summary['reference_errors']={k:float(np.max(np.abs(a[k]-b[k]))/np.max(np.abs(b[k]))) for k in ('TE','TM')}
        assert job['quality_gate'] and job['mesh_convergence_certified']
    attempts_file = OUT/'job.attempts.json'
    attempts = json.loads(attempts_file.read_text()) if attempts_file.exists() else []
    retries = [r['dense_retry'] for r in attempts if r.get('dense_retry')]
    summary['reprice_admissions'] = retries
    if os.environ['RELEASE_LABEL'] in ('first-matrix','owned-first-matrix','release-first-matrix'):
        trace = OUT/'job.matrix-checks.jsonl'
        summary['matrix_checks'] = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
    write('summary.json',summary)
    # Input and predictions set before the first Windows job completed.
    if os.environ['RELEASE_LABEL'] in ('candidate', 'final', 'reviewed', 'public-entry', 'first-matrix','owned-first-matrix','release-first-matrix'):
        assert job['outcome'] == 'published', job.get('message')
        assert same and max(summary['reference_errors'].values()) < 1e-9, summary
        if os.environ['RELEASE_LABEL'] in ('first-matrix','owned-first-matrix','release-first-matrix'):
            assert {check['degree'] for check in summary['matrix_checks']} == {2,3}
        if case == 'strip525':
            assert any(r.get('status')=='admitted' for r in retries), 'Candidate fallback did not activate'
        elif case == 'chevron6':
            assert not retries, 'Unexpected Dense reprice on already-successful control'

if __name__ == '__main__':
    main(sys.argv[1])
