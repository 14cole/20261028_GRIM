"""Smooth CFIE controls at 10 GHz, with the same axes and phase as R3."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'R3'))
import smooth
p=int(sys.argv[1])
v=smooth.solve(smooth.profile(10,p),10,p)
smooth.np.savez_compressed(here/f'smooth_10_{p}.npz',az=smooth.AZ,el=smooth.EL,GHz=10,**v)
