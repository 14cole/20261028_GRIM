"""strip_ends.py CHECKOUT: a metal strip 300 mm deep and 2 mm thick with half-round ends in 3 to 64 steps (Codex's P9), against GHOST's exact 2-D solution, 0 to 30 degrees off its plane."""
from lib import *
ang=np.array([0,.25,.5,1,2,3,4,5,6,8,10,12.5,15,20,25,30.])
def strip(n,r=1.,half=150.):
    q=np.linspace(0,np.pi,n+1); a=np.stack([half+r*np.sin(q),r*np.cos(q)],1); return orient(np.r_[a,-a]/25.4)
for g in (1.,3.,10.):
    ex=exact2(strip(16),g,ang); print(f'{g:g} GHz exact  VV',np.round(ex[:,0],1)); print('             HH',np.round(ex[:,1],1))
    for n in (3,5,8,16,32,64):
        for rule in (False,True):
            f=db(field(MeshBody(MeshShape(extruded(strip(n))),bounces=1),looks2(ang),g,rule)[:,0,:2],2.); off=f-ex; print(f'   {n:2d} steps {"rule" if rule else "main"}: VV off',np.round(off[:,0],1),'| HH off by at most %.1f, on average %.1f'%(abs(off[:,1]).max(),off[:,1].mean()),flush=True)
