"""Reproduce the 4 GHz layer plan with only the common diagonal repair."""
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solve
from fullwave.materials import C0
from fullwave.topology import edge_index,norm
from .baseline import fixture
from .coated_suite import model
from .metrics import report


def run():
    ghz = 4.
    t,az,el,_ = fixture('rocket',ghz)
    props = model('layer')
    media = props['materials']['outer']
    k = 2.e9*np.pi*ghz/C0*np.sqrt(abs(complex(*media['eps'])*complex(*media['mu'])))
    opts = dict(quality='survey',algorithm='symmetric',threads=1,miter_limit=12,
                scratch_dir='scratch',scratch_gb=29.3,leaf_size=2048)
    data = dict(name='rocket',ghz=ghz,model=props,options=opts)

    def no_refinement(points,faces,delta,depth,h,limit,cancel):
        edges,_,_ = edge_index(faces)
        a,b = edges.T
        x = points+depth*delta
        lengths = norm(x[a]-x[b])
        data.update(outer_edges=len(edges),maximum_support_m=float(norm(points[a]-points[b]).max()),
                    maximum_offset_m=float(lengths.max()),target_m=h,
                    over_quadrature=int((k*lengths>3.5).sum()),limit_m=3.5/k)
        return points[faces],delta[faces],None

    start = perf_counter()
    with patch('fullwave.miter.split_offsets',no_refinement):
        try:
            solve(t,[ghz],np.unique(az),np.unique(el),options=opts,plan=True,**props)
        except ValueError as exc:
            if 'too long for near quadrature' not in str(exc):
                raise
            report('refused',start,**data,reason=str(exc))
        else:
            raise AssertionError('Expected an overlong outer panel without refinement')


if __name__=='__main__':
    run()
