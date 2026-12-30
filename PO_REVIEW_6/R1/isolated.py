"""Reference from separate old-path calculations with exactly one lift in each."""
from solve import *

def split():
    results={}
    with (HERE/'isolation.csv').open('w') as fp:
        log=csv.writer(fp,lineterminator='\n')
        log.writerow('case triangles el_deg GHz list_GHz lifts_mm weights max_stock_dB max_trial_m max_trial_dB'.split())
        for name,t,el in [('pilot',slot(),9.),*bodies()]:
            b=prepare(t)
            for source in ([3.4,7.],[5.]):
                f=source[0]
                e=b.edges_at(source)
                # Freeze the target frequency, all edge weights, shape and ray origins.
                e=e._replace(rungs=e.rungs[:,:1])
                w=e.low.share@e.rungs[:,0]
                assert abs(sum(w)-1.)<1.e-12 and len(w)>1
                estimate=field(b,el,[f],e)[:,0]
                with independent():trial=field(b,el,[f],e)[:,0]
                by_height=[]
                # Each call to the unmodified implementation sees only one lift.
                for h in e.low.height:
                    low=e.low._replace(height=np.array([h]),share=np.ones((1,len(e.rungs))))
                    by_height.append(field(b,el,[f],e._replace(low=low))[:,0])
                reference=np.einsum('i,iaj->aj',w,np.stack(by_height))
                results[f'{name}_{f:g}']=np.stack([reference,estimate,trial,*by_height])
                results[f'{name}_{f:g}_weights']=w
                def values(arr):return '/'.join(map(str,arr))
                delta=abs(db(estimate)-db(reference)).max()
                err=abs(trial-reference).max()
                log.writerow([name,len(t),el,f,values(source),values(e.low.height*1e3),values(w),
                              delta,err,abs(db(trial)-db(reference)).max()])
                print(name,f,delta,err,flush=True)
                fp.flush()
    np.savez_compressed(HERE/'separate.npz',**results)
    origin()

if __name__=='__main__':split()
