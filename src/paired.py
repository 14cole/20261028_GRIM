"""Pair full routines on each real block, reversing order. Diagnostic only, never used for sweep timing."""
from collections import defaultdict
import csv, importlib.util, json, os, sys, time
from pathlib import Path
import numpy as np
from material import setup, solver, automatic_options
from ghost_backend.twod import operators as candidate
from ghost_backend.twod.assembly.native import near
assert near._p1_functions() is not None
assert Path(near.__file__).is_relative_to(Path(os.environ['L']))
spec=importlib.util.spec_from_file_location('ghost_backend.twod.original_ops',
    Path(os.environ['BASE'])/'ghost_backend/twod/operators.py')
stock=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=stock
spec.loader.exec_module(stock)
counts=defaultdict(int)
rows=defaultdict(lambda:[0,0,0.,0.,0,0])
def install(key,name):
    methods=(getattr(stock,name),getattr(candidate,name))
    def instrument(*args,**kwargs):
        count=counts[key]
        counts[key]+=1
        # AB/BA over successive calls, inverted on pass two.
        first=(count+rep)%2
        values=[None,None]
        times=[0.,0.]
        for n in (first,1-first):
            before=time.perf_counter_ns()
            values[n]=methods[n](*args,**kwargs)
            times[n]=(time.perf_counter_ns()-before)*1e-9
        assert len(values[0])==len(values[1])==2
        bucket=rows[case,method,key,rep,first]
        bucket[0]+=1
        bucket[1]+=len(args[1])
        bucket[2]+=times[0]
        bucket[3]+=times[1]
        for a,b in zip(*values):
            assert a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all()
            bucket[4]+=a.size
            bucket[5]+=int(np.count_nonzero(a!=b))
        return values[1]
    setattr(candidate,name,instrument)
install('fixed','_integrate_linear_pairs_box_sk_batched')
install('touch','_integrate_linear_touching_pairs_sk_batched')
for rep in (0,1):
    for case,method in [('magnet','dense'),('pair','compressed'),('coat','dense'),('foil','compressed')]:
        counts.clear()
        inputs,materials,units=setup(case)
        opts=dict(automatic_options(5.),assembly_threads=1,blas_threads=1,
                  factorization=method,mesh_strategy='global')
        result=solver(inputs,[5. if case!='foil' else 1.],[30.],geometry_units=units,
            material_base_dir=materials,execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
        assert result['metadata']['quality_gate']['passed'] and sum(counts.values())
        print(rep,case,method,dict(counts),flush=True)
with Path('bench/paired.csv').open('w',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow('case method kind repetition native_first calls pairs main_s native_s entries changed'.split())
    for k,v in sorted(rows.items()):writer.writerow([*k,*v])
assert sum(v[-1] for v in rows.values())==0
