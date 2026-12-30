"""The solver is loaded from the scratch archive. No GRIM code is written."""
from cases import *
from trial import old,m,settings,body,HERE
import sys,time,resource,csv
from scipy.spatial.transform import Rotation

def solve(method):
    np.testing.assert_array_equal(F,old.F)
    np.testing.assert_array_equal(AZ,old.AZ)
    assert EL==old.EL
    turn=Rotation.from_euler('z',33,degrees=True).as_matrix()
    data={}
    with settings(method),(HERE/f'{method}_cost.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('group case method transform family nose triangles solids irregular pieces traced tubes most_bounces cpu_s wall_s peak_MiB'.split())
        for i in jobs(method):
            t,_,_,_,meta=old.fixture(i)
            for label,xyz,az in [('base',t,AZ),('mirror',t*[-1,1,1],180-AZ),('turn',t@turn.T,AZ+33),
                                  ('cycle',np.roll(t,1,axis=1),AZ)]:
                start,wall=time.process_time(),time.perf_counter()
                b=body(xyz,method)
                data[f'{i}_{label}']=old.fields(b,az,F)
                writer.writerow([group(i),i,method,label,meta['family'],meta['nose'],len(t),meta['solids'],
                     meta['irregular'],len(b._corners),len(b._traced),len(b._bounces.corners),
                     max(b.most_bounces),time.process_time()-start,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                del b
            fp.flush()
            print(method,i,*[abs(20*np.log10(abs(data[f'{i}_{test}']/data[f'{i}_base']))).max() for test in ACTIONS[1:]],flush=True)
    np.savez_compressed(HERE/f'{method}.npz',**data)
    old.origin()

if __name__=='__main__':
    assert sys.argv[1] in METHODS
    solve(sys.argv[1])
