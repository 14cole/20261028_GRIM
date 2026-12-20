"""Hooks for pinned geometry controls in an isolated Python process."""
import os
import numpy as np

def _cycles(elements, ids, nnodes):
    # A complete hat has one incoming and one outgoing panel. Exclude open,
    # branched and split nodes and changes of interface at the vertex.
    if (len(ids) != nnodes or ids.shape[1] != 2 or
            any(e.seg_type not in (3, 5) for e in elements)):
        return None
    if any(np.any(np.bincount(col, minlength=nnodes) != 1) for col in ids.T):
        return None
    outgoing = np.empty(nnodes, np.intp)
    outgoing[ids[:, 0]] = np.arange(nnodes)
    successor = outgoing[ids[:, 1]]
    for e, j in zip(elements, successor):
        other = elements[j]
        if (e.pos_mat, e.neg_mat) != (other.pos_mat, other.neg_mat):
            return None
    xy = np.empty((nnodes, 2))
    xy[ids[:, 0]] = [e.p0 for e in elements]
    if not np.array_equal(xy[ids[:, 1]], [e.p1 for e in elements]):
        return None
    # The normal convention must be consistent along each loop.
    flip = np.asarray([e.tangent[0]*e.normal[1] < e.normal[0]*e.tangent[1]
                       for e in elements])
    if not np.array_equal(flip, flip[successor]):
        return None
    return xy, successor, float(np.linalg.norm(np.ptp(xy, axis=0)))



def nested_flux(record):
    from ghost_backend.twod.assembly import direct_flux as df
    os.environ['GHOST_2D_DIRECT_FLUX']='1'
    df._cycles = _cycles
    original=df.selection
    record['direct_blocks']=0
    def selection(*args):
        v=original(*args)
        if v is not False:record['direct_blocks']+=1
        return v
    df.selection=selection


def tune(hm,mode,record):
    assert mode == 'x2_1'
    a,b=map(float,mode[1:].split('_'))
    init=hm._fit_scales
    def adjust(target):
        rows,cols=init(target)
        rw=rows/target.compression_rows
        cw=cols/target.compression_columns
        record.setdefault('weights',[]).append([[float(np.min(q)), float(np.max(q)),float(np.mean(q>=7.9999))] for q in (rw,cw)])
        rows=rows*rw**(a-1.)
        if os.environ.get("STUDY_VARIANT")=="inner":
            from inner import adjust as localized
            rows=localized(target,rows,record)
        return rows,cols*cw**(b-1.)
    hm._fit_scales=adjust


def seed(hm,op):
    if 'fitseed' in op:
        init=hm.HMatrixOperator.__init__
        def seeded(self,*a,**kw):
            kw['seed']=int(op['fitseed'])
            return init(self,*a,**kw)
        hm.HMatrixOperator.__init__=seeded
