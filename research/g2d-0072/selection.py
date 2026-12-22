"""Separate the kernel candidate from the proposed change to the compression budget."""
from probe import arms
import os
from run_audit import audit
arms['tuned']='tuned'
for group,names in [('retain',['skew400','pecnear','extreme','xfer_p2']),('plain',['notch','gap','strips','loose','insert','foil'])]:
    if group=='retain':os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
    else:os.environ.pop('GHOST_HMATRIX_PROJECTION_CHECK',None)
    for k in names:audit('data/'+group,k,['tuned'],rep=0,kit='jury')
