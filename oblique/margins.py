"""Double aperture modes on samples near the decision threshold."""
import csv
from measure import *

with open('measurements.csv') as src:
    for r in csv.DictReader(src):
        if abs(abs(float(r['error_db']))-3.)>2*float(r['fine_db']):
            continue
        j=np.flatnonzero(PHI==float(r['phi_deg']))[0]
        p=0 if r['pol']=='TM' else 1
        d=float(r['size_mm'])
        t=float(r['tilt_deg'])
        a,b=[evaluate(r['kind'],d,r['material'],320,flag,t)[j,p,p] for flag in [False,True]]
        print(d,r['material'],t,PHI[j],r['pol'],r['error_db'],db(a/b))
