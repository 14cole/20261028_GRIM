"""In-memory tests of two local edits on the pinned solver. No application writes."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
from unittest.mock import patch
import inspect as code
import sys, textwrap
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R4'))
import laws as old
m=old.m
old.origin()

def revise(original, changes):
    s=textwrap.dedent(code.getsource(original))
    for a,b in changes:
        assert s.count(a)==1, (original,a)
        s=s.replace(a,b)
    out={}
    exec(compile(s,'<Codex external trial>','exec'),{**vars(m),'all_sides':all_sides},out)
    trial=out[original.__name__]
    trial.candidate_source=s
    return trial

def all_sides(x):
    """The third side is the difference of the two stored sides."""
    return np.concatenate((x, x[:,1:2]-x[:,0:1]),axis=1)

def radius_check():
    return revise(m._Bounces._at_joint, [
        ('found = np.zeros(len(corners), bool)',
         'margin = 64 * np.finfo(float).eps * self.shape.extent\n    found = np.zeros(len(corners), bool)'),
        ('triangles_near(middle, radius, cancel_check)','triangles_near(middle, radius + margin, cancel_check)'),
        ('away <= radius[piece] ** 2','away <= (radius[piece] + margin) ** 2')])

def bend_check():
    return revise(m._Bounces._next, [
        ('bend = 0.5 * np.abs(', 's3, t3, n3 = map(all_sides, (steps, turns, change))\n    bend = 0.5 * np.abs('),
        ('"nsj,nsj->ns", steps, turns','"nsj,nsj->ns", s3, t3'),
        ('"nsj,nsj->ns", steps, change','"nsj,nsj->ns", s3, n3'),
        ('"nsj,nj->ns", turns, plane','"nsj,nj->ns", t3, plane')])

@contextmanager
def settings(method):
    with ExitStack() as stack:
        if method in ('radius','combined','local'):
            stack.enter_context(patch.object(m._Bounces,'_at_joint',radius_check()))
        if method in ('sides','combined','local'):
            stack.enter_context(patch.object(m._Bounces,'_next',bend_check()))
        yield

def body(t,method):
    shape=m.MeshShape(m.to_axis_frame(t))
    assert not shape.open_part_count
    if method in ('stock','local'):
        return m.MeshBody(shape)
    shape.extent=old.pdist(np.unique(t.reshape(-1,3),axis=0)).max()
    with patch.object(m.MeshBody,'_cells_for',lambda *a:None),patch.object(m,'_split',old.ties.split):
        return m.MeshBody(shape)
