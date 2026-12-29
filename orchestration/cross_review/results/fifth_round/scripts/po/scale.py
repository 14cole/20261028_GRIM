"""scale.py TREE: the same body times s at frequency / s, s from 1 to sqrt 2; largest spread of level within 20 dB of the peak and near the nose"""
from shapes17 import *
shapes=load(R/'PO_thin_edges/shapes.py'); box=load(R/'UPD-212/rounded_block.py')['block']
LS=load(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../cross_review/results/fourth_round/scripts/po/low_steps.py'.split('/'))) if 0 else None
src=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../cross_review/results/fourth_round/scripts/po/low_steps.py'.split('/'))).read(); exec(src[src.index('def corner'):src.index("kind=sys.argv")])
SW=shapes['FINS']['swept and tapered, 0.3 to 0.1 in, sharp rear']
C={'plate .5 thick, 12 steps':(extruded(plate(12,.5,12),1.),(3,6,9),'x'),'plate .5 thick, 4 steps':(extruded(plate(12,.5,4),1.),(3,6,9),'x'),
 'swept fin 6 steps':(shapes['fin'](steps=6,**SW),(3,6,9),'x'),'block r.125':(box((4,3,1.),.125,6),(3,6,9),'x'),
 'rocket step 1/8':(turned(line('step',1/8,0,0),36),(4,8,12),'z'),'rocket gap 1/8':(turned(line('gap',1/8,0,0),36),(4,8,12),'z'),'rocket step 1/8 rounded':(turned(line('step',1/8,1/32,0),36),(4,8,12),'z'),
 'rocket rim r.125':(turned(ogive(4,20,30)+[(4,-39.875)]+[tuple(p) for p in arc(3.875,-39.875,.125,0,-90,6)[1:]]+[(0,-40)],48),(3,6,12),'z')}
az=np.radians(np.r_[np.arange(0,20,1.5),np.arange(20,181,8.)])
Lxy=np.r_[[ (math.cos(a),0,math.sin(a)) for a in az],[(math.cos(a)*math.cos(.4),math.sin(.4),math.sin(a)*math.cos(.4)) for a in az]]
Lz=np.r_[[ (math.sin(a),0,math.cos(a)) for a in az]]
S=np.geomspace(1,math.sqrt(2),6)
for name,(t,G,ax) in C.items():
    L=Lz if ax=='z' else Lxy; G=np.array(G,float); A={r:np.array([lev(t*s,L,G/s,r)-20*math.log10(s) for s in S]) for r in (True,False)}
    out=[]
    for f,g in enumerate(G):
        for r in (True,False):
            a=A[r][:,:,f]; sp=np.ptp(a,axis=0); some=a.max(axis=0)>a.max()-20; near=(np.arange(len(L))<len(az))&(np.tile(az,len(L)//len(az))<math.radians(20))
            out.append(f'{g:g} GHz {"new" if r else "old"}: {sp[some].max():.2f} / {sp[near].max():.2f} mean {sp[near].mean():.2f}')
    print(f'{name:26s} spread dB, 20 dB below peak / within 20 deg: '+' | '.join(out),flush=True)
