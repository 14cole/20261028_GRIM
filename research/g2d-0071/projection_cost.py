from runner import one
import os
os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
for idx,case in enumerate(['pecnear','skew400']):
    for rep in range(3):
        order=['shared','narrow']
        if (idx+rep)%2:order.reverse()
        for arm in order:one('projection_cost',case,0,arm,rep,policy='compressed',gb=2)
