"""Independently count executed C loop bodies and kernel calls on randomized release-ABI tiles."""
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import numpy as np

root=Path(os.environ['GRIM_ROOT'])/'tools/GHOST'
sys.path.insert(0,str(root))
from ghost_backend.twod.assembly.native import far
here=Path(__file__).resolve().parent
path=Path(far.__file__).with_suffix('.c')
source=path.read_text()
def insert_once(original,old,new):
    assert original.count(old)==1
    return original.replace(old,new)
temp_source=insert_once(source,'typedef struct {',
'''static int64_t pairs = 0;
static int64_t evaluations = 0;
EXPORT int64_t read_pairs(void) { return pairs; }
EXPORT int64_t read_evaluations(void) { return evaluations; }
typedef struct {''')
temp_source=insert_once(temp_source,'if (!far[pair]) continue;', 'if (!far[pair]) continue;\n            ++pairs;')
temp_source=insert_once(temp_source,'if (kernel(&table, dist, &hint, value))', '++evaluations;\n                    if (kernel(&table, dist, &hint, value))')
rng=np.random.default_rng(67319)
rows=[]
with tempfile.TemporaryDirectory() as td:
    source_path=Path(td)/'far.c'
    source_path.write_text(temp_source)
    dll=Path(td)/'instrumented.so'
    subprocess.run(['cc','-std=c99','-O3','-ffp-contract=off','-shared','-fPIC',str(source_path),'-o',str(dll),'-lm'],check=True)
    audit=ct.CDLL(str(dll));release=far.library()
    audit.ghost_far_block.argtypes=release.argtypes
    audit.read_pairs.restype=audit.read_evaluations.restype=ct.c_int64
    tot,dists=0,0
    for q in (2,4,8):
      for width in (2,3,4):
       for occupancy in (0.,.14,.72,1.):
        n,m=11,9
        geo=[rng.uniform(-.3,.3,(n,q,2)),rng.uniform(1.5,2.,(m,q,2)),rng.random(q),rng.random((q,width)),
             rng.random((n,2)),rng.random((m,2)),(rng.random((n,m))<occupancy).astype('uint8')]
        bounds=np.array([.0001,1.,4.]);coef=rng.uniform(-1,1,(2,3,4))
        ptr=lambda a:a.ctypes.data
        args=[n,m,q,width,*map(ptr,geo),1,1,1,1,31.,-.1,len(bounds)-1,ptr(bounds),2,ptr(coef)]
        shape=(3,width**2,n,m)
        ref=np.zeros(shape,np.complex128);got=np.zeros_like(ref)
        assert release(*args,*map(ptr,ref))==0 and audit.ghost_far_block(*args,*map(ptr,got))==0
        assert np.array_equal(ref,got)
        mask=int(np.count_nonzero(geo[-1])); tot+=mask;dists+=mask*q*q
        assert (audit.read_pairs(),audit.read_evaluations())==(tot,dists)
        rows.append(dict(order=q,width=width,occupancy=occupancy,active_mask=mask,loop_total=tot,kernel_total=dists,bitwise_match=True))
record=dict(release_source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),native_sha256=hashlib.sha256(Path(far._dll()._name).read_bytes()).hexdigest(),compiler=subprocess.check_output(['cc','-dumpfullversion'],text=True).strip(),cases=rows)
(here/'results/c-loop.json').write_text(json.dumps(record,indent=2)+'\n')
print('C probe counters:',sum(r['active_mask'] for r in rows),rows[-1]['kernel_total'],'on',len(rows),'tiles')
