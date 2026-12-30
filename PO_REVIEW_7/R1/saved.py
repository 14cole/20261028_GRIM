"""Check the in-memory results against the public estimator and reopened output."""
from mixed import *

def main():
    out={}
    with (OUT/'saved.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case triangles el_deg call cpu_s wall_s peak_MiB'.split())
        for name,t,el,f in [('picked',slot(),9.,3.387),('F',dict((k,t) for k,t,_ in bodies())['F'],8.,3.4)]:
            for label,ff in [('alone',[f]),('list',[f,7.])]:
                start=clock()
                out[name+'_'+label]=checks.saved(t,AZ,el,np.array(ff))[:,0]
                w.writerow([name,len(t),el,label,*elapsed(start)])
        for name,t,el,fs in cases():
            if name!='slot':continue
            z=np.full(len(fs),100.+80j)
            for label,hook in [('uniform',False),('mixed',False),('partition',True)]:
                if label!='uniform':z[0]=0.
                with (patch.object(ce,'__init__',by_metal) if hook else nullcontext()):
                    start=clock()
                    out[name+'_'+label]=checks.saved(t,AZ,el,fs,z)
                    w.writerow([name,len(t),el,label,*elapsed(start)])
    np.savez_compressed(OUT/'saved.npz',**out)
    for name in ['F','picked']:
        print(name,abs(db(out[name+'_list'])-db(out[name+'_alone'])).max())
    for name in ['mixed','partition']:
        print(name,abs(db(out['slot_'+name][:,1:])-db(out['slot_uniform'][:,1:])).max())
    origin()
if __name__=='__main__':main()
