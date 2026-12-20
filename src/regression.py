"""Run the stock tests using the observation hook in this process only."""
import os,sys,unittest
from pathlib import Path
import spectrum as S
root=Path(os.environ['G'])
if __name__=='__main__':
    os.chdir(root)
    S.K.farfield=S.spectral
    suite=unittest.defaultTestLoader.discover('tests')
    res=unittest.TextTestRunner().run(suite)
    print('Hook uses in parent process',len(S.trace))
    sys.exit(not res.wasSuccessful())
