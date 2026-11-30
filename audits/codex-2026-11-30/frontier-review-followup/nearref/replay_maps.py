"""Re-run the original unmodified direct-moment code in isolation without editing the source archive."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('repo',type=Path)
    p.add_argument('previous_multipole',type=Path)
    a=p.parse_args()
    out=HERE/'replayed-maps'
    out.mkdir(exist_ok=True)
    env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    with tempfile.TemporaryDirectory() as td:
        wd=Path(td)
        (wd/'proxy').mkdir()
        (wd/'local').mkdir()
        for name in ('proxy/direct_moments.py','local/shapes.py','local/near.geo'):
            shutil.copyfile(a.previous_multipole/name,wd/name)
        assert (wd/'local/near.geo').read_bytes()==(HERE/'near.geo').read_bytes()
        for n in (6,12,24,48):
            tm=time.monotonic()
            subprocess.run([sys.executable,str(wd/'proxy/direct_moments.py'),str(a.repo.resolve()),'near','19',str(n),'5'],env=env,check=True)
            stem=f'near-5-l19-s{n}-q32'
            for ext in ('.npz','.json'):
                shutil.copyfile(wd/'proxy/results'/(stem+ext),out/(stem+ext))
            (out/(stem+'.host.json')).write_text(json.dumps({'fresh_launch_seconds':time.monotonic()-tm},indent=2)+'\n')
