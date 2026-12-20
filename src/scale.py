"""Double panel counts, preserving shape generator, material and frequency. Reuse isolated worker."""
import json, os, sys, subprocess, tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
cases={'metal':(2.15,'automatic'),'pair':(1.45,'compressed'),'magnet':(1.56,'automatic')}

def call(root,case,multiplier,path,mode):
    sys.path.insert(0,str(here))
    import worker
    from scenes import geometry
    from unittest.mock import patch
    with patch.object(worker,'geometry',lambda b,name,n:geometry(b,name,n*multiplier)):
        worker.main(root,case,cases[case][0],mode,1,path)
    return json.loads(path.read_text())

def benchmark(main,native):
    trees={'main':main,'native':native}
    for rep,arms in enumerate([('native','main'),('main','native')],1):
        for case in cases:
            for arm in arms:
                name=f'scale-{case}-{rep}-{arm}'
                with tempfile.TemporaryDirectory() as tmp:
                    out=Path(tmp)/'job.json'
                    subprocess.run([sys.executable,'-IB',str(here/'scale.py'),'cell',trees[arm],case,str(out)],check=True)
                    result=json.loads(out.read_bytes())
                result.pop('values')
                result.update(arm=arm,rep=rep)
                with Path('bench',name+'.json').open('x') as stream:json.dump(result,stream)
                print(name,round(result['seconds'],3),result['gate'],result['field_sha'][:12],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='cell':
        call(Path(sys.argv[2]).resolve(),sys.argv[3],2,Path(sys.argv[4]),cases[sys.argv[3]][1])
    else:
        benchmark(*sys.argv[1:])
