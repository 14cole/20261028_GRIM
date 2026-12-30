"""Reproduce the source audit with the UT Austin license checked first."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
from urllib.parse import quote
from zipfile import ZipFile
import csv

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = ('https://raw.githubusercontent.com/UTAustinCEMGroup/AustinCEMBenchmarks/'
        '300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/')
PRIOR = ('https://raw.githubusercontent.com/14cole/20261028_GRIM/'
         '74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell/')
ALMONDS = 'Problem III-Almonds/Problem Set '
PLANES = 'Problem IV-PRIME Aircrafts/Problem Set '
FILES = dict(
    IIIA=(ALMONDS+'IIIA-PEC Almonds',
          '56515af537d976373fcebe41116cc0a1b713caca69f8bb69b147a97eb36b081c'),
    IVA=(PLANES+'IVA-PEC Closed-Duct PRIME Aircrafts',
         '9ff011525fa722eac45f803b477f7c5485995b1f691fcde859f6698f9f668b7e'),
    IVB=(PLANES+'IVB-Resin Closed-Duct PRIME Aircrafts',
         '2545067ef885f2998c0e656559593c145beca7f73fdfa9b88f143552b1911ac9'),
    IVC=(PLANES+'IVC-PEC Open-Duct PRIME Aircrafts',
         '8cf669ea7e2375928bd6702f03656d31c9eb0ce35def262ac95d48dc9f128638'))
SOLVER = {'independent.py':'41f7be3730f9bbf8c2c8261befa4abe0391ddb39ee538e341d1347f01e9da4a3',
          'kernel.cpp':'51c4e29b943158ac58bc30240e0edb444729a578ed9a8f3a2ce54221160de8a1'}


def fetch(url, name, digest):
    with urlopen(url, timeout=90) as response:
        data = response.read(500_000)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected content at {url}')
    Path(name).write_bytes(data)


def inputs():
    fetch(BASE+'LICENSE.txt', 'LICENSE.txt',
          'cbb390802ec61bf070d1bbfbdcd9051fbd842d9635739cd87b07a1d7b03036af')
    normalize = lambda p: ' '.join(Path(p).read_text().split())
    if normalize('LICENSE.txt') != normalize(HERE/'AUSTIN_LICENSE.txt'):
        raise ValueError('Check Austin license before copying')
    for name,(path,digest) in FILES.items():
        fetch(BASE+quote(f'{path}/{name}-Reference Data.zip'),name+'.zip',digest)
    for name,digest in SOLVER.items():
        fetch(PRIOR+name,name,digest)


def audit():
    out = {}
    with (HERE/'inventory.csv').open('w',newline='') as output:
        w = csv.writer(output,lineterminator='\n')
        w.writerow(['set','file','kind','rows','column_Hz','phi_step_deg','polarization'])
        for problem,(_,digest) in FILES.items():
            path = Path(problem+'.zip')
            assert sha256(path.read_bytes()).hexdigest() == digest
            with ZipFile(path) as archive:
                for name in sorted(archive.namelist()):
                    if not name.endswith('.txt'):
                        continue
                    m = np.loadtxt(archive.open(name))
                    kind = name.split('_')[0]
                    assert kind in ('meas.m1','meas.m2','meas.m3','ref')
                    n = 361 if kind == 'ref' else 721
                    assert m.shape == (n,4) and np.isfinite(m).all()
                    assert np.all(m[:,0] == m[0,0]) and np.all(m[:,1] == 90.)
                    np.testing.assert_array_equal(m[:,2], np.linspace(0.,180.,n))
                    pol = name.split('.')[-2] * 2
                    assert pol in ('HH','VV')
                    w.writerow([problem,name,'computed' if kind=='ref' else 'measured',
                                n,int(m[0,0]),m[1,2],pol])
                    if problem == 'IIIA':
                        key = (kind,name.split('.')[-3],pol)
                        assert key not in out
                        out[key] = (m[0,0]/1e9,m[::(n-1)//360,3])
    assert len(out)==24
    return out


if __name__=='__main__':
    inputs()
    audit()
