"""Test candidate validation in memory on the archived source. No file in GRIM is changed."""
from contextlib import contextmanager,ExitStack
from unittest.mock import patch
import textwrap
import inspect

@contextmanager
def trial(mode,record=None):
    from GRIM_Backend.po.calculation import joints
    if mode not in ('retry','local','raw'):
        yield
        return
    # Check a failed geometric start again just inside it, using half of the
    # existing mesh weld distance instead of a quarter of the leveling distance.
    # Avoid evaluating infinity times zero on parallel segments.
    edits={
        '_feet': ('''            foot[some[on]], gap[some[on]] = start[on], off[on]''',
'''            failed = np.flatnonzero(~on)
            if len(failed):
                retry = some[failed]
                inside = start[failed] + 5e-7 * self.shape.extent
                ok, sep = self._covered(points[retry] + inside[:, None] * into[retry], into[retry],
                                        normals[retry], rise[retry], part[retry])
                on[failed], off[failed] = ok, sep
            foot[some[on]], gap[some[on]] = start[on], off[on]'''),
        '_beginnings': ('''                return np.where((part >= 0.0) & (part <= 1.0), along + part * (ahead - along), np.nan)''',
'''                portion = np.where((part >= 0.0) & (part <= 1.0), part, np.nan)
                return along + portion * (ahead - along)''')
    }
    if mode=='raw':
        # Geometric tests need the triangle plane, even on a strip whose
        # scattering normal was straightened. Preserve the scattering normal.
        edits['_covered']=('self.occluder, shape.normals, shape.sag,',
                           'self.occluder, _contact_normals(shape), shape.sag,')
    def contact_normals(shape):
        if not hasattr(shape,'_review_contact'):
            shape._review_contact=shape.area_normals/shape.area[:,None].clip(min=1.e-300)
        return shape._review_contact
    if record is not None:
        assert mode=='raw'
        record['helper']=textwrap.dedent(inspect.getsource(contact_normals)).replace(
            'def contact_normals(', 'def _contact_normals(')
    with ExitStack() as stack:
        for method,(old,new) in edits.items():
            code=inspect.getsource(getattr(joints.Joints,method))
            assert code.count(old)==1
            code=code.replace(old,new)
            if method=='_beginnings' and mode in ('local','raw'):
                # Include contacts entirely inside the initial leveling sample.
                assert code.count('place >= self.level')==1
                code=code.replace('place >= self.level, place, np.nan',
                                  'place >= -1e-11 * shape.extent, np.maximum(place, 0.0), np.nan')
            if method=='_feet' and mode in ('local','raw'):
                code=code.replace('= start[on], off[on]',
                                  '= np.where(start[on] <= self.level, 0., start[on]), off[on]')
            if method=='_beginnings' and mode=='raw':
                assert code.count('shape.normals[face]')==2
                code=code.replace('shape.normals[face]','_contact_normals(shape)[face]')
            if record is not None:record[method]=code
            space={}
            exec(textwrap.dedent(code),dict(vars(joints),_contact_normals=contact_normals),space)
            stack.enter_context(patch.object(joints.Joints,method,space[method]))
        yield
