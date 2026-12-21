"""One launch per solve. Each dense run audits every saved arm with all rows."""
import json,time,sys,os
from pathlib import Path
study=Path(__file__).resolve().parent
sys.path.insert(0,str(study.parent/'lab'))
import large
from large import trial,np
import candidates
def trial_case(case,mode,tag,seed=0,threads=1):
    assert mode in ('base','dense','lean','adj','fuse','radial','combo','joint','dual','together')
    d=study/'work'/case
    d.mkdir(exist_ok=True,parents=True)
    assert not (d/(tag+'.json')).exists()
    if case in ('cards','shield15','skew3750','magnetic'):
        trial.specimen=large.shape
    elif case.startswith('fresh'):
        from transfer import heldout
        trial.specimen=heldout
    elif case.startswith('small'):
        import controls
        trial.specimen=lambda key:controls.control(key[5:])
    candidates.install(mode)
    if mode in ('radial','combo','together'):
        import radial
        radial.install()
    trial.entry(case,'dense' if mode=='dense' else 'stock',seed,d,tag,threads)
    report=json.loads((d/(tag+'.json')).read_bytes())
    report['events']=candidates.events
    report['arm']=mode
    if tag.startswith('time') and (d/(mode+'.json')).exists():
        original=json.loads((d/(mode+'.json')).read_bytes())
        for k in ('scene','n','seeds','fields','rhs','parts','quality','backend','events'):assert report[k]==original[k],k
    (d/(tag+'.json')).write_text(json.dumps(report,allow_nan=False)+'\n')
    print(case,tag,round(report['seconds'],3),report['events'],flush=True)
if __name__=='__main__':trial_case(*sys.argv[1:4],*[int(x) for x in sys.argv[4:]])
