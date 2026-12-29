from pathlib import Path
import numpy as np
def save():
 fields={}
 for p in Path('.').glob('*.grim'):
  if p.stem.startswith("water_"):continue
  with np.load(p,allow_pickle=False) as z:fields[p.stem]=z['rcs_complex'][:,:,0]
 assert len(fields)==10,len(fields)
 np.savez('saved.npz',**fields)
if __name__=='__main__':save()
