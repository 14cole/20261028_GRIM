"""Reviewer's launcher for the published G2D-0010 kit (own cell list, seeds and mesh; the kit's run.py does each trial).
usage: rep.py KIT TREE OUTDIR TRACEDIR eps sides cells [slim]     cells e.g. A28,C28,C29  (A weak form, C direct flux, F original row scale; number = fit seed)
Runs each compressed cell in a fresh process, then one dense LU process that audits every saved column block. Resumable per cell."""
import sys, os, json, subprocess
kit, tree, out, tr, eps, sides, cells = sys.argv[1:8]; slim = len(sys.argv) > 8 and sys.argv[8] == 'slim'
os.makedirs(out, exist_ok=True); os.makedirs(tr, exist_ok=True)
env = dict(os.environ, OFFSET_TEST='1', SLIM=str(int(slim)), PYTHONDONTWRITEBYTECODE='1'); env.pop('PYTHONPATH', None)
def launch(tag, streams, flags, dense=False):
    cmd = [sys.executable, os.path.join(kit, 'run.py'), tree, 'circle_%s_%s' % (eps, sides), 'dense' if dense else 'weighted', tag, 'refs=1' if dense else 'save=1', 'split=1', 'rhs=off' if dense else 'rhs=auto', *flags]
    return subprocess.run(cmd, cwd=out, env=dict(env, TRACES=json.dumps(streams))).returncode
traces = {}
for cell in cells.split(','):
    kind, seed = cell[0], cell[1:]; name = '%s%s-%s' % ('s' if slim else 'm', sides, cell); path = os.path.join(tr, name)
    flags = ['fitseed=' + seed] + ([] if kind == 'F' else ['variant=x2_1']) + ([] if kind == 'A' else ['nested_flux=1'])
    if not os.path.exists(os.path.join(out, 'raw', name + '.json')):
        if os.path.exists(path): os.remove(path)
        rc = launch(name, {name: path}, flags); print(name, 'rc', rc, flush=True)
        if rc: open(os.path.join(out, name + '.failed'), 'w').write(str(rc)); continue
    traces[name] = path
lu = '%s%s-lu-%s' % ('s' if slim else 'm', sides, cells.replace(',', '_'))
if traces and not os.path.exists(os.path.join(out, 'raw', lu + '.json')): print(lu, 'rc', launch(lu, traces, ['fitseed=28'], dense=True), flush=True)
