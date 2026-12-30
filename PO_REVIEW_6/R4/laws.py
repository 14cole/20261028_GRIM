"""Repeat the original transformed fields. Preserve unnormalized complex amplitudes."""
from contextlib import nullcontext
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import pdist
from survey import *
from constants import *
import ties

def fields(b,az,f,z=None):
    az=az%360.
    order=np.argsort(az)
    d,P=radar_frame_basis(az[order],[EL],90.)
    y=b.fields(d,f,impedance=None if z is None else np.full(len(f),z),workers=1)
    H=y[:,:,[0,2,2,1]].reshape(len(az),len(f),2,2)
    return np.einsum('nai,nfab,nbi->nfi',P,H,P)[np.argsort(order)]

def start():return time.process_time(),time.perf_counter()

def run(i,method,logger,data):
    t,_,_,_,meta=fixture(i)
    def go(label,xyz,az,f,extra=False):
        cpu,wall=start()
        shape=m.MeshShape(m.to_axis_frame(xyz))
        assert not shape.open_part_count
        actual=shape.extent
        if method in ('diameter','both','quartered'):
            v=np.unique(xyz.reshape(-1,3),axis=0)
            shape.extent=pdist(v).max()
        uncapped=method in ('separate','both','quartered')
        ties.COUNTS.clear()
        with (patch.object(m.MeshBody,'_cells_for',lambda *args:None) if uncapped else nullcontext()), \
             (patch.object(m,'_split',ties.split) if method=='quartered' else nullcontext()):
            b=m.MeshBody(shape)
        if method=='quartered':
            assert len(ties.COUNTS)==3
            data[f'{i}_{label}_counts']=np.asarray(ties.COUNTS)
        key=f'{i}_{label}'
        data[key]=fields(b,az,f)
        logger.writerow([i,meta['family'],meta['nose'],len(t),meta['solids'],meta['irregular'],method,label,
               actual,shape.extent,len(b._corners),len(b._traced),len(b._bounces.corners),
               time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
        if label!='scale' and method=='stock':
            with patch.object(b,'_bounces',None):
                data[key+'_one']=fields(b,az,f)
        if extra:
            data[f'{i}_z']=fields(b,az,f,Z)
            data[f'{i}_inv']=fields(b,az,f,1/Z)
    a=AZ
    go('base',t,a,F,extra=method=='stock')
    go('mirror',t*[-1,1,1],180.-a,F)
    go('turn',t@Rotation.from_euler('z',33,degrees=True).as_matrix().T,a+33,F)
    if method=='stock':
        go('scale',2*t,a,F/2)
    def delta(label):
        return abs(20*np.log10(abs(data[f'{i}_{label}']/data[f'{i}_base']))).max()
    print(i,method,delta('mirror'),delta('turn'),flush=True)

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('stock','separate','diameter','both','quartered')
    data={}
    started=start()
    with (HERE/(mode+'_cost.csv')).open('w') as fp:
        logger=csv.writer(fp,lineterminator='\n')
        logger.writerow('case family nose triangles solids irregular method direction extent_m used_m pieces traced tubes cpu_s wall_s peak_MiB'.split())
        for i in (ORIGINAL+NEW if mode=='stock' else (39,78,1043,1089)):
            run(i,mode,logger,data)
            fp.flush()
    np.savez_compressed(HERE/(mode+'.npz'),**data)
    print(mode,*[a-b for a,b in zip(start(),started)],flush=True)
    np.savez_compressed(HERE/(mode+'_run.npz'),cpu_s=time.process_time()-started[0],wall_s=time.perf_counter()-started[1],
                        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    origin()
