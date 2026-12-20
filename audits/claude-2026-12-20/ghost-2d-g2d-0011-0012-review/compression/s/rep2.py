"""Reviewer's launcher for the G2D-0012 study scripts (own cell list, seeds, meshes, inner radius).
usage: rep2.py STUDY TREE OUTDIR TRACEDIR eps sides prefix cells [inner=R] [slim]
cells: label:method:fitseed:balance:allow[:validationseed] separated by commas (method A weak form, C direct flux; balance 0 original, 1 shift, 2 guarded shift; allow = list allowance multiplier).
Each compressed cell runs in a fresh process through the study's run.py, then one dense LU process audits every saved column block. Resumable per cell."""
import sys, os, json, subprocess
study, tree, out, tr, eps, sides, prefix, cells, *extra = sys.argv[1:]; os.makedirs(out, exist_ok=True); os.makedirs(tr, exist_ok=True)
base = dict(os.environ, OFFSET_TEST='1', SLIM=str(int('slim' in extra)), PYTHONDONTWRITEBYTECODE='1'); base.pop('PYTHONPATH', None)
for e in extra:
    if e.startswith('inner='): base['INNER'] = e[6:]
def launch(tag, streams, flags, dense=False, **env):
    cmd = [sys.executable, os.path.join(study, 'run.py'), tree, 'circle_%s_%s' % (eps, sides), 'dense' if dense else 'weighted', tag, 'refs=1' if dense else 'save=1', 'split=1', 'rhs=off' if dense else 'rhs=auto', *flags]
    return subprocess.run(cmd, cwd=out, env=dict(base, TRACES=json.dumps(streams), **env)).returncode
traces = {}
for cell in cells.split(','):
    label, method, seed, balance, allow, *val = cell.split(':'); name = '%s-%s' % (prefix, label); path = os.path.join(tr, name)
    flags = ['fitseed=' + seed, 'variant=x2_1'] + (['nested_flux=1'] if method == 'C' else []) + (['seed=' + val[0]] if val else [])
    if not os.path.exists(os.path.join(out, 'raw', name + '.json')):
        if os.path.exists(path): os.remove(path)
        rc = launch(name, {name: path}, flags, BALANCE=balance, ALLOW=allow); print(name, 'rc', rc, flush=True)
        if rc: open(os.path.join(out, name + '.failed'), 'w').write(str(rc)); continue
    if not val: traces[name] = path          # the dense audit replays the default validation stream only
lu = prefix + '-lu'
if traces and not os.path.exists(os.path.join(out, 'raw', lu + '.json')): print(lu, 'rc', launch(lu, traces, ['fitseed=28'], dense=True, BALANCE='0', ALLOW='1'), flush=True)
for p in traces.values():
    if os.path.exists(p): os.remove(p)
