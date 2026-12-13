import sys, numpy as np, time
from fem import Scene, BRIDGE
ANG = [7., 46., 84., 171., 217.]
codex = np.array([[-1.40044436+.65619217j, -1.50627588-1.15373377j, 2.31666953-4.08886088j, -1.40654533+.60857557j, -1.34683425+.12260541j],
                  [.24787583+.20974667j, 1.60021973+.23169028j, -2.88047666+3.04553908j, 2.37758222-1.23359775j, 1.25432666-2.14767875j]])
for h in (.01, .005):
    for te in (True, False):
        t = time.time(); sc = Scene(1e9, te=te, h=h, L=10, **BRIDGE); a = sc.amplitudes(ANG)
        ref = codex[0 if te else 1]
        print('h', h, 'TE' if te else 'TM', sc.ntot, round(time.time()-t, 1), 's  vs codex ref: %.3e' % (np.max(abs(a-ref))/np.max(abs(ref))), np.round(a, 5), flush=True)
