"""R5 fixed-frequency cuts and controls."""
from slot import *
def cuts():
    yield 'pilot',slot(),3.4,9.
    yield 'open',slot(upper=False),3.4,9.
    yield 'equal',slot(lower_step=5.),3.4,9.
    yield 'changed_A',slot(center=14,width=130,half=.8,flip=True),3.4,9.
    yield 'changed_B',slot(center=24,width=178,half=1.1),3.4,10.
    yield 'changed_C',slot(center=31,width=200,half=.7,flip=True),3.4,11.
def replay(mode):
    az=np.arange(0.,360.,5.)
    with (OUT/(mode+'.csv')).open('w') as fp,(OUT/(mode+'_cost.csv')).open('w') as g:
        levels=csv.writer(fp,lineterminator='\n')
        cost=csv.writer(g,lineterminator='\n')
        levels.writerow('case triangles GHz az_deg el_deg pol standalone_dBsm batch_dBsm delta_dB depth_dB'.split())
        cost.writerow('case triangles GHz el_deg frequencies lifts_mm cpu_s wall_s peak_MiB'.split())
        for name,t,f,el in cuts():
            results=[]
            for fs in ([f],[f,7.]):
                a,edges,c=run(t,az,el,fs)
                cost.writerow([name,len(t),f,el,'/'.join(map(str,fs)),'/'.join(map(str,edges.low.height*1000)),*c])
                results.append(a[:,0])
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
