"""Run after cluster.py in the same environment. Linux reports peak process RSS."""
from cluster import FREQ,AZ,RADII,setup,tdiag,resource
import tempfile
import subprocess
import sys
import csv
from time import perf_counter
import numpy as np

LABELS = ['PEC','Z0.35']

def worker(L,target):
    t0=perf_counter()
    fields=np.empty((2,len(FREQ),2,len(AZ)),complex)
    pod=max(2,L-2)
    for fi,f in enumerate(FREQ):
        sw,inc,out,U,opt=setup(f,L)
        i=np.where((sw.pidx==0)|(sw.l<=pod))[0]
        for zi,z in enumerate([0,.35]):
            a=np.sqrt(tdiag(opt['k0']*RADII[sw.pidx[i]],sw.l[i],sw.pol[i],z))
            A=np.eye(len(a)) - a[:,None]*U[np.ix_(i,i)]*a
            J=np.linalg.solve(A,a[:,None]*inc[i])*a[:,None]
            fields[zi,fi]=np.einsum('ij,ji->i',out[:,i],J).reshape(-1,2).T.conj()
            del A,J
        del inc,out,U,sw
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024 if sys.platform.startswith('linux') else float('nan')
    np.savez(target,N=len(i),pod=pod,rss=rss,seconds=perf_counter()-t0,fields=fields)

def sweep():
    ref=np.stack([np.load(name+'.npz')['0123'] for name in ['cluster','cluster_z']])
    db=20*np.log10(abs(ref))
    down=db.max(axis=-1,keepdims=True)-db
    with tempfile.TemporaryDirectory() as temp,open('coarse_looks.csv','w',newline='') as rows,open('coarse_summary.csv','w',newline='') as summary:
        wr=csv.writer(rows)
        sw=csv.writer(summary)
        wr.writerow(['Z','GHz','pol','az_deg','body_order','pod_order','ref_dBsm','dB_down','error_dB'])
        sw.writerow(['Z','GHz','body_order','pod_order','unknowns','matrix_MiB','run_RSS_MiB','run_seconds','Nlooks','Nwithin3','median_abs_dB','max_abs_dB'])
        for L in range(3,10):
            target=temp+"/trial.npz"
            subprocess.run([sys.executable,__file__,str(L),target],check=True)
            with np.load(target) as a:
                err=20*np.log10(abs(a['fields']/ref))
                N=int(a['N'])
                pod=int(a['pod'])
                for zi,z in enumerate(LABELS):
                    for fi,f in enumerate(FREQ):
                        e=abs(err[zi,fi])
                        sw.writerow([z,f,L,pod,N,round(16*N*N/2**20,4),round(float(a['rss']),1),round(float(a['seconds']),2),e.size,int((e<=3).sum()),round(np.median(e),5),round(e.max(),5)])
                        for p,pol in enumerate(['VV','HH']):
                            for az in AZ:
                                ix=(zi,fi,p,az)
                                wr.writerow([z,f,pol,az,L,pod,round(db[ix],6),round(down[ix],6),round(err[ix],6)])

if __name__=='__main__':
    if len(sys.argv)>1:
        worker(int(sys.argv[1]),sys.argv[2])
    else:
        sweep()
