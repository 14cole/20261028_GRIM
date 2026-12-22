from probe import trial
import sys
cases=['pecnear','skew400','xfer_p2','extreme','cyl384','xfer_mag','xfer_three','xfer_loss','xfer_weak','xfer_skew']
if sys.argv[1]=='more':
    jobs=[(n,k)for n in [1,2] for k in cases[:4]]+[(0,k)for k in cases[4:]]
    for i,(n,k) in enumerate(jobs):
        if i%2==int(sys.argv[2]):trial(k,['onlycross','refined'] if (i//2)%2 else ['refined','onlycross'],n,'verify')
