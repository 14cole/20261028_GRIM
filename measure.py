"""Run one local measurement. Never starts a child, reads a queue or changes a checkout."""
import sys
from pathlib import Path
import argparse,os,json,platform,hashlib

def main():
    if not __debug__:raise RuntimeError('do not disable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path,help='tools/GHOST of a clean baseline export')
    p.add_argument('out',type=Path,help='scratch directory, one per worker budget')
    p.add_argument('case',choices='ramp strips fansmall loose cards fan'.split())
    p.add_argument('arm',choices=['stock','paired','light','dense'])
    p.add_argument('--threads',type=int,choices=[1,4],default=1)
    p.add_argument('--round',type=int,choices=[0,1,2,3],default=0)
    args=p.parse_args()
    root=args.root.resolve(strict=True)
    key,arm=args.case,args.arm
    if (key in ('cards','fan') and arm=='dense') or (args.round and arm=='dense'):
        p.error('dense only for small audit, round zero')
    here=Path(__file__).resolve().parent
    sys.path.insert(0,str(here))
    for name,digest in json.loads((here/'pins.json').read_bytes()).items():
        file=root/'ghost_backend'/name
        assert hashlib.sha256(file.read_bytes()).hexdigest()==digest,name
    d=args.out.resolve()/('workers'+str(args.threads))/key
    if root in d.parents or here in d.parents:p.error('use isolated output')
    d.mkdir(parents=True,exist_ok=True)
    tag=('time'+str(args.round) if args.round else '')+arm
    if list(d.glob(tag+'.*')) or list(d.glob(tag+'-x*')):p.error('occupied output, choose a new directory')
    if arm=='dense' and not all((d/(t+'.json')).exists() for t in ('stock','paired','light')):
        p.error('capture all three candidates before the reference')
    for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]=str(args.threads)
    os.environ['GHOST_KIT_ROOT']=str(root)
    os.environ['GHOST_2D_MIRROR_LU']='0'
    import sweep_case as trial
    import candidates
    import numpy,scipy
    if arm in ('paired','light'):candidates.install('together')
    if arm=='light':
        import memory
        memory.install('light')
    trial.entry(key,'dense' if arm=='dense' else 'stock',0,d,tag,args.threads)
    f=d/(tag+'.json')
    r=json.loads(f.read_bytes())
    r.update(arm=arm,events=candidates.events,platform=sys.platform,python=platform.python_version(),
             numpy=numpy.__version__,scipy=scipy.__version__)
    f.write_text(json.dumps(r,allow_nan=False)+'\n')
    if arm!='dense':
        joint=arm in ('paired','light') and key!='loose'
        assert r['backend']=='cpu_hmatrix' and len(r['parts'])==2
        assert all(x['shared_query_targets']==(2 if joint else 1) for x in r['parts'])
        if joint:assert r['events']['shared']>0
        if joint and arm=='light':assert r['events']['deferred']==r['events']['restored']==2
    print('seconds',r['seconds'],'peak MiB',r['peak'],'commit MiB',r['peak_commit'])
if __name__=='__main__':main()
