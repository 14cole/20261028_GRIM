"""One solver run, with a separate dense residual observer in reference mode only."""
import sys,time,os
start=time.perf_counter()
from pathlib import Path
import json
from probe import ROOT
import trial
import numpy as np

def main():
    key,mode,method,tag=sys.argv[1:5]
    nth=int(sys.argv[5]) if len(sys.argv)>5 else 1
    assert mode in ('auto','compressed','reference','dense')
    assert method in ('base','radial')
    ref=mode=='reference'
    timed=tag.startswith('time')
    if method=='radial':
        import radial
        radial.install()
    if key.startswith('cyl'):
        from circle import concentric
        trial.specimen=concentric
    if key.startswith('fresh'):
        from transfer import heldout
        trial.specimen=heldout
    if key.startswith('warp'):
        from transfer import shape
        trial.specimen=shape
    d=ROOT/'work'/('run' if timed else 'check')/key
    d.mkdir(exist_ok=True,parents=True)
    kwargs={}
    opts=trial.automatic_options
    def options(_):
        return opts(5.0 if ref or mode=='dense' else 2.0)
    trial.automatic_options=options
    scope=trial.execution_scope
    def scoped(v,**kw):
        if not ref:v['factorization']={'auto':'automatic','compressed':'compressed','dense':'dense'}[mode]
        return scope(v,**kw)
    trial.execution_scope=scoped
    trial.entry(key,'dense' if ref else 'stock',0,d,tag,nth)
    path=d/(tag+'.json')
    record=json.loads(path.read_bytes())
    record.update(mode=mode,method=method,process=time.perf_counter()-start,
        pair_count=dict(radial.counter) if method=='radial' else {})
    if timed:
        source=ROOT/'work/check'/key/(mode+method+'.json')
        if method=='base' and mode=='compressed':source=source.with_name('stock0.json')
        control=json.loads(source.read_bytes())
        for k in ('scene','quality','backend','parts','fields','seeds','rhs','n'):
            assert record[k]==control[k],(k,tag,record[k],control[k])
    path.write_text(json.dumps(record,allow_nan=False))
    print(method,mode,record['backend'],record['pair_count'],record['fields'][:10],round(record['seconds'],3),flush=True)
if __name__=='__main__':main()
