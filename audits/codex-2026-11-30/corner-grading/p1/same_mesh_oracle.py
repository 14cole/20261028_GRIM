"""Keep main's P1 basis and every mesh point, replace the failing P1 near integration
with independent 20/36 Gauss + longest-side splitting on the same hat functions."""
import runpy,sys,json
from pathlib import Path
import numpy as np
from unittest.mock import patch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tools/GHOST'))
from ghost_backend.twod import operators as op,polynomial_quadrature as poly
def alternate(obs,src,k,on,order,compute_single_layer=True,compute_double_layer=True,**kwargs):
    values=[poly.near_block(o,s,k,on) for o,s in zip(obs,src)]
    ss=np.stack([p[0] for p in values]);kk=np.stack([p[1] for p in values])
    return (ss if compute_single_layer else np.zeros_like(ss),kk if compute_double_layer else np.zeros_like(kk))
with patch.object(op,'_integrate_linear_pairs_adaptive_sk_batched',alternate):
    runpy.run_path(str(root/'run.py'),run_name='__main__')
