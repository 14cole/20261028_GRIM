"""Challenge the unmodified consolidated stack. Failures are evidence."""
from audit import arms,audit
import os,sys
def run(k,label,env):
    old=os.environ.copy()
    os.environ.update(env)
    try:
        audit('data/'+label,k,['stock','shared'],kit='challenge')
    except RuntimeError as err:
        print('Failed audit',err,flush=True)
    finally:
        os.environ.clear()
        os.environ.update(old)
if __name__=='__main__':
    if 'review' in sys.argv:
        run('pecnear','mixed',{})
        run('skew400','mixed',{})
        run('skew400','projection',dict(GHOST_HMATRIX_PROJECTION_CHECK='1'))
        run('skew400','tiled',dict(GHOST_HMATRIX_MIN_UNKNOWNS='1000000'))
    if 'wide' in sys.argv:
        for k in ['duet','mantle']:
            for f in (1,2,3):
                run('test_'+k+'_'+str(f),'controls',{})
