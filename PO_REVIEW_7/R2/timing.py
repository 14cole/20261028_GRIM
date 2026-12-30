"""Run the six fresh two-solid drawings in separate processes for matched cost."""
from replay import *
from nearby7 import trial
from lips7 import EXTRA
import resource
if __name__=='__main__':
    mode=sys.argv[1]
    CASES.update(EXTRA)
    records=[]
    fields={}
    with trial(mode):
        for key in EXTRA:
            for name,n in [('one',1),('auto',None)]:
                cpu,start=time.process_time(),time.perf_counter()
                t=body.geometry(key,mode=='union')
                f,el=CASES[key][6:8]
                shape=m.MeshShape(m.to_axis_frame(t))
                b=m.MeshBody(shape,bounces=n)
                d,basis=radar_frame_basis(AZ,[el],90.)
                e=b.edges_at([f])
                a=b.fields(d,[f],workers=1,edges=e)[:,0,[0,2,2,1]].reshape(len(AZ),2,2)
                amp=np.einsum('nai,nab,nbi->ni',basis,a,basis)
                records.append(dict(method=mode,case=key,bounce=name,GHz=f,el_deg=el,
                      triangles=len(t),cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
                      peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
                fields[f'{key}_{name}_amp']=amp
    pd.DataFrame(records).to_csv(HERE/f'time_{mode}.csv',index=False)
    np.savez_compressed(HERE/f'time_{mode}.npz',**fields)
