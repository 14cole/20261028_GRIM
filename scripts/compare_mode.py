"""Three comparison arms. 'reject' preserves the original sampled refusal and ordinary backend recovery."""
import os,sys,runpy,json
from pathlib import Path
from types import SimpleNamespace
import sample as driver
import multilist as multi

description,mode,fold,ref=sys.argv[1:]
def install(lib,rule,seed):
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    if mode=='stock':
        lib.secrets=SimpleNamespace(randbits=lambda n:seed)
        return []
    events=multi.setup(mode,seed)
    if mode=='reject':lib.HMatrixOperator._validate=multi.ORIGINAL
    return events
driver.install=install
driver.run(description,'W',fold,mode,ref,'32')
