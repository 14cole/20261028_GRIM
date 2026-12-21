import sys, gzip, json, base64, numpy as np, time
sys.path.insert(0, sys.argv[1]); import mfs
ev = sys.argv[2]
dec = lambda r: np.frombuffer(base64.b64decode(r['array']), dtype='<c16').reshape(361, 2)
def rel(x, y): return ['%.2e' % v for v in abs(x-y).max(0)/abs(y).max(0)]
refs = {r['family']: dec(r) for r in (json.loads(l) for l in gzip.open(ev+'/raw/reference.gz'))}
prev = None
for fam, f, core in (('skew', 1.48, 400.), ('lobes', .72, 9.)):
    for N, tau in (((200, 300), (3, 3)), ((300, 400), (4, 4)), ((400, 500), (4, 4)), ((400, 500), (6, 6)), ((500, 640), (5, 5))):
        t = time.time(); F, info = mfs.solve(fam, f, core, N=N, tau=tau, detail=True)
        print(fam, N, tau, 'vs cloud smooth ref', rel(F, refs[fam]), 'resid', ['%.1e' % i['residual'] for i in info], 'coef', ['%.1e' % i['coef'] for i in info], '%.0fs' % (time.time()-t), flush=True)
        if N == (400, 500) and tau == (6, 6): np.save(sys.argv[3]+'/mfs-%s.npy' % fam, F)
