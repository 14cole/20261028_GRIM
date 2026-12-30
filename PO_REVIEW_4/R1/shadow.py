"""Residual test. Add a blocker to a joint reached only by the longer wavelength."""
import csv
from fields import HERE, checks, boxes, trial, carried, db, np

def wall(blocked):
    t = boxes(200,170,110,60,13.,60.,0.,False)
    if blocked:
        t = np.concatenate((t,checks.box([-.065,.01,.089],[-.04,.066,.132])))
    return t

def run():
    az = np.arange(0.,360.,5.)
    with (HERE/'evidence/shadow.csv').open('w') as fp:
        writer = csv.writer(fp,lineterminator='\n')
        writer.writerow('mode blocked triangles GHz az_deg el_deg pol base_dBsm batch_dBsm delta_dB depth_dB'.split())
        for mode in ['stock','candidate']:
            with trial(mode=='candidate'):
                for blocked in (False,True):
                    t = wall(blocked)
                    for el in [28.,50.,8.]:
                        a,b = [db(carried(t,az,el,f)[0][:,-1]) for f in ([3.4],[1.,3.4])]
                        for (i,k),v in np.ndenumerate(a):
                            writer.writerow([mode,int(blocked),len(t),3.4,az[i],el,('VV','HH')[k],
                                             v,b[i,k],b[i,k]-v,a[:,k].max()-v])
                        print(mode,blocked,el,np.max(abs(a-b)),flush=True)

if __name__=='__main__':
    run()
