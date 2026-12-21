"""Run the pinned solver's unmodified test files in a process with or without the hook."""
import os, sys, unittest
from probe import ROOT
if __name__ == '__main__':
    arm=sys.argv[1]
    assert arm in ('base','radial')
    if arm=='radial':
        import radial
        radial.install()
    os.chdir(ROOT/'main/tools/GHOST')
    sys.argv[:]=['unittest']
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover('tests'))
    if arm=='radial':
        print('integration pairs', dict(radial.counter))
    raise SystemExit(0 if result.wasSuccessful() else 1)
