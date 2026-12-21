"""Compact run inventory. Use on a completed private rerun from the study directory."""
from pathlib import Path
import ast,hashlib,json,platform,sys,subprocess
import numpy, scipy
from score import out,table,summarize
pilot=Path('../pilot')
def put(name,data):
    (out/(name+'.json')).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def summarize_tests():
    success={}
    for m in ['base','adj','lean','together','unit']:
        lines=(Path('logs')/('suite-'+m)).read_text().splitlines()
        n,f,e,s=map(int,next(a for a in lines if a.startswith('counts ')).split()[1:])
        assert n==(3 if m=='unit' else 188) and not f+e+s and 'OK'in lines
        success[m]=dict(passed=n,failures=f,errors=e,skips=s,
                        events=ast.literal_eval(next(a for a in lines if a.startswith('events '))[7:]))
    put('tests',success)

if __name__=='__main__':
    summarize_tests()
    libs=sorted((pilot/'main/tools/GHOST/ghost_backend/twod/assembly/native').glob('*.so'))
    put('host',dict(python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
        arch=platform.machine(),kernel=platform.release(),gcc=subprocess.check_output(['gcc','-dumpfullversion'],text=True).strip(),
        cpu=next(l.split(':')[-1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()if l.startswith('model name')),
        sha256={p.name:digest(p) for p in libs+[pilot/'libmoments.so']}))
    put('families',summarize())
    for name in ('audits','scale','stress'):
        result=[]
        for row in table(name):
            k,a=row['key'],row['arm']
            rec=json.loads((Path('work')/k/(a+'.json')).read_bytes())
            assert rec['fields']==row['fields'] and rec['mesh']==row['mesh']
            result.append(dict(key=k,arm=a,rep=rec['rep'],threads=rec['threads'],backend=rec['backend'],
                        quality=rec['quality'],seeds=rec['seeds'],events=rec['events'],
                        rhs=[b['b']for b in rec['batches']],solution=[b['x']for b in rec['batches']]))
        put('manifest-'+name,result)
