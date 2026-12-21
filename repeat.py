"""Check repeated pool creation over the lifetime of one Linux client."""
import os, sys, gc, threading, json, hashlib
from pathlib import Path
import multiprocessing as mp
import numpy as np
from shapes import geometry
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options
from ghost_backend.twod import solver
from verify_sources import verify

def check(label):
    verify(label)
    root=Path(fs.__file__).resolve().parents[2]
    assert root==Path(label).resolve()
    g,folder,units=geometry(root,'notch')
    for s in g['segments']:s['properties'][1]='12'
    opts=dict(automatic_options(3.),mesh_strategy='global',basis_order=1,assembly_threads=1,blas_threads=1)
    args=dict(geometry_snapshot=g,material_base_dir=folder,geometry_units=units,
              elevations_deg=list(range(361)),frequencies_ghz=[.35,.53],
              compute_condition_number=True,strict_quality_gate=True)
    records=[]
    for i in range(8):
        events=[]
        args['progress_callback']=None if i%2 else lambda done,total,msg: events.append((done,total))
        result=fs.compute_parallel(solver.solve_monostatic_rcs_2d,args,None,None,opts,'double',False,2,3.)
        assert result['completed']==[.35,.53] and not result['pending']
        assert result['details']['maximum_active_workers']==2
        fields=[complex(s['rcs_amp_real'],s['rcs_amp_imag']) for f in result['completed']
                for s in result['unsaved'][f]['samples']]
        assert len(fields)==1444
        if i%2: assert not events
        else: assert events[-1]==(2000,2000)
        assert not mp.active_children()
        del result
        gc.collect()
        for t in threading.enumerate():
            if t is not threading.main_thread(): t.join(1.)
        assert len(threading.enumerate())==1
        records.append(dict(label=label,run=i+1,events=len(events),descriptors=len(os.listdir('/proc/self/fd')),
                            digest=hashlib.sha256(np.array(fields,'<c16').tobytes()).hexdigest()))
        print(json.dumps(records[-1]),flush=True)
    assert len({r['digest'] for r in records})==1
    assert records[-1]['descriptors']<=max(r['descriptors'] for r in records[:3])
if __name__=='__main__':check(sys.argv[1])
