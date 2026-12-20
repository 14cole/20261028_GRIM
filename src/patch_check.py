"""Apply the distributed native-only patch in a disposable tree and compare measured sources."""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
roots={name:Path(os.environ[name]).resolve() for name in ('BASE','F','Y','Q','L','B')}
kit=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
changed=['operators.py','assembly/native/near.py','assembly/native/near.c','assembly/native/build.py']
files=[Path('ghost_backend/twod')/name for name in changed]
scheduler=Path('ghost_backend/execution/frequency_sweep.py')
with tempfile.TemporaryDirectory() as scratch:
    d=Path(scratch)
    for path in files:
        (d/path.parent).mkdir(parents=True,exist_ok=True)
        shutil.copyfile(roots['BASE']/path,d/path)
    cmd=['git','-c','core.autocrlf=false','apply','-p3',str(kit/'native-p1.patch')]
    subprocess.run(cmd,cwd=d,check=True)
    assert all(sha(d/path)==sha(roots[a]/path) for a in ('L','B') for path in files)
    assert all(sha(roots['BASE']/scheduler)==sha(roots[a]/scheduler) for a in ('F','L'))
    assert all(sha(roots['Y']/scheduler)==sha(roots[a]/scheduler) for a in ('Q','B'))
    assert sha(roots['Y']/scheduler)!=sha(roots['BASE']/scheduler)
    assert sha(roots['Q']/files[0])==sha(roots['F']/files[0])
    assert sha(roots['BASE']/files[0])==sha(roots['Y']/files[0])
    paths=files+[scheduler,Path('ghost_backend/twod/assembly/native/libghost_near.so'),Path('ghost_backend/twod/assembly/near_arithmetic.so'),Path('ghost_backend/twod/assembly/near_research.py')]
    result={name:{str(p):sha(root/p) for p in paths if (root/p).is_file()} for name,root in roots.items()}
    (kit/'bench'/'source-hashes.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Patch and measured sources agree.')
