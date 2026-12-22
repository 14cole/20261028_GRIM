import sys,os
from runner import one
from pathlib import Path
def pairs(folder,keys,left,right,policy='compressed',rep=3,threads=1):
    for i,k in enumerate(keys):
        for r in range(rep):
            order=[left,right]
            if (i+r)%2:order.reverse()
            for tag in order:
                one(folder,k,0,tag,r,policy=policy,threads=threads,gb=2)
                if not Path(f'data/{folder}/{k}/0/{tag}{r}.cost').exists(): raise RuntimeError((folder,k,r,tag))
if __name__=='__main__':
    if sys.argv[1]=='interval':
        pairs('interval',['skew400','foil','magnet','strips','loose','gap'],'refined','adaptive')
    if sys.argv[1]=='fit':
        os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
        pairs('fit',['xfer_p2','extreme','pecnear','skew400'],'refined','onlycross')
