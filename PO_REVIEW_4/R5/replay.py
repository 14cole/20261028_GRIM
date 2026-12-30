"""Apply R1 then a visibility change to isolated copies of the source and rescore."""
import csv
from pathlib import Path
import sys, time, resource, tempfile
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
R1=HERE.parent/'R1'
sys.path.insert(0,str(R1))
import candidate
from shadow import wall, carried, db, np, checks
from fields import cases

def both():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        (folder/'cutoff.patch').write_bytes((R1/'cutoff.patch').read_bytes()+(HERE/'split.patch').read_bytes())
        with patch.object(candidate,'HERE',folder):
            return candidate.separate()

Combined=both()

def grids():
    for blocked in (False,True):
        for el in [28.,50.,8.]:
            yield 'blocked' if blocked else 'clear',wall(blocked),el
    for i,(low,high) in enumerate([
        ([-.092,-.008,.08],[-.061,.037,.142]),
        ([-.036,.045,.087],[-.014,.106,.107]),
        ([.033,.026,.09],[.075,.069,.13])]):
        t = np.concatenate((wall(False),checks.box(low,high,True)))
        for el in (16.,37.,61.):
            yield 'hold'+str(i),t,el

def run(extended):
    mode='combined' if extended else 'cutoff'
    az=np.arange(0.,360.,5.)
    with patch.object(checks.m,'Joints',Combined if extended else candidate.Changed), (HERE/'evidence'/f'{mode}.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('case triangles GHz az_deg el_deg pol base_dBsm batch_dBsm delta_dB depth_dB cpu_s wall_s peak_MiB'.split())
        for label,t,el in grids():
            cpu,walltime=time.process_time(),time.perf_counter()
            a,b=[db(carried(t,az,el,f)[0][:,-1]) for f in ([3.4],[1.,3.4])]
            elapsed=time.perf_counter()-walltime
            cost=time.process_time()-cpu
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
            for (i,k),v in np.ndenumerate(a):
                writer.writerow([label,len(t),3.4,az[i],el,('VV','HH')[k],
                                 v,b[i,k],b[i,k]-v,a[:,k].max()-v,cost,elapsed,rss])
            print(mode,label,el,np.max(abs(a-b)),(abs(a-b)>3).sum(),flush=True)
            fp.flush()

def rerun():
    with patch.object(checks.m,'Joints',Combined), (HERE/'evidence'/'previous.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('case GHz az_deg el_deg pol base_dBsm batch_dBsm delta_dB depth_dB'.split())
        for label,t,f,el,az,batch,bounce,r,h in cases():
            a,b=[db(carried(t,az,el,fs,bounce=bounce)[0][:,-1]) for fs in ([f],batch)]
            for (i,k),v in np.ndenumerate(a):
                writer.writerow([label,f,az[i],el,('VV','HH')[k],v,b[i,k],b[i,k]-v,a[:,k].max()-v])
            print(label,np.max(abs(a-b)),flush=True)

if __name__=='__main__':
    if sys.argv[1]=='previous':rerun()
    else:run(sys.argv[1]=='combined')
