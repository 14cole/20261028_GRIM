"""One isolated end-to-end measurement. The direct arm always calls unmodified main."""
from pathlib import Path
import os,sys,json
import numpy as np
import model
from ghost_backend.twod.assembly import kernels as K
import spectrum as sp
profiles={
 'typical':('magnet','standard',1,361,1),
 'metal':('metal','standard',2,3601,1),
 'poly':('curved2','standard',3,1441,1),
 'dense':('magnet','dense',40,2161,1),
 'parallel':('metal','standard',4,3601,4),
 'nested':('shell','weighted',2,2161,1),
}
def work(tag,arm,rep):
    case,mode,columns,n,threads=profiles[tag]
    z=json.load(open('raw/'+case+'-points.json'))['roots'][0]
    inc=np.arange(columns)*360/columns+z['inc']
    inc=inc%360
    obs=np.mod(z['obs']+np.arange(n-1)*360/(n-1),360.)
    obs=np.r_[obs,z['obs']+.003]
    if arm=='spectral':K.farfield=sp.spectral
    a,r=model.run(case,mode,inc,obs,threads=threads,rhs='auto')
    assert r['gate']
    assert (arm=='spectral')==bool(sp.trace)
    pref='timing/'+tag+'-'+arm
    save=pref+'.npy'
    if rep==1:np.save(save,a,allow_pickle=False)
    r.update(arm=arm,trial=rep,profile=tag,trace=sp.trace)
    with open(pref+'-'+str(rep)+'.json','x') as f:json.dump(r,f,indent=1,allow_nan=False)
    print(tag,rep,arm,round(r['seconds'],3),round(r['rss'],1),round(r['stages']['far_field'],3),flush=True)
if __name__=='__main__':work(sys.argv[1],sys.argv[2],int(sys.argv[3]))
