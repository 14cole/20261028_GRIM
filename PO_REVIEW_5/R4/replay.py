"""Evaluate fixed 1 μm pairs through the submitted code and layout controls."""
import csv,time,resource
from contextlib import nullcontext
from fixtures5 import *

def replay(kind):
    options=nullcontext()
    if kind=='probe':
        sys.path.insert(0,str(HERE.parent/'R3'))
        from probe import checked
        options=checked()
    stack={}
    with options,open(HERE/f'{kind}_cost.csv','w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('case offset_um step_mm cutoff_mm bounce method triangles GHz el_deg rim_mm lift_mm cpu_s wall_s peak_MiB'.split())
        for case,shift in STARTS.items():
            for i,bounce in [('one',1),('auto',None)]:
                for offset in sorted({shift,shift+1,0,1}):
                    wall=time.perf_counter()
                    cpu=time.process_time()
                    body,e,n,rim,lift,cut,step,f,el=edge(case,offset,bounce,kind)
                    d,basis=radar_frame_basis(AZ,[el],90.)
                    a=body.fields(d,[f],workers=1,edges=e)
                    scatter=a[:,-1,[0,2,2,1]].reshape(len(AZ),2,2)
                    out=np.einsum('nai,nab,nbi->ni',basis,scatter,basis)
                    cpu=time.process_time()-cpu
                    wall=time.perf_counter()-wall
                    assert np.isfinite(out).all()
                    writer.writerow([case,offset,step,cut,i,kind,n,f,el,rim,lift,cpu,wall,
                                     resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                    stack[f'{case}_{offset}_{i}']=out
                    print(case,i,kind,offset,rim,cpu,flush=True)
    np.savez(HERE/f'{kind}.npz',az=AZ,**stack)
if __name__=='__main__':replay(sys.argv[1])
