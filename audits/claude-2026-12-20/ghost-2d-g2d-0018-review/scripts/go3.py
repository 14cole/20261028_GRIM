"""Reviewer's launcher: the study's run.py on a chosen source tree and fit, keeping coefficient traces for the reviewer's dense-side audit.
usage: go3.py SCRIPTS OUTDIR TRACEDIR CASE PREFIX cells      cells: label=TREE=method[=flag+flag]  (method standard on unmodified main, weighted on the research tree)"""
import sys, os, json, subprocess
scripts, out, tr, case, prefix, cells = sys.argv[1:]; os.makedirs(out, exist_ok=True); os.makedirs(tr, exist_ok=True)
base = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OFFSET_TEST='1', SLIM='0', BALANCE=os.environ.get('BALANCE', '0'), ALLOW=os.environ.get('ALLOW', '1'), STUDY_REPAIR='no', STUDY_VARIANT='base')
for k in ('PYTHONPATH', 'STUDY_THREADS', 'MEASURE'): base.pop(k, None)
for cell in cells.split(','):
    label, tree, method, *fl = cell.split('=', 3); name = '%s-%s' % (prefix, label); path = os.path.join(tr, name)
    if os.path.exists(os.path.join(out, 'raw', name + '.json')) and os.path.exists(path): continue
    if os.path.exists(path): os.remove(path)
    cmd = [sys.executable, '-B', os.path.join(scripts, 'run.py'), tree, case, method, name, 'save=1', 'split=1'] + (fl[0].replace(':', '=').split('+') if fl else ['rhs=auto'])
    rc = subprocess.run(cmd, cwd=out, env=dict(base, TRACES=json.dumps({name: path}))).returncode; print(name, 'rc', rc, flush=True)
