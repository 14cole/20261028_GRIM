"""One fresh job of the probe-free boundary collocation control."""
import argparse,json,resource
from pathlib import Path
from time import perf_counter
import numpy as np
from combined import solve,C

here=Path(__file__).resolve().parent
def rectangle(w,h,c):
    return np.array([[-w,-h],[w,-h],[w,h],[-w,h]])*.5+np.asarray(c)

def shape(name,core_sides=96):
    outer=rectangle(.103,.088,(.003,-.001)); c=(-.004,.002)
    if name=='circle':
        t=2*np.pi*np.arange(core_sides)/core_sides
        core=np.column_stack((np.cos(t),np.sin(t)))*.025+c
    else:core=rectangle(.05,.05,c)
    return outer,core

def breaks(n):
    # Fixed symmetric corner grading; never change submitted edges.
    v=np.linspace(0,1,n+1)
    return np.where(v<.5,.5*(2*v)**2,1-.5*(2*(1-v))**2)

def geometry(outer,core,eps):
    ll=['Title: Probe-free combined-layer test']
    for poly,t in [(outer,3),(core,4)]:
        ll+=['Segment: loop',f'properties: {t} 1 0 1 0']
        cw=poly[::-1]
        ll+=[' '.join(format(x,'.17g') for x in [*a,*b]) for a,b in zip(cw,np.roll(cw,-1,axis=0))]
    return '\n'.join(ll+['IBCS_Resistances:','','Dielectrics:',f'1 {eps.real:g} {eps.imag:g} 1 0',''])

def setup(shape_id,material,mode,ratio,core_sides=96):
    eps=complex({'vacuum':1.,'lossless':2.25,'lossy':2.25-.0225j}[material]);mu=1.
    outer,core=shape(shape_id,core_sides)
    f0=(C*np.sqrt(2)/(.1*np.sqrt(eps.real)) if mode=='core' else C/2*np.hypot(1/.103,1/.088))*1e-9
    return outer,core,eps,mu,ratio*f0

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('shape',choices=['square','circle']);p.add_argument('material',choices=['vacuum','lossless','lossy'])
    p.add_argument('mode',choices=['core','outer']);p.add_argument('ratio',type=float);p.add_argument('parts',type=int)
    p.add_argument('--core-sides',type=int,default=96);p.add_argument('--weak-order',type=int,default=0);p.add_argument('--rule',type=int,default=18);p.add_argument('--out',type=Path,default=here/'results');args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    st=perf_counter()
    o,c,eps,mu,f=setup(args.shape,args.material,args.mode,args.ratio,args.core_sides)
    angles=np.arange(0.,360.,2.);bo=breaks(args.parts);bc=breaks(1 if args.shape=='circle' else args.parts)
    fields,diag=solve(o,c,f,eps,mu,angles,bo,bc,rule=args.rule,weak_order=args.weak_order)
    key=f'{args.shape}_{args.material}_{args.mode}_{args.ratio:g}_n{args.parts}_q{args.rule}'
    np.savez_compressed(args.out/(key+'.npz'),angles_deg=angles,outer=o,core=c,outer_breaks=bo,core_breaks=bc,**fields)
    elapsed=perf_counter()-st
    (args.out/(key+'.geo')).write_text(geometry(o,c,eps))
    doc=dict(shape=args.shape,material=args.material,mode=args.mode,ratio=args.ratio,sub=args.parts,rule=args.rule,core_sides=args.core_sides if args.shape=="circle" else 4,
             frequency_ghz=f,weak_order=args.weak_order,diagnostics=diag,wall_s=elapsed,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (args.out/(key+'.json')).write_text(json.dumps(doc,indent=2)+'\n')
    print(key,round(elapsed,3),diag,flush=True)
