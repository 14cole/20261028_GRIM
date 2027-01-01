"""Run review sweeps in separate processes. Keep fields and telemetry together."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib

import numpy as np

from .vehicles import WORK,CONTROLS,FINE,archive_order,grid_digest


def validate_file(path,f):
    sys.path.insert(0,str(Path('../..').resolve()))
    from GRIM_Backend.datasets.grid import RcsGrid
    grid = RcsGrid.load(str(path))
    np.testing.assert_array_equal(f,archive_order(grid._complex))
    np.testing.assert_allclose(grid.rcs_power,4.*np.pi*abs(grid._complex)**2)


def send(tag,row,f):
    packet = json.dumps(row,allow_nan=False,separators=(',',':')).encode()+b'\n'
    if f is not None:
        packet += np.ascontiguousarray(f,dtype='<c16').tobytes()
    txt = base64.b64encode(zlib.compress(packet)).decode('ascii')
    for i,j in enumerate(range(0,len(txt),1800)):
        print(f'FW_VEH {tag} {i} {txt[j:j+1800]}',flush=True)


def receive(path):
    blocks = {}
    for line in path.read_text(encoding='utf8').splitlines():
        if 'FW_VEH ' not in line:
            continue
        name,num,data = line.split('FW_VEH ',1)[1].split()
        part = blocks.setdefault(name,[])
        if int(num)!=len(part):
            raise ValueError('Unordered or missing package')
        part.append(data)
    if not blocks:
        raise ValueError(f'No measurements in {path}')
    for name,parts in blocks.items():
        raw = zlib.decompress(base64.b64decode(''.join(parts),validate=True))
        header,payload = raw.split(b'\n',1)
        row = json.loads(header)
        if name!=row['tag'] or Path(name).name!=name:
            raise ValueError('Measurement identity mismatch')
        f = None
        if row['case']=='solved':
            f = np.frombuffer(payload,dtype='<c16').reshape(row['looks'],4)
            if grid_digest(f)!=row['sha256'] or not np.isfinite(f).all():
                raise ValueError('Corrupt measurement')
        yield name,row,f


def run(tags):
    WORK.mkdir(exist_ok=True,parents=True)
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    for tag in tags:
        print('Timing '+tag,flush=True)
        r = subprocess.run([sys.executable,'-m','checks.vehicles',tag],check=True,
                           env=env,stdout=subprocess.PIPE,text=True)
        row = json.loads(r.stdout)
        f = None
        if row['case']=='solved':
            f = np.load(WORK/(tag+'.npy'),allow_pickle=False)
            validate_file(WORK/(tag+'.grim'),f)
            row['loaded'] = True
        else:
            print(row['reason'],flush=True)
        (WORK/(tag+'.json')).write_text(json.dumps(row,allow_nan=False)+'\n',encoding='utf8')
        send(tag,row,f)


if __name__=='__main__':
    names = sys.argv[1:]
    if names==['review']:
        names = list(CONTROLS)
    if names==['fine']:
        names = list(FINE)
    if not names:
        raise SystemExit('Supply review or the run identifiers')
    run(names)
