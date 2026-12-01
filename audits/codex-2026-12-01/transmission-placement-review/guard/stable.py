"""Unapplied research candidate: evaluate foot and height from panel-local endpoint projections."""
import inspect
import numpy as np

def install(module, mode='local'):
    if mode=='compensated':
        from precision_frame import install as apply_frame
        return apply_frame(module)
    source=inspect.getsource(module.thin_gap_moments)
    assignment='x = (outer0[pair][:, None, :] + xi[:, :, None] * (outer1 - outer0)[pair][:, None, :]).reshape(-1, 2)'
    call='_inner(x, inner0[rows], tangent[rows], inner_length[rows], normal[rows],'
    replacement='''d = outer0 - inner0
    v = outer1 - outer0
    foot = np.sum(d*tangent, axis=1)
    height = d[:, 1]*tangent[:, 0] - d[:, 0]*tangent[:, 1]
    dfoot = np.sum(v*tangent, axis=1)
    dheight = v[:, 1]*tangent[:, 0] - v[:, 0]*tangent[:, 1]
    floor ='''
    assert source.count(assignment)==1 and source.count(call)==1
    if mode=='relative':
        source=source.replace(assignment, 'x = ((outer0-inner0)[pair][:, None, :] + xi[:, :, None] * (outer1 - outer0)[pair][:, None, :]).reshape(-1, 2)').replace(call,'_inner(x, 0., tangent[rows], inner_length[rows], normal[rows],')
    else:
        source=source.replace('floor =',replacement).replace(assignment,'t = (foot[pair, None] + xi * dfoot[pair, None]).ravel()\n        h = (height[pair, None] + xi * dheight[pair, None]).ravel()').replace(call,'_inner_pair_local(t, h, tangent[rows], inner_length[rows], normal[rows],')
        inner=inspect.getsource(module._inner)
        inner=inner.replace('def _inner(x, q0,','def _inner_pair_local(t, h,')
        geom='d = x - q0\n    t = np.sum(d * tangent, axis=1)\n    h = d[:, 1] * tangent[:, 0] - d[:, 0] * tangent[:, 1]'
        assert geom in inner
        exec(inner.replace(geom,''),module.__dict__)
    exec(source,module.__dict__)
