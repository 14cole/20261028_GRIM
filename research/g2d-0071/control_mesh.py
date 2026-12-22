"""Probe where the regular population and the adverse routing intersect."""
from run_audit import check
from runner import one
for k in ['cyl192','foil']:
    check('overlap',k,['shared','refined'])
for f in [1,3]:
    for a in (['shared','guard'] if f==1 else ['guard','shared']):
        one('meshcheck','airfoil',f,a,policy='compressed',gb=3)
