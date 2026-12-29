"""A posteriori checks for the exact decimal materialization of each grid."""
from decimal import Decimal
from t2 import *
from t2_inv import enclosure
for c in json.loads(Path('cases/t2_grid.json').read_text()):
    fac=c['fac']
    d=c['layers'][-1][0]/fac
    lo,step=(Decimal(str(round(d*x,14))) for x in (.5,.25))
    c['layers'][-1][0]=float(lo+int((fac-.5)*4)*step)
    if fac==1:
        bound=ivshort(c)
    else:
        bound=enclosure(c)
    print(c['n'],c['R'],fac,c['layers'][-1][0],bound,flush=True)
