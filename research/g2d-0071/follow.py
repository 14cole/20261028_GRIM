import sys,os
from run_audit import check
if sys.argv[1]=='accuracy':
    for k in ['extreme','skew400','cyl768','pecnear','xfer_loss','xfer_p2']:
        check('confirm',k,['stable','refined'],'proj',rep=2)
if sys.argv[1]=='tile':
    for k in ['xfer_mag','xfer_weak','xfer_skew','xfer_loss','xfer_p2','xfer_three']:
        check('check2',k,['guard'],'tile',rep=1)
if sys.argv[1]=='time':
    from runner import one
    for i,(k,mode,alt) in enumerate([('pecnear','mixed','guard'),('skew400','proj','guard'),
                                     ('skew400','tile','guard'),('extreme','tile','guard')]):
        os.environ['GHOST_HMATRIX_MIN_UNKNOWNS']='1000000' if mode=='tile' else '1024'
        os.environ['GHOST_HMATRIX_PROJECTION_CHECK']=str(int(mode=='proj'))
        for r in range(3):
            order=['shared',alt]
            if (i+r)%2:order.reverse()
            for a in order:one('paired_'+mode,k,0,a,r,policy='compressed',gb=2)
