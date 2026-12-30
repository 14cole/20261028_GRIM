"""Sensitivity of GRIM demo mesh results to the direct-facet boundary model only."""
from pathlib import Path
import sys,tempfile,resource,time
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R9'))
from angle import trial,options,EX,FREQ,COATS,coated_skin,estimate_body_from_mesh
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv

AZ=np.arange(0,360,5)
def run():
    options.fresh_cpu_budget=lambda **kw:1
    with tempfile.TemporaryDirectory() as tmp:
        for coat in COATS:
            for case,fn in [('stock',coated_skin.facet_return),('trial',trial(coat))]:
                t=time.perf_counter()
                path=Path(tmp)/(coat+case+'.grim')
                stock=coated_skin.facet_return
                # Restrict substitution to the direct facet term, preserving the edge model.
                def dispatch(*args):
                    return (fn if sys._getframe(1).f_code.co_name=='_some' else stock)(*args)
                with patch.object(coated_skin,'facet_return',dispatch):
                    meta=estimate_body_from_mesh(EX/'rocket.exo',units='inches',output_grim=path,
                          coating=EX/(coat+'_100mil.csv'),azimuths_deg=AZ,elevations_deg=[0],
                          frequencies_ghz=FREQ)
                with np.load(meta['output']) as z:
                    np.save(HERE/f'{coat}_{case}.npy',z['rcs_complex'][:,0,:,:2])
                print(coat,case,meta['triangle_count'],time.perf_counter()-t,
                      resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,flush=True)

def report():
    rows=[];counts=[]
    for coat in COATS:
        x,y=[10*np.log10(4*np.pi*abs(np.load(HERE/f'{coat}_{case}.npy'))**2+1e-100)
             for case in ['stock','trial']]
        depth=x.max(axis=0,keepdims=True)-x
        fig,ax=plt.subplots(4,5,figsize=(17,9),layout='constrained',sharex=True)
        for i,j,p in np.ndindex(x.shape):
            at=i,j,p
            rows.append([coat,FREQ[j],AZ[i],0,['VV','HH'][p],x[at],y[at],y[at]-x[at],depth[at]])
        for p,pol in enumerate(['VV','HH']):
            for j,f in enumerate(FREQ):
                a,b=ax[2*p,j],ax[2*p+1,j]
                u,v=x[:,j,p],y[:,j,p]
                a.set_title(f'{pol}   {f:g} GHz')
                a.plot(AZ,u,label='Stock',lw=1.3)
                a.plot(AZ,v,label='Trial',lw=1,ls='--')
                if not j:
                    a.set_ylabel('Level (dBsm)')
                    b.set_ylabel('Change (dB)')
                    a.legend(fontsize=7)
                b.plot(AZ,v-u,color='#8e3854')
                b.axhspan(-3,3,color='#92b8c3',alpha=.18)
                if p:b.set_xlabel('Azimuth (degrees)')
            for lo,hi in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                valid=(depth[:,:,p]>=lo)&(depth[:,:,p]<hi)
                counts.append([coat,pol,lo,hi,valid.sum(),((abs(x-y)[:,:,p]>3)&valid).sum()])
        fig.savefig(HERE/(coat+'.png'),dpi=130)
        plt.close(fig)
    for file,header,data in [('levels','material GHz az el pol stock_dBsm trial_dBsm delta_dB depth_dB',rows),
                              ('depth','material pol low high n over3',counts)]:
        with (HERE/(file+'.csv')).open('w') as stream:
            w=csv.writer(stream,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(data)
if __name__=='__main__':
    if '--report' not in sys.argv:run()
    report()
