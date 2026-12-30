"""Check the archived CFIE setup by observing the exact points sent to solve_bor."""
import inspect
import sys
import numpy as np
from control import HERE, smooth, solve_bor, nodes

def dispatched(f,p):
    class Captured(Exception):
        pass
    code=inspect.unwrap(solve_bor).__code__
    def observe(frame,event,arg):
        if event=='call' and frame.f_code is code:
            a=frame.f_locals
            assert a['formulation']=='cfie' and a['cfie_alpha']==.5 and a['freq_hz']==f*1.e9
            assert a['zs'] is None and a['sheet_zs'] is None
            np.testing.assert_array_equal(a['thetas_deg'],90-smooth.EL[::-1])
            raise Captured(np.array(a['points']))
    prior=sys.getprofile()
    sys.setprofile(observe)
    try:
        smooth.solve(smooth.profile(f,p),f,p)
    except Captured as ex:
        return ex.args[0]
    finally:
        sys.setprofile(prior)
    raise AssertionError('Expected a direct solve_bor call')

if __name__=='__main__':
    data={}
    for f,p in [(9.95,8),(9.95,10),(10,8),(10,12),(10.05,8),(10.05,10)]:
        points=dispatched(f,p)
        other=nodes(smooth.profile(f,p),f,p)
        np.testing.assert_array_equal(other,points)
        data[f'f{f:g}_p{p}']=points
    np.savez_compressed(HERE/'cfie_nodes.npz',**data)
    print('Matched CFIE and diagnostic coordinates at all three frequencies.')
