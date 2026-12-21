"""Alternating fresh-process pairs. usage: panel.py ROOT ROUNDS OUT.jsonl CASE..."""
import sys, os, subprocess, json, time
root, rounds, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; cases = sys.argv[4:]
env = {k: v for k, v in os.environ.items() if not k.startswith(('GHOST_', 'PYTHONPATH'))}
env.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', GHOST_2D_MIRROR_LU='0', PYTHONDONTWRITEBYTECODE='1')
def run(arm, case, mode, npy='-'):
    t = time.perf_counter()
    o = subprocess.check_output([sys.executable, '-B', root+'/s/one.py', root+'/t/'+('base' if arm == 'ref' else arm), root+'/s', case, mode, npy], env=env, text=True)
    d = json.loads(o); d.update(arm=arm, launch=time.perf_counter()-t); return d
with open(out, 'x') as f:
    def save(d): f.write(json.dumps(d)+'\n'); f.flush()
    if rounds == 0:
        for c in cases:
            for arm, mode in (('base', 'audit'), ('trial', 'audit'), ('ref', 'direct')): save(run(arm, c, mode, '%s/o/u-%s-%s.npy' % (root, c, arm)))
    for r in range(rounds):
        for i in range(len(cases)):
            k = (i+3*r) % len(cases); order = ('base', 'trial') if (k+r) % 2 == 0 else ('trial', 'base')
            for arm in order: d = run(arm, cases[k], 'time'); d['repeat'] = r; save(d); print(r, cases[k], arm, d['n'], round(d['wall'], 3), flush=True)
