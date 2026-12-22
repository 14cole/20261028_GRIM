from job import trial,install
import os,unittest,sys
install(sys.argv[1])
os.chdir(trial.G)
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests'))
if sys.argv[1]=='joint':
    import panels,radial
    print(dict(panels.calls),dict(radial.counter))
sys.exit(int(not r.wasSuccessful()))
