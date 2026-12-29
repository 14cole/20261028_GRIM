"""Repeat a false certificate. Optional 'extended' adds extra controls."""
from metrics import *
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_certified as check
from dipoles import solve
import sys
def db(x):
    return 10*np.log10(4*pi*abs(x)**2)
def verify(extended=False):
    for units in (['meters','inches'] if extended else ['meters']):
        text=geo([bulk(meridian('flat'))],8,{1:'1.001 0 1 0'},scale=1 if units=='meters' else 1/.0254)
        r=run('false_'+units,text,check,[9.],units=units,workers=1)
        print(units,r['metadata']['mesh_convergence_certified'],r['metadata']['warnings'],r['metadata']['mesh_convergence']['realized_mesh_refinement'])
        for pol in ('HH','VV'):
            t=field(r,pol)[0]
            print(pol,t,db(t),'Born',b3('flat',9)*.001,'Born relative',abs(t/(b3('flat',9)*.001)-1))
    for h in ([.005,.0025,.002,.00125] if extended else [.0025]):
        for pol in ('HH','VV'):
            a,c,n,res=solve('flat',.001,h,9.,pol)
            t=field(r,pol)[0]
            print('DDA',h,pol,a,db(a),'cross',c,'local',abs(t/a-1),'relative to broadside Born',abs(t-a)/abs(b3('flat',90)*.001),'iterations',n,res,flush=True)
    for n in ([16,32,64,96] if extended else [32]):
        fine=run(f'independentFine{n}',body('flat',.001,n),bor,[9.],workers=1)
        for pol in ('HH','VV'):
            t=field(fine,pol)[0]
            print(n,pol,t,db(t))
if __name__=='__main__': verify('extended' in sys.argv)
