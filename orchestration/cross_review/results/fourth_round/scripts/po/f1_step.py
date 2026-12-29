"""FINDING. A rocket 8 in wide and 48 in long whose diameter grows by 1/8 in at a lap joint (step 1/16 in high) 30 in behind the tip. The outer corner of the
step is rounded, its foot is sharp. PO without bounces against GHOST's solver for round bodies, 0 to 30 degrees from the nose.  f1_step.py TREE [GHZ ...]"""
from lib import *
asp=np.arange(0,31,1.); a=lambda *v:[tuple(p) for p in arc(*v)]; nose=ogive(4,20,40); G=((0,3),(3,10),(10,30)); h=.0625; R2=4+h
for g in [float(v) for v in sys.argv[2:]] or [1.5]:
    for r in (.01,.015,.02,.03):
        line=nose+[(4,-30)]+a(R2-r,-30-r,r,90,-90,6)+[(R2,-48),(0,-48)]
        out=comparebor(f'step 1/16 in, rounded {r} in',line,(g,),asp,48,G)
        ex,o,n=out[g]
        if r==.015:
            for p,k in (('HH',1),('VV',0)): print('   ',p,'at 0,2,5,10,15,20,25,30 deg: exact',ex[[0,2,5,10,15,20,25,30],k].round(1),'old',o[[0,2,5,10,15,20,25,30],k].round(1),'new',n[[0,2,5,10,15,20,25,30],k].round(1),flush=True)
