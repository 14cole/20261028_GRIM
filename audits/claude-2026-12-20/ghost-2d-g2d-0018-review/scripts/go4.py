"""Reviewer's launcher for correction cells.  usage: go4.py SCRIPTS TREE OUTDIR TRACEDIR CASE PREFIX cells   cells: label:fitseed:k[:pol]"""
import sys, os, json, subprocess
scripts, tree, out, tr, case, prefix, cells = sys.argv[1:]; os.makedirs(out, exist_ok=True); os.makedirs(tr, exist_ok=True); here = os.path.dirname(os.path.abspath(__file__))
base = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', OFFSET_TEST='1', SLIM='0', BALANCE='2', ALLOW='0.25', STUDY_REPAIR='no', STUDY_VARIANT='base')
for k in ('PYTHONPATH', 'STUDY_THREADS', 'MEASURE'): base.pop(k, None)
for cell in cells.split(','):
    label, seed, k, *pol = cell.split(':'); name = '%s-%s' % (prefix, label); path = os.path.join(tr, name)
    if os.path.exists(os.path.join(out, 'raw', name + '.json')) and os.path.exists(path): continue
    if os.path.exists(path): os.remove(path)
    cmd = [sys.executable, '-B', os.path.join(here, 'fixrun.py'), os.path.join(scripts, 'run.py'), tree, case, 'weighted', name, 'save=1', 'split=1', 'rhs=auto', 'fitseed=' + seed, 'variant=x2_1', 'nested_flux=1']
    rc = subprocess.run(cmd, cwd=out, env=dict(base, TRACES=json.dumps({name: path}), FIX_K=k, FIX_POL=(pol[0] if pol else 'TM'))).returncode; print(name, 'rc', rc, flush=True)
