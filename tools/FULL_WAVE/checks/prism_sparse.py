"""Install the alternative prism load inside an experiment with custom sizing."""
from contextlib import contextmanager
from unittest.mock import patch

from fullwave import axial,direct,regions
from fullwave.prisms import system,traces
from fullwave.topology import check


@contextmanager
def active(subdivisions,records,high=None):
    """Local adapter for experiments only. No production monkey patches."""
    original = direct.support_points
    def locations(op):
        return op.locations if hasattr(op,'locations') else original(op)
    def build(mesh,sym,k,pairs,media,fine,cancel,screen,laws):
        check(cancel)
        if laws is not None or screen is not None and any(s is not None for s in screen):
            raise ValueError('The prism trial does not include sheets or surface impedances')
        dom,properties,rows = traces(mesh,pairs,media,subdivisions)
        check(cancel)
        blocks,stats = system(dom,sym,k,properties,fine if high is None else high,rows,len(mesh.faces))
        records.append(stats)
        return blocks
    with (patch.object(direct,'support_points',locations),patch.object(axial,'support_points',locations),
          patch.object(regions,'transmission_system',build)):
        yield
