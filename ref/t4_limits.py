"""Follow-up, ultra-low impedance limits. Independent reference."""
import csv,math
from t4_plane import slab, Z0, fGHz, db,phase
with open('cases/t4_limits.csv','w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow('fGHz sheet_ohm d_inches eps mu angle pol zout gamma_exact gamma_ibc db_exact db_ibc'.split())
    for rs in [.001,.010,.020,.10]:
        d=.09
        eps=4-.1j
        mu=1.
        def load(a,p):
            z,za,_=slab(a,p,d,eps,mu)
            return (Z0/rs+1/z)**(-1),za
        z0=load(0,'TE')[0]
        for angle in [0,60,80,89,89.9,89.98,89.99]:
            for pol in ('TE','TM'):
                z,za=load(angle,pol)
                ge=(z-za)/(z+za)
                gi=(z0-za)/(z0+za)
                assert abs(gi-(rs/Z0-za)/(rs/Z0+za))<1e-3
                w.writerow((fGHz,rs,d,eps,mu,angle,pol,z0*Z0,ge,gi,db(ge),db(gi)))
