import json,subprocess,sys
from pathlib import Path
from suite_cases import cases
here=Path(__file__).resolve().parent
# Each density/degree covers all ten fixed frequencies and clearances, with additional samples for the hardest narrow trapezoid.
for p,w in [(1,20),(1,40),(1,80),(3,12),(2,16),(2,28),(3,30),(1,12),(3,40),(2,40),(3,60),(1,60),(2,60),(1,30)]:
 for kind,g,f in cases:
  key=f"{kind}-{g:g}-{f:g}-g-{p}-{w}"
  out=here/'results'/key
  if not Path(str(out)+'.json').exists():
   subprocess.run([sys.executable,str(here/'solve.py'),'g',kind,str(g),str(f),str(p),str(w),str(out)],check=True)
