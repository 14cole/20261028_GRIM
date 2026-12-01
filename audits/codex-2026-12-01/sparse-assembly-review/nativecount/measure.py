"""Run Claude's original job and observe requested support and release quadrature separately."""
import argparse
from collections import Counter, defaultdict
import ctypes
import json
import os
from pathlib import Path
import runpy
import sys
import time

import numpy as np

p = argparse.ArgumentParser()
p.add_argument('mode', choices=['shipping','nested'])
p.add_argument('fixture')
p.add_argument('ghz')
p.add_argument('ppw')
p.add_argument('output', type=Path)
args=p.parse_args()
base=Path(__file__).resolve().parent
study=Path(os.environ['SPARSE_STUDY']).resolve()
sys.path[:0]=[str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'),str(study)]
from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import far
import nested

cpu = sorted(os.sched_getaffinity(0))
stats=defaultdict(Counter)
coverage={}
abi=Counter()
visits=[0]
query_rows=[]
np_far=operators._far_tile_numpy
native=far.far_block
near=operators._near_pair_blocks
extra_near=operators._sk_blocks_near_linear
c_function=far.library()
if c_function is None:
    raise RuntimeError('Release native far library unavailable')

def phase():
    return nested._PHASE[0] if nested.RECORDS else None

def in_build():
    return phase() not in (None, 'done', 'exhaustive_not_charged')

def section(k):
    return stats[(len(nested.RECORDS)-1,phase(),str(complex(k)))]

def mark(k,n,ii,jj):
    key=(len(nested.RECORDS)-1,str(complex(k)))
    if key not in coverage: coverage[key]=np.zeros((n,n),np.bool_)
    assert coverage[key].shape==(n,n)
    coverage[key][ii,jj]=True

def cfun(*a):
    status=c_function(*a)
    if in_build():
        n,m,q=a[:3]
        ptr=ctypes.cast(a[10],ctypes.POINTER(ctypes.c_uint8))
        mask=np.ctypeslib.as_array(ptr,(n*m,))
        used=int(np.count_nonzero(mask))
        c=section(complex(a[15],a[16]))
        c['abi_calls']+=1
        c['abi_rect_slots']+=n*m
        c['abi_active_far']+=used
        c['abi_node_pairs']+=used*q*q
        c['abi_failed']+=bool(status)
        abi['calls']+=1
        visits[0]+=used
    return status

def far_count(table,k,x,y,w,phi,nx,ny,mask,*a):
    v=native(table,k,x,y,w,phi,nx,ny,mask,*a)
    if in_build() and v is not None:
        loc=sys._getframe(1).f_locals
        c=section(k)
        ii,jj=np.nonzero(mask)
        c['wrapper_active_far']+=len(ii)
        c['wrapper_mirrored_far']+=len(ii) if loc['mirrored'] else 0
        c['wrapper_far_tiles']+=1
        c['q'+str(len(w))+'_far']+=len(ii)
        c['tile_rejected_other_routes']+=np.count_nonzero(loc['far_sym'] & ~(loc['eligible_ij'] | loc['eligible_ji']))
        c['tile_attenuation_omitted']+=np.count_nonzero(loc['far_sym'] & ~loc['far_eval'] & (loc['eligible_ij'] | loc['eligible_ji']))
        mark(k,len(loc['node_ids']),loc['obs_slice'][ii],loc['src_global'][jj])
    return v

def numpy_count(*a,**kw):
    if in_build():
        frame=sys._getframe(1).f_locals
        c=section(frame['k0'])
        c['numpy_far_tiles']+=1
        c['numpy_far_rect_slots']+=frame['any_far'].size
        c['numpy_far_eligible']+=np.count_nonzero(frame['any_far'])
    return np_far(*a,**kw)

def near_count(elements,ii,jj,k,*a,**kw):
    if in_build():
        c=section(k)
        c['near_calls']+=1
        c['near_pairs']+=len(ii)
        visits[0]+=len(ii)
        c['near_self']+=np.count_nonzero(ii==jj)
        mark(k,len(elements),ii,jj)
    return near(elements,ii,jj,k,*a,**kw)

def extra_count(*a,**kw):
    if in_build() and sys._getframe(1).f_code.co_name=='_assemble_multi':
        c=section(a[2])
        c['extra_near_D']+=1
        visits[0]+=1
        # D uses the opposite normal at the same ordered pair; no new physical pair.
    return extra_near(*a,**kw)
far.library=lambda:cfun
far.far_block=far_count
operators._far_tile_numpy=numpy_count
operators._near_pair_blocks=near_count
operators._sk_blocks_near_linear=extra_count

# Compare the support rectangle to actual per-k dispatch on each individual fetch.
original_fetch=nested._counted
def trace_fetch(self,rows,cols):
    before=visits[0]
    q=nested.RECORDS[-1]["phases"].get(phase(),{}).get("panel_pairs",0)
    result=original_fetch(self,rows,cols)
    q=nested.RECORDS[-1]["phases"][phase()]["panel_pairs"]-q
    query_rows.append((phase(),int(len(rows)),int(len(cols)),int(q),int(visits[0]-before)))
    return result
nested._counted=trace_fetch
out=args.output.resolve()
out.parent.mkdir(exist_ok=True,parents=True)
sys.argv=[str(study/'job.py'),args.mode,args.fixture,args.ghz,args.ppw,'fixed','1',str(out)]
started=time.perf_counter()
runpy.run_path(sys.argv[0],run_name='__main__')
ship=json.loads(out.with_suffix('.json').read_text())
assert ship['ok'],ship
assert len(ship['assemblies']) and sum(e['lists'] for e in ship['assemblies'])>0,ship
if not abi['calls']:
    raise AssertionError('No release C far mask was recorded.')
assert sum(v['abi_failed'] for v in stats.values())==0
assert sum(v['numpy_far_tiles'] for v in stats.values())==0
for v in stats.values():
    assert v['abi_active_far']==v['wrapper_active_far'],v
records=[dict(assembly=i,phase=p,k=k,**c) for (i,p,k),c in sorted(stats.items())]
distinct=[dict(assembly=i,k=k,panels=len(vals),distinct_pair_count=int(np.count_nonzero(vals))) for (i,k),vals in coverage.items()]
if query_rows:
    keys=sorted(set(x[0] for x in query_rows))
    data=np.array([(keys.index(t[0]),*t[1:]) for t in query_rows],dtype=np.int64)
    np.savez_compressed(out.with_suffix('.queries.npz'),values=data,phases=keys,columns=['phase','rows','cols','support','actual'])
summary=dict(by_phase_wavenumber=records,distinct=distinct,affinity=cpu,elapsed_instrumented_seconds=time.perf_counter()-started,main='394f782',claude='d633b9e',native_library=far._dll()._name)
out.with_suffix('.counts.json').write_text(json.dumps(summary,indent=2,default=lambda value:value.item())+'\n')
