"""Try to break each normalization using a different invariance."""
from motion import *
from fixes import planar
def run(method):
    data={}
    logs=[]
    R=Rotation.from_euler('z',33,degrees=True).as_matrix()
    for i in DIAG:
        xyz=rocket() if i==-1 else reg.fixture(i)[0]
        perm=np.random.default_rng(i+8300).permutation(len(xyz))
        alt,n=reg.flip_diagonals(xyz)
        norm=[]
        p=planar(m.to_axis_frame(xyz),norm)
        q=planar(m.to_axis_frame(alt),norm)
        assert np.array_equal(p,q)
        for tag,t,az in [('base',xyz,D),('flip',alt,D),('turn',xyz@R.T,D+33.),('shuffle',xyz[perm],D)]:
            if method!='pose' and tag in ('base','flip'):
                with np.load(HERE/f'{method}_motion.npz') as prior:
                    data[f'd{i}_{tag}']=prior[f'd{i}_{tag}'][0]
                continue
            st,start=time.process_time(),time.perf_counter()
            a,info=field(t,az,60.,[10.],method,False)
            data[f'd{i}_{tag}']=a[0]
            logs.append([i,tag,len(xyz),n,*norm,*info,time.process_time()-st,time.perf_counter()-start,
                          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
            print(method,i,tag,abs(db(a[0])-db(data[f'd{i}_base'])).max(),flush=True)
    with (HERE/f'cross_{method}.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case action triangles alternate_flips base_passes base_changes alt_passes alt_changes pieces traced tubes extent_m cpu_s wall_s peak_MiB'.split())
        w.writerows(logs)
    np.savez_compressed(HERE/f'cross_{method}.npz',**data)
if __name__=='__main__':run(sys.argv[1])
