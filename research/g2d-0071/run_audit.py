"""Direct dense replay on identical incident columns. Keep failures."""
import sys,os
from pathlib import Path
sys.path.insert(0,'share')
from validate import audit, arms,panel,transfer,controls
for a in ['stock','native','shared','repair','guard','stable','hybrid','refined']:arms[a]=a
def check(folder,k,variants,mode='',rep=0):
    d=Path('data')/folder
    old=os.environ.copy()
    if mode=='proj':os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
    if mode=='tile':os.environ['GHOST_HMATRIX_MIN_UNKNOWNS']='1000000'
    try:
        audit(d,k,variants,rep=rep,kit='challenge')
    except RuntimeError as err:
        print('FAIL',err,flush=True)
    finally:
        os.environ.clear()
        os.environ.update(old)
if __name__=='__main__':
    if sys.argv[1]=='stress':
        for m,k in [('','pecnear'),('proj','skew400'),('tile','skew400'),('tile','extreme'),('proj','extreme'),
                    ('','skew400'),('tile','cyl768'),('proj','cyl768')]:
            check(m or 'mixed',k,['shared','repair']+(['guard'] if m=='tile' else []),m)
    elif sys.argv[1]=='panel':
        for k in panel+transfer+controls:check('audit',k,['native','repair'])
