"""Single fresh-process solve. The dense arrays are isolated per mesh."""
import os,sys,json,io,contextlib
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from cases import cases,driver

for key in ('lobes0','skew2'):
    desc=cases[key].split(',')
    desc[0]=str(2*int(desc[0]))
    cases[key+'fine']=','.join(desc)

def run(key,arm,fold,tmp,trial):
    path=Path(tmp)
    if fold=='trace':
        from trace37 import instrument
        rows=instrument(driver,arm,path)
    def install(hm,rule,seed):
        hm.secrets=SimpleNamespace(randbits=lambda n:seed)
        os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if arm=='W' else 'standard'
        if arm not in ('dense','stock','W'):
            from allocate import change
            return change(hm,arm)
        return []
    driver.install=install
    if fold!='time':
        cmp=driver.compare
        def save(x,y):
            np.save(path/(arm+'-output'),x)
            return cmp(x,y)
        driver.compare=save
    with contextlib.redirect_stdout(io.StringIO()) as output:
        driver.run(cases[key],arm,'time' if fold=='time' else 'audit',key,tmp,trial)
    data=json.loads(output.getvalue())
    del data['extra']
    assert data['backend']==('cpu_hmatrix' if arm!='dense' else data['backend'])
    if fold=='trace':
        data.update(trace=rows,fold=fold)
        if arm!='dense':
            f=np.load(path/(arm+'-output.npy'))
            y=np.load(path/'fields.npy')
            for j,info in enumerate(rows):
                x=(f[:,j]-y[:,j])/abs(y[:,j]).max()
                info['at_peak']=[float(x[info['peak']].real),float(x[info['peak']].imag)]
                for tag in ("pred","parts"):
                    info[tag+"_vs_obs"]=float(abs(x-np.load(path/f"{tag}{j}.npy")).max())
    print(json.dumps(data,allow_nan=False,separators=(',',':')))
if __name__=='__main__':run(*sys.argv[1:])
