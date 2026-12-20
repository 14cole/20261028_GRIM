"""One end-to-end timing per fresh process. No residual capture or dense-reference work."""
from pathlib import Path
import os,sys,json
import numpy as np
import model
from scenes import spec
from mono import mono
from probe import inputs
import selective
profiles={'pec':('metal','standard',1),'dense':('metal','dense',1),
          'parallel':('magnet','standard',4),'disjoint':('pair','standard',1),
          'nested':('grain','weighted',1),'coated':('coat','standard',4)}

def trial(tag,arm,rep):
    if tag in profiles:
        case,method,th=profiles[tag]
        n,f,_=spec[case]
        a,r=mono(case,n,f,np.arange(361.),method,'off' if method=='dense' else 'auto',th)
        key=Path('mono')/(case+'-'+method+'-base.json')
    else:
        assert tag.startswith('fit')
        n=int(tag[3:])
        selective.mode=arm
        a,r=model.run('grain','weighted',*inputs(n),n=n)
        key=Path('raw')/f'grain{n}-{arm}.json'
        if not key.exists():key=Path('refine')/f'grain{n}s0-{arm}.json'
    test=json.loads(key.read_text())
    assert r['gate'] and r['digest']==test['digest'],(tag,arm,rep)
    assert r.get('requests')==test.get('requests')
    r.update(profile=tag,arm=arm,trial=rep)
    if tag.startswith("fit") and int(rep)>3:
        rep=int(rep)-3
        tag="target"+tag[3:]
        r.update(profile=tag,trial=rep)
    with open(f'bench/{tag}-{arm}-{rep}.json','x') as f:json.dump(r,f,allow_nan=False)
    print(tag,arm,rep,round(r['seconds'],3),round(r['rss'],1),round(r['stages']['operators'],3),flush=True)
if __name__=='__main__':trial(sys.argv[1],sys.argv[2],int(sys.argv[3]))
