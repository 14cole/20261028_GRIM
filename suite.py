"""Run unmodified repository tests with the scratch interception installed."""
from probe import h,ROOT
import sys,os,unittest
import localfix
localfix.install(h,sys.argv[1])
os.chdir(ROOT/'main/tools/GHOST')
tests=unittest.defaultTestLoader.discover('tests')
r=unittest.TextTestRunner(verbosity=1).run(tests)
sys.exit(not r.wasSuccessful())
