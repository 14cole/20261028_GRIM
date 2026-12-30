"""Evaluate unchanged looks in separate and longer frequency lists."""
import csv
import time
import resource
import sys
from candidate import HERE, trial, checks
from experiments import geometry, carried, db, BLIND, OFFSETS, AZ, np, trial as earlier

OUT=HERE/'evidence'
OUT.mkdir(exist_ok=True)

def boxes(x,y,w,h,delta,lip,tilt,flip=True):
    left=checks.box([-x,0,h-lip],[0,w,h])
    right=checks.box([0,0,0],[y,w,h+delta],flip)
    t=np.concatenate([left,right])
    t[...,0]*=1+tilt*t[...,1]/w
    return t/1000.

# Dimensions in mm, z step is relative to the longer reach at the specified target GHz.
# The missing-contact control covers neither bracketing probe. It tests a limitation.
LIPS={
 'pilot':(200,170,110,60,1.,0.,3.4,40.,-.003834764831839),
 'D':(172,145,123,51,.68,.12,6.7,31.,-.001),
 'E':(261,227,183,49,.43,-.25,2.3,43.,-.002),
 'F':(174,119,102,73,.37,-.2,9.3,21.,0.),
 'G':(137,98,102,54,.45,.1,4.2,50.,.002),
 'between':(200,170,110,60,.6,0.,3.4,40.,7.5-8.838834764831839),
}

def cases():
    for family in BLIND:
        for offset in OFFSETS:
            t,f,el,r,h=geometry(family,offset)
            yield family+f'{offset:+}',t,f,el,AZ,[1.11,f],1,r,h
    for bounce in (1,None):
        yield 'R8_'+str(bounce or 'auto'),checks.boxes(.008835),3.4,40.,np.arange(0.,360.,2.),[1.,3.4],bounce,8.838834764831839,8.835
    for label,(x,y,w,h,lip,tilt,f,el,offset) in LIPS.items():
        r=100*checks.m.rungs_of([checks.m.C0/(f*1e9)])[0].max()
        step=8.835 if label=='pilot' else r+offset
        t=boxes(x,y,w,h,step,lip,tilt,label not in ('pilot','between'))
        az=np.arange(0.,360.,2.) if label=='pilot' else np.arange(0.,360.,5.)
        yield label,t,f,el,az,[1.,f],1,r,step
        if label=='D':
            yield 'D_more',t,f,el,az,[1.,1.8,3.,5.5,f],1,r,step

def run(mode):
    t0=time.perf_counter()
    start=time.process_time()
    def begin(path):
        fp=(OUT/f'{mode}_{path}.csv').open('w',newline='')
        return fp,csv.writer(fp,lineterminator='\n')
    rows,levels=begin('levels')
    fp,diag=begin('contact')
    levels.writerow(['case','mode','GHz','az_deg','el_deg','pol','base_dBsm','batch_dBsm','delta_dB','depth_dB'])
    diag.writerow(['case','mode','list_GHz','triangles','bounce','cutoff_mm','step_mm','seam_mm','lift_mm','cpu_s','elapsed_s','peak_MiB'])
    with fp,rows, (earlier(True,False) if mode=='round3' else trial(mode=='candidate')):
        for label,t,f,el,az,batch,bounce,r,h in cases():
            values=[]
            for freqs in ([f],batch):
                cpu,wall=time.process_time(),time.perf_counter()
                amp,edges=carried(t,az,el,freqs,bounce=bounce)
                elapsed,cost=time.perf_counter()-wall,time.process_time()-cpu
                z,x,_=edges.middle.T
                rim=(abs(x)<1e-10)&(abs(z-t[...,2].max())<1e-10)&(abs(edges.along[:,2])>.9999)
                w=edges.rungs[:,-1]
                length=edges.length[rim] @ edges.share[rim] @ w
                height=edges.low.height @ edges.low.share @ w
                diag.writerow([label,mode,'/'.join(map(str,freqs)),len(t),str(bounce or 'auto'),r,h,
                               length*1e3,height*1e3,cost,elapsed,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                values.append(db(amp[:,-1]))
            a,b=values
            assert a.shape==b.shape==(len(az),2)
            for (j,k),v in np.ndenumerate(a):
                levels.writerow([label,mode,f,az[j],el,('VV','HH')[k],v,b[j,k],b[j,k]-v,a[:,k].max()-v])
            rows.flush()
            fp.flush()
            print(label,mode,np.sum(abs(a-b)>3),np.max(abs(b-a)),flush=True)
    print(mode,'cpu_s',time.process_time()-start,'wall_s',time.perf_counter()-t0,flush=True)

if __name__=='__main__':
    run(sys.argv[1])
