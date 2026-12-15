"""Campaign A: concentric coated PEC cylinder against the analytic series. Writes la.txt for trun.sh (script c67.py)."""
import sys
R = sys.argv[1]; L = []
MATS = {'lossless4': '4,0,1,0', 'lossless9m': '9,0,2.5,0', 'weak1e-4': '4,-0.0001,1,0', 'weak0.1': '4,-0.1,1,0', 'weak0.5': '4,-0.5,1,0', 'below1.2': '4,-1.2,1,0', 'above1.31': '4,-1.31,1,0',
        'above1.4': '4,-1.4,1,0', 'egg': '9,-1.5,2.5,-1.2', 'strong4': '4,-4,1,0', 'strong20': '20,-20,1,0', 'mag': '1,0,5,-5', 'magweak': '2,0,3,-0.3', 'hi50': '50,-5,1,0', 'himu': '2,-1,30,-20'}
V = ('standard', 'absorbing', 'flip_both', 'flip_core', 'flip_outer')
def add(tag, **k):
    for v in V:
        if v == 'flip_both' and k.get('n') != 256: continue
        L.append('%s__%s %s/t/p67/tools/GHOST OUT variant=%s save=%s/out/a/%s__%s.npz step=90 ' % (tag, v, R, v, R, tag, v) + ' '.join('%s=%s' % i for i in k.items()))
for m, mat in MATS.items():
    for f in (0.3, 1, 3):
        for n in (256, 1024): add('base_%s_f%s_n%d' % (m, f, n), mat=mat, f=f, n=n)
for m in ('lossless4', 'weak0.1', 'above1.4', 'egg', 'strong20', 'mag'):
    for g, a in (('thin', .135), ('thick', .03), ('vthin', .139)):
        add('%s_%s_f1_n1024' % (g, m), mat=MATS[m], f=1, n=1024, a=a)
open(R+'/s/la.txt', 'w').write('\n'.join(L)+'\n'); print(len(L))
