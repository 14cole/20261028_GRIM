from sem import *
import time,sys
path=here/'out'
jobs=[('A',3.),('B',1.),('C',2.5),('D',3.),('E',3.)]
jobs+= [(tag,float(f)) for tag,c in cases.items() for f in c[-1] if (tag,float(f)) not in jobs]
def filename(job,code):return path/(f'{job[0]}_{job[1]:g}_{code}.npz')
def generate(job,code):
    dst=filename(job,code)
    if not dst.exists():
        t=time.perf_counter()
        p,l=map(int,str(code))
        data=compute(cases[job[0]],job[1],p,l)
        print(job,code,data['unknowns'],round(time.perf_counter()-t,2),flush=True)
        np.savez(dst,**data)
def stats(a,b):
    err=a/b-1
    level=20*np.log10(np.abs(a/b))
    return np.array([np.max(np.abs(err),axis=1),np.max(abs(level),axis=1)]).T
def summary(job,a,b):
    d1=np.load(filename(job,a));d2=np.load(filename(job,b))
    s=[stats(d1[k],d2[k]) for k in ['filled','empty','plain']]
    print(job,a,b,'max relative and dB HH,VV (filled, empty, plain)',*[np.around(t,7).tolist() for t in s])
if __name__=='__main__':
    path.mkdir(exist_ok=True)
    for job in jobs:
        codes=list(map(int,sys.argv[1:])) or [43,54]
        for code in codes:generate(job,code)
        for a,b in zip(codes,codes[1:]):summary(job,a,b)
