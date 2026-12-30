"""Fixed-frequency replay after the pilot sweep. Repeats are scored separately."""
from slot import *

def cuts():
    f=3.387
    t=slot()
    yield 'picked',t,[f,7.]
    yield 'lower',t,[1.1,f]
    yield 'both_ends',t,[1.1,2.5,f,7.,9.6]
    yield 'mirror',t*np.array([1.,-1.,1.]),[f,7.]
    yield 'diagonal',slot(flip=True),[f,7.]
    yield 'split',subdivide(t),[f,7.]

def subdivide(t):
    a,b,c=t.transpose(1,0,2)
    d,e,h=(a+b)/2,(b+c)/2,(c+a)/2
    return np.stack([[a,d,h],[d,b,e],[h,e,c],[d,e,h]],axis=1).transpose(2,1,0,3).reshape(-1,3,3)

def replay(mode):
    az=np.arange(0.,360.,5.)
    with (OUT/('selected_'+mode+'.csv')).open('w') as fp,(OUT/('selected_'+mode+'_cost.csv')).open('w') as g:
        levels=csv.writer(fp,lineterminator='\n')
        cost=csv.writer(g,lineterminator='\n')
        levels.writerow('case triangles GHz az_deg el_deg pol standalone_dBsm batch_dBsm delta_dB depth_dB'.split())
        cost.writerow('case triangles GHz el_deg frequencies lifts_mm cpu_s wall_s peak_MiB'.split())
        for name,t,batch in cuts():
            el=9.
            f=3.387
            results=[]
            for fs in ([f],batch):
                a,edges,c=run(t,az,el,fs)
                cost.writerow([name,len(t),f,el,'/'.join(map(str,fs)),'/'.join(map(str,edges.low.height*1000)),*c])
                results.append(a[:,fs.index(f)])
            a,b=results
            for (i,p),x in np.ndenumerate(a):
                levels.writerow([name,len(t),f,az[i],el,('VV','HH')[p],x,b[i,p],b[i,p]-x,a[:,p].max()-x])
            print(name,np.max(abs(a-b)),np.sum(abs(a-b)>3),flush=True)
            fp.flush();g.flush()
    origin()
if __name__=='__main__':
    mode=sys.argv[1]
    with (independent() if mode!='submission' else nullcontext()),(checked() if mode=='both' else nullcontext()):
        replay(mode)
