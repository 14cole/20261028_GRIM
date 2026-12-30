"""Vary an unrelated row and change only one of two coated faces at a time."""
from fixes import *
A=np.unique(np.r_[np.arange(0.,360.,5.),.01,89.99,90.01,179.99,180.01,269.99,270.01,359.99])
def cases():
    yield 'box',reg.box([0.,0.,0.],[.19,.14,.06]).astype('f4').astype(float),0.,[1.,1.018,10.],100.+80j
    yield 'flat',reg.box([0.,-.083,0.],[.11,.22,.02]),0.,[1.01,2.9,9.99],32.+8j
    yield 'panel',reg.box([0.,0.,0.],[.46,.21,.009]),.05,[2.,5.,8.],190.-65j
    yield 'round',reg.fixture(1200)[0],.01,[1.5,2.45,4.7],49.+138j
def table(method):
    angles=np.pi*np.linspace(1.0,1.99,7)
    ce=m.coated_skin.CoatedEdges
    z=np.array([[0.,0.,.22+.1j,.23-.1j,.25+.05j],[0.,.3+.1j,.3+.1j,0.,.2+.1j]])
    mix=ce(angles,z).table
    separate=np.concatenate([ce(angles,z[:,j:j+1]).table for j in range(z.shape[1])],axis=2)
    return abs(mix-separate).max(axis=(0,1,3))

def run(mode):
    data={'az':A}
    stats=[]
    with partition() if mode=='trial' else nullcontext():
        data['table']=table(mode)
        for label,t,e,f,z in cases():
            data[label+'_freq']=np.array(f)
            data[label+'_el']=e
            data[label+'_n']=len(t)
            data[label+'_ohm']=z
            for trial,imp in [('full',[z,z,z]),('mixed',[0.,z,z]),('bare',None)]:
                cpu,wall=time.process_time(),time.perf_counter()
                y=reg.saved(t,A,e,f,imp)
                data[label+'_'+trial]=y
                stats.append([mode,label,len(t),trial,time.process_time()-cpu,time.perf_counter()-wall,
                              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
            x=data[label+'_full'][:,1:]
            y=data[label+'_mixed'][:,1:]
            print(mode,label,abs(db(y)-db(x)).max(),flush=True)
    with (HERE/f'metal_{mode}.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('method case triangles input cpu_s wall_s peak_MiB'.split())
        w.writerows(stats)
    np.savez_compressed(HERE/f'metal_{mode}.npz',**data)
if __name__=='__main__':run(sys.argv[1])
