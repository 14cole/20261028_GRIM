"""Full-row dense audit. One child per solve, fresh reference and exact RHS fingerprints."""
import os,sys
from probe import arms
from run_audit import panel,transfer,controls,audit
arms.update(combined='combined')
def review(group,k,mode='',seed=0):
    prev=os.environ.copy()
    if mode=='tile':os.environ['GHOST_HMATRIX_MIN_UNKNOWNS']='1000000'
    if mode=='proj':os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
    try:audit('data/'+group,k,['combined'],rep=seed,kit='jury')
    except RuntimeError as err:print('FAIL',err,flush=True)
    finally:
        os.environ.clear()
        os.environ.update(prev)
def standard():
    for k in panel+transfer+controls:review('broad',k)
def difficult():
    for k in ['pecnear','skew400','xfer_p2','extreme','xfer_three','xfer_loss','xfer_mag']:
        review('project',k,'proj')
    for k in ['skew400','extreme','xfer_p2','xfer_mag','xfer_skew','xfer_three']:
        review('tile',k,'tile')
    for k in ['pecnear','skew400']:review('mixed',k)
if __name__=='__main__':
    if sys.argv[1]=='broad':standard()
    if sys.argv[1]=='difficult':difficult()
