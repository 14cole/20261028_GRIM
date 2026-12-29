"""box3.py TREE GHZ: box 5 x 4 x 3 in with fillets on all edges and round corners (three fillets meet), against my moment method on the same shape"""
import importlib.util
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
q=importlib.util.spec_from_file_location('rb',__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../reviews/UPD-212/rounded_block.py'.split('/'))); rb=importlib.util.module_from_spec(q); q.loader.exec_module(rb)
g=float(sys.argv[2]); size=(5,4,3); az,el=np.meshgrid(np.radians(np.arange(0,91,6.)),np.radians([0.,3,10,25,45,65]),indexing='ij'); L=np.stack([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)],-1).reshape(-1,3); v,h=_pol_unit_vectors(L)
for r,k,c in ((.1,2,12),(.25,2,12),(.5,4,10)):
    m=Mom(rb.block(size,r,k,c),g); ex=db(m.fields(L,v,h)); some=ex>ex.max(0)-20
    sharp=lev(rb.block(size,0,1),L,g)[:,0]-ex; tell=lambda d: ' '.join(f'{p} mean {d[some[:,j],j].mean():+.1f} rms {np.sqrt((d[some[:,j],j]**2).mean()):.1f} {100*(np.abs(d[some[:,j],j])<=3).mean():.0f}%' for j,p in ((1,'HH'),(0,'VV')))
    print(f'r {r} in = {r*g/11.80285:.3f} wl, {g} GHz, MoM {m.N} unknowns, {int(some[:,1].sum())}+{int(some[:,0].sum())} looks; drawn sharp {tell(sharp)}')
    for n in (2,3,6,12):
        o,w=(lev(rb.block(size,r,n,3),L,g,q)[:,0]-ex for q in (False,True)); rw=[int((some[:,j]&(np.abs(o[:,j])<=3)&(np.abs(w[:,j])>3)).sum()) for j in (1,0)]; wr=[int((some[:,j]&(np.abs(o[:,j])>3)&(np.abs(w[:,j])<=3)).sum()) for j in (1,0)]
        print(f'   {n:2d} steps before {tell(o)} | after {tell(w)} | right>wrong HH {rw[0]} VV {rw[1]}, wrong>right HH {wr[0]} VV {wr[1]}',flush=True)
