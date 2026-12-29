"""Frozen cases and accuracy gates for item 1, round bodies."""
from reference import mie,mfs,PROFILES
import numpy as np

A = .05 # meters, outer radius
C0 = 299792458
DB_LIMIT = 3.
MAX_REF_CHANGE_DB = .15
MAX_REF_RESIDUAL = .03
SPHERES = {
    # ka, epsilon, mu, core/outer, meridian chords
    'foam': (1.4,1.02,1,0,32),
    'loss': (1.2,3-.05j,1,0,32),
    'mag': (1.4,4-.2j,2-.1j,0,40),
    'coat': (1.7,4-.1j,1.4-.02j,.78,40),
    'tiny': (.04,10,1,0,24),
    'high': (1.9,10,1,0,48),
    'dual': (1.1,3,2.98,0,44),
    'dip': (1.9779,9.6145,1,0,12),
    'sparse': (1.9,10,1,0,12),
}
EDGES = {
    # ka, epsilon, mu
    'can': (1.2,3-.05j,1),
    'cone': (1.2,3-.05j,1),
    'double': (1.2,3-.05j,1),
    'disk': (1.2,3-.05j,1),
    'cone-hi': (1,10,1),
    'double-mag': (1.4,4-.2j,2-.1j),
    'cone-weak': (1.2,1.02,1),
    'can-weak': (1.2,1.02,1),
}
if __name__=='__main__':
    print('Rayleigh ratios', [mie(x,4)/(.5*x*x) for x in [.02,.01,.005]])
    for name,params in SPHERES.items():
        a,b = [mie(*params[:-1],order=i) for i in [16,24]]
        print(name,b,abs(a-b))
