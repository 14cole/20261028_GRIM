"""Only the quadrature of near interactions between the two rectangles changes."""
from pathlib import Path
from time import perf_counter
import json,os,sys,subprocess
os.chdir(Path(__file__).resolve().parent)
for method,sub,depth,q,order,*face in [
 ('rcip',3,12,8,12),('rcip',3,12,8,24),('rcip',3,24,8,24),
 ('rcip',12,12,8,24),('rcip',32,12,8,24),('full',3,8,8,24),
 ('full',12,8,8,24),('rcip',40,15,10,24),
 ('rcip',3,12,8,24,32),('rcip',3,18,8,24,32),('rcip',3,12,8,0,32),('rcip',3,15,8,24,48),('ghost',3,0,0,0,32),('ghost',3,0,0,0,48)]:
    tag=f'twin5-{method}-s{sub}-d{depth}-q{q}-close{order}'
    if face: tag+='-face'+str(face[0])
    dest=Path('results')/tag
    if dest.with_suffix('.time.json').exists():continue
    t=perf_counter()
    proc=subprocess.run([sys.executable,'experiment.py','twin',method,str(sub),str(depth),str(q),'5',str(dest),'--cross-order',str(order),'--face-sub',str(face[0] if face else 0),*(['--checkout',sys.argv[1]] if method=='ghost' else [])],
                        env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1'),capture_output=True,text=True)
    dest.with_suffix('.log').write_text(proc.stdout+proc.stderr)
    dest.with_suffix('.time.json').write_text(json.dumps(dict(process_wall_s=perf_counter()-t,returncode=proc.returncode))+'\n')
    print(tag,proc.returncode,flush=True)
