"""Measure duplicated native work from partitioning the two current halves."""
from fullwave.solver import Options, _model, _preflight
from fullwave.direct import cluster_rows, row_plan, slab_rows
from .baseline import fixture
import json
import numpy as np


def support_count(matrix, width, rows, threads):
    """Count native pair evaluations induced by a row partition."""
    from fullwave.assembly import active_indices
    import math
    total = 0
    for start in range(0,len(rows),width):
        piece=rows[start:start+width]
        size=math.ceil(len(piece)/threads)
        for i in range(0,len(piece),size):
            local=piece[i:i+size]
            total+=len(active_indices(matrix.map[:,local],matrix.nt))
    return int(total*len(matrix.cols))


if __name__=='__main__':
    for ghz in (1.5,3,4):
        t,_,_,_ = fixture('rocket',ghz)
        opts = Options(quality='survey')
        scene = _model(t,np.zeros(len(t),int),('',),None,{},'.',opts,None,ghz)
        p = _preflight(scene,ghz,360,opts,None,None)
        op = p.operator
        a, _ = row_plan(p.blocks)
        width = slab_rows(op.size)
        original, grouped = (support_count(op,width,rows,4) for rows in (a,cluster_rows(op,a)))
        print(json.dumps(dict(name='rocket',ghz=ghz,dof=op.size,rows=len(a),slab=width,
                              original=original,clustered=grouped,saving=1-grouped/original)))
