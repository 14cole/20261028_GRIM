"""Launch an initial scan on held fixtures with existing two-discretization refined fields."""
import subprocess,sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
cases=[('fresh',x,3.2) for x in (.1,.5,1.)]+[('twin',.3,x) for x in (3.,3.5,4.,4.1,4.4,4.7)]+[('old',.24,3.)]
for a,b in [(6,6),(4,2),(4,6),(5,4),(8,8)]:
 for kind,g,f in cases:
  key=f"{kind}-{g:g}-{f:g}-n-{a}-{b}"
  out=here/'results'/key
  if not Path(str(out)+'.json').exists():
   subprocess.run([sys.executable,str(here/'solve.py'),'n',kind,str(g),str(f),str(a),str(b),str(out)],check=True)
