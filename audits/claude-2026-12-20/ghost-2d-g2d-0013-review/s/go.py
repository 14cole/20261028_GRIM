"""Reviewer's launcher for the G2D-0013 study scripts: own cell list and seeds, resumable.
usage: go.py SCRIPTS TREE OUTDIR TRACEDIR CASE PREFIX cells
cells: kind:fitseed:valseed[:audit] separated by commas; kind old|guard|quarter|new|eighth (as in the study's battery.py table).
Each compressed cell runs in a fresh process through the study's run.py; one dense process then audits every saved coefficient block against the dense matrix."""
import sys, os, json, subprocess
scripts, tree, out, tr, case, prefix, cells = sys.argv[1:]; os.makedirs(out, exist_ok=True); os.makedirs(tr, exist_ok=True)
base = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', STUDY_REPAIR='no')
for k in ('PYTHONPATH', 'STUDY_THREADS', 'MEASURE'): base.pop(k, None)
MODE = dict(old=(0, 1), guard=(2, 1), quarter=(0, .25), new=(2, .25), eighth=(2, .125), shift=(1, 1), shiftq=(1, .25))
def launch(tag, streams, flags, dense=False, balance=0, allow=1):
    cmd = [sys.executable, '-B', os.path.join(scripts, 'run.py'), tree, case, 'dense' if dense else 'weighted', tag, 'refs=1' if dense else 'save=1', 'split=1', 'rhs=off' if dense else 'rhs=auto', *flags]
    return subprocess.run(cmd, cwd=out, env=dict(base, TRACES=json.dumps(streams), BALANCE=str(balance), ALLOW=str(allow))).returncode
traces = {}
for cell in cells.split(','):
    kind, seed, val = cell.split(':'); name = '%s-%s%sv%s' % (prefix, kind, seed, val); path = os.path.join(tr, name)
    if not os.path.exists(os.path.join(out, 'raw', name + '.json')):
        if os.path.exists(path): os.remove(path)
        rc = launch(name, {name: path}, ['fitseed=' + seed, 'seed=' + val, 'variant=x2_1', 'nested_flux=1'], False, *MODE[kind]); print(name, 'rc', rc, flush=True)
        if rc: open(os.path.join(out, name + '.failed'), 'w').write(str(rc)); continue
    if os.path.exists(path): traces[name] = path
lu = prefix + '-lu'
if traces and not os.path.exists(os.path.join(out, 'raw', lu + '.json')): print(lu, 'rc', launch(lu, traces, ['fitseed=43', 'seed=2245'], True), flush=True)
for p in traces.values():
    if os.path.exists(p): os.remove(p)
