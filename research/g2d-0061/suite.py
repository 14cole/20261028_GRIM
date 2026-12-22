from pathlib import Path
import sys,os,unittest
g=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(g),str(Path(__file__).resolve().parent/'native')]
if sys.argv[2]=='both':
    import radial,panels
    radial.install()
    panels.install()
os.chdir(g)
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.discover('tests'))
sys.exit(int(not r.wasSuccessful()))
