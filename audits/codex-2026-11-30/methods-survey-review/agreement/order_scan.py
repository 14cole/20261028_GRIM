import sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
for a,b in [(6,2),(6,3),(6,4),(6,5),(6,1),(8,3),(5,2),(4,3),(4,4),(4,5),(5,3),(5,5),(7,1),(7,2),(7,4),(7,6),(3,2),(3,4),(3,6)]:
 for kind,g,f in [('fresh',.1,3.2),('twin',.3,4.),('twin',.3,4.1),('twin',.3,4.4),('twin',.3,3.5),('old',.24,3.)]:
  key=f"{kind}-{g:g}-{f:g}-n-{a}-{b}"
  out=here/'results'/key
  if not Path(str(out)+'.json').exists():
   subprocess.run([sys.executable,str(here/'solve.py'),'n',kind,str(g),str(f),str(a),str(b),str(out)],check=True)
