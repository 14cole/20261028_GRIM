"""t19.py TREE GHZ merged | apart | compare [NAMES]: rocket of one solid with a flared skirt 50 mm long that is one solid with its four fins (t3.py), against the same shape with the fins as solids of their own. compare: the results kept for these checkouts, against apart of TREE"""
from lvl import *
g=float(sys.argv[2]); L,R=3.,.1; nose=ogive(L,R,.4); one=[*nose,(R,0),(0,0)]; az=np.arange(0,181,3.); lo,hi,r1=.02,.07,.12; prof=[(R,hi),(r1,lo),(R,lo),(R,hi)]
B=rev(one,40,3); merged=rev(prof,36,7,None,[(4+9*k,0,.12,0.) for k in range(4)]); ring=rev(prof,36,7,None)
key=lambda t: {tuple(np.round(np.sort(x.reshape(-1)),7)) for x in t}; a,b=key(ring),key(merged)
base=np.array([t for t in ring if tuple(np.round(np.sort(t.reshape(-1)),7)) not in b]); more=np.array([t for t in merged if tuple(np.round(np.sort(t.reshape(-1)),7)) not in a]); fins=np.concatenate([base[:,::-1],more])+np.array([0,0,3e-5])
whole1=np.concatenate([B,merged]); whole2=np.concatenate([B,ring,fins])
if 'compare' not in sys.argv:
    x=whole1 if 'merged' in sys.argv else whole2; np.savez(f"t19_{TREE}_{'merged' if 'merged' in sys.argv else 'apart'}_{g:g}.npz",f=fields(x,g,az)); print('done',TREE)
else:
    r=np.load(f't19_{TREE}_apart_{g:g}.npz')['f']
    for t in sys.argv[4:] or [TREE]: tell(f'{t}: fins one solid with the skirt',np.load(f't19_{t}_merged_{g:g}.npz')['f'],r,az)
