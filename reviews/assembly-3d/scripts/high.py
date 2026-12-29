"""Additional short-wavelength stress test. Display mesh-sensitive results separately."""
from batch import *
for l in (.5,1,1.5):
 for f in sys.argv[1:]:run(1.5,l,f,1,180)
