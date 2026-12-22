import unittest,sys,os
from trial57 import trial,cached
import norm57
if 'nested' in sys.argv:
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    cached.install()
    from trial57 import vary
    vary('pow')
norm57.install()
os.chdir(trial.G)
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests'))
sys.exit(int(not r.wasSuccessful()))
