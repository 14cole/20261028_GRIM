"""The shared harness plus assembly components, knob statistics and optional mesh density.

python hq.py CASE METHOD [--degree D] [--param K=V ...] [--ppw N] --ref R --json J
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = Path('/home/user/20261028_GRIM/tools/GHOST')
sys.path[:0] = [str(REPO/'studies/relaxed_backends'), str(REPO), str(REPO/'scripts')]
import harness
spec = importlib.util.spec_from_file_location('plug', HERE/'plug.py')
plug = importlib.util.module_from_spec(spec); spec.loader.exec_module(plug)

p = argparse.ArgumentParser()
p.add_argument('case'); p.add_argument('method')
p.add_argument('--threads', type=int, default=2)
p.add_argument('--degree', type=int, default=1)
p.add_argument('--angles', type=int, default=361)
p.add_argument('--batch', type=int, default=256)
p.add_argument('--ppw', type=float)
p.add_argument('--option', action='append', default=[])
p.add_argument('--param', action='append', default=[])
p.add_argument('--save'); p.add_argument('--ref'); p.add_argument('--json')
a = p.parse_args()
a.param = dict(x.split('=', 1) for x in a.param)
if a.param.get('engine') == 'block':
    sys.path.insert(0, str(HERE)); import fastblock; fastblock.install(a)
    keep = dict(a.param); a.param = {}; plug.install(a); a.param = keep; plug.STATS['block'] = fastblock.COUNTS
else:
    plug.install(a)
if 'loosen' in a.param:
    sp = importlib.util.spec_from_file_location('loosen_plug', HERE.parent/'loosen/plug.py')
    lp = importlib.util.module_from_spec(sp); sp.loader.exec_module(lp)
    keep = a.param; a.param = {'tol': keep['loosen']}; lp.install(a); a.param = keep
if a.ppw:
    base = harness.snapshot

    def snapshot(case):
        from ghost_backend.runs.exploratory import geometry_with_segment_n
        shot, directory, frequency, units = base(case)
        return geometry_with_segment_n(shot, -int(a.ppw)), directory, frequency, units
    harness.snapshot = snapshot
options = {k: json.loads(v) for k, v in (x.split('=', 1) for x in a.option)}
if a.ppw:
    options.setdefault('enforce_mesh_density', False)
report, fields, result = harness.solve(a.case, a.method, a.threads, a.degree, a.angles, a.batch, options=options)
report.pop('factors', None)
report.update(param=a.param, ppw=a.ppw, stats=plug.STATS,
              components=result['metadata'].get('assembly_components'))
if a.ref:
    with np.load(a.ref) as ref:
        report['error'] = harness.field_metrics(fields, ref['fields'])
if a.save:
    np.savez(a.save, fields=fields)
if a.json:
    Path(a.json).write_text(json.dumps(report, indent=1, default=float)+'\n')
e = report.get('error')
line = '%-10s %-50s N=%d %.1fs cpu %.1f ops_cpu %.2f' % (a.case, ' '.join('%s=%s' % kv for kv in a.param.items()) or '(production)',
    report['dofs'], report['seconds'], report['cpu_seconds'], plug.STATS['ops_cpu'])
if e:
    line += ' | ' + ' | '.join('%s peak %.1e all %.1e 40dB %.1e' % (pol, r['peak_error'], r['db_all'], r['db_40']) for pol, r in e.items())
print(line, flush=True)
