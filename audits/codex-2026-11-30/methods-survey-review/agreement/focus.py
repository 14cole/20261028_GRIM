"""Density bracketing for the early 0.24-mm witness; use archived GHOST nodes and fresh differences."""
import subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
for w in [9,10,11,14,15,18,22,24,26,27,32,36,44,50,64,72,90,96,110,120]:
 for p in [3,2]:
  out=here/'results'/f'old-0.24-3-g-{p}-{w}'
  if not Path(str(out)+'.json').exists():
   subprocess.run([sys.executable,str(here/'solve.py'),'g','old','.24','3',str(p),str(w),str(out)],check=True)
