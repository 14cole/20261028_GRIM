import sys,os,unittest
from probe import h,ROOT
import localfix,live
localfix.install(h,sys.argv[1])
live.rebind(h)
os.chdir(ROOT/'main/tools/GHOST')
suite=unittest.defaultTestLoader.discover('tests',pattern=sys.argv[2] if len(sys.argv)>2 else 'test*.py')
r=unittest.TextTestRunner().run(suite)
sys.exit(not r.wasSuccessful())
