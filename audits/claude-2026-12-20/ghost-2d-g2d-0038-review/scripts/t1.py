import sys, gzip, json, base64, numpy as np
sys.path.insert(0, sys.argv[1]); import mfs
ev = sys.argv[2]
dec = lambda r: np.frombuffer(base64.b64decode(r['array']), dtype='<c16').reshape(361, 2)
def rel(x, y): return (abs(x-y).max(0)/abs(y).max(0)).tolist()
circ = [json.loads(l) for l in gzip.open(ev+'/raw/circles.gz')]
for r in circ:
    y = dec(r); s = mfs.series(r['core'], r['f']); s80 = mfs.series(r['core'], r['f'], order=40)
    print('ring', r['core'], r['f'], 'cloud vs my series', rel(y, np.broadcast_to(s, y.shape)), 'series 40 vs 60', abs(s-s80).max()/abs(s).max())
    for N in ((100, 100), (160, 200), (240, 300)):
        F, info = mfs.solve('ring', r['f'], r['core'], N=N, detail=True)
        print('   MFS', N, 'vs my series', rel(F, np.broadcast_to(s, F.shape)), 'resid', [i['residual'] for i in info])
