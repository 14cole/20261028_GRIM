from pathlib import Path
import sys
sys.path.insert(0,str(Path('base').resolve()))
import run
if sys.argv[3]=='both':
    from ghost_backend.compressed import nested
    def rejected(*args,**kwargs):
        raise run.h.HMatrixRejected('intentional fit refusal in the test')
    nested.fill=rejected
run.entry(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5],sys.argv[6],int(sys.argv[7]))
