import os,sys,run
from ghost_backend.compressed import hmatrix as H
o=H.fit_tolerance;f=float(os.environ['X_FIT']);H.fit_tolerance=lambda *a,**k:f*o(*a,**k)
print('stock tolerance x',f,end=' ');exec(open(run.S+'/fe.py').read())
