"""Bisect the lowest budget that the sweep preflight admits (planning only, no solve).  usage: bis.py TREE OUTDIR NAME lo hi steps key=value ...  (keys as rec.py; meta=base|scoped|flatN)"""
import sys, os, json, subprocess
tree, out, name, lo, hi, steps, *rest = sys.argv[1:]; lo, hi = float(lo), float(hi); here = os.path.dirname(os.path.abspath(__file__)); log = []
for i in range(int(steps)):
    b = (lo + hi)/2; tag = '%s-bis%02d' % (name, i)
    subprocess.run([sys.executable, os.path.join(here, 'rec.py'), tree, tag, out, *rest, 'budget=%.9f' % b, 'planonly=1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(out, tag + '.json'))); ok = r['exception']['type'] == 'KeyboardInterrupt'; log.append([b, ok, len(r['preflight']['selects']), r['exception']['type']])
    for f in os.listdir(out):
        if f.startswith(tag): os.remove(os.path.join(out, f))
    if ok: hi = b
    else: lo = b
json.dump(dict(name=name, options=rest, refused_below=lo, admitted_at=hi, log=log), open(os.path.join(out, name + '.bis.json'), 'w')); print(name, 'refused %.7f admitted %.7f' % (lo, hi), flush=True)
