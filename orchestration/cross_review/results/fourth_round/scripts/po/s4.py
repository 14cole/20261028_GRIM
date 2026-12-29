"""Creases at the ends of a half-round front (1/2 step each) that count by themselves although the joined edge holds their bend."""
from lib import *
src=open('i1.py').read(); exec(src[src.index('def split4'):src.index('def rz')])
src=open('s3.py').read(); exec(src[src.index('def fin_section'):src.index('ang=')])
shapes=load(R/'PO_thin_edges/shapes.py')
def tell(lab,x,ghz=3.):
    sh=MeshShape(x); r=sh.roundings; j,alone,*_=JOINED(r,np.array([WAVE/ghz])); al=alone[sh.edge_bends][:,0]
    ln=np.linalg.norm(sh.edges[:,1]-sh.edges[:,0],axis=1)/INCH; a=np.degrees(sh.edge_angle)-180; one=r.single[sh.edge_bends]
    w=j.share[:,0]*j.length/INCH
    print(f'{lab:58s} creases of 10-30 deg: {ln[one].sum():6.1f} in long, {np.sum((al*ln)[one]):6.1f} in still count alone; steps of 30-70 deg {ln[(a>30)&(a<70)].sum():6.1f} in, {np.sum((al*ln)[(a>30)&(a<70)]):6.1f} alone; joined {w.sum():.1f} in, mean bend {np.degrees(np.sum(w*(j.angle-np.pi))/max(w.sum(),1e-9)):.0f} deg',flush=True)
for n in (4,5):
    t=extruded(orient(fin_section(12,.25,n))); tell(f'long fin, {n} steps',t); tell(f'long fin, {n} steps, split',split4(t)); tell(f'long fin, {n} steps, split twice',split4(split4(t)))
for n in (3,4,5,6):
    for sh in (0.,.35):
        t=shapes['fin'](root=12,tip=5,span=14,sweep=7,thick=.3,thick_tip=.1,steps=n,rear='sharp',shake=sh); 
        tell(f'swept fin, {n} steps, shake {sh}',t); tell(f'swept fin, {n} steps, shake {sh}, split',split4(t))
