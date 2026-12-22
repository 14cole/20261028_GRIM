from pathlib import Path
import sys,time,os,json
start=time.perf_counter()
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'pilot'))
import trial
def install(arm):
    if arm in ('joint','radial'):
        import radial
        radial.install()
    if arm in ('joint','stream'):
        import panels
        panels.install()
def main(key,mode,arm,tag,threads='1',seed='0'):
    assert arm in ('stock','joint','radial','stream')
    assert mode in ('auto','compressed','dense','ref')
    assert mode!='ref' or arm=='stock'
    install(arm)
    if key.startswith('fresh'):
        from transfer import heldout
        trial.specimen=heldout
    if key.startswith('cyl'):
        from circle import concentric
        trial.specimen=concentric
    if key in ('weak','ecc','stack','loss','extreme','core'):
        sys.path.insert(0,str(D.parent/'study'))
        sys.path.insert(0,str(D.parent/'exp'))
        from fixtures import variant
        trial.specimen=variant
    d=D/os.environ.get('G59_OUT','work')/key
    d.mkdir(exist_ok=True,parents=True)
    dst=d/(tag+'.json')
    assert not dst.exists()
    scope=trial.execution_scope
    def scoped(v,**kw):
        if mode!='ref':v['factorization']={'auto':'automatic','compressed':'compressed','dense':'dense'}[mode]
        return scope(v,**kw)
    trial.execution_scope=scoped
    trial.entry(key,'dense' if mode=='ref' else 'stock',int(seed),d,tag,int(threads))
    doc=json.loads(dst.read_bytes())
    doc.update(mode=mode,method=arm,process=time.perf_counter()-start,
        endpoint=dict(sys.modules['radial'].counter) if arm in ('joint','radial') else {},
        regular=dict(sys.modules['panels'].calls) if arm in ('joint','stream') else {})
    dst.write_text(json.dumps(doc,allow_nan=False)+'\n')
    print(tag,doc['endpoint'],doc['regular'],flush=True)
if __name__=='__main__':main(*sys.argv[1:])
