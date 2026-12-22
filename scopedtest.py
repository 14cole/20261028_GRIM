import sys,unittest
from trial57 import trial,cached,vary
import norm57
cached.install()
vary('pow')
norm57.install()
sys.path.insert(0,str(trial.G/'tests'))
import test_twod_sheet_refinement
unittest.main(module=test_twod_sheet_refinement,verbosity=2)
