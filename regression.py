import os,sys,unittest
from run import trial,candidates
import combined
import scoped
if sys.argv[1]=="cached":
    import cached
    cached.install()
if sys.argv[1]=="scoped":scoped.install()
if sys.argv[1]=='integrated':combined.install()
os.chdir(trial.G)
result=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests'))
print(candidates.events)
sys.exit(int(not result.wasSuccessful()))
