"""Falsify the nominated order/depth on additional slots; confirm promising screenings separately."""
import subprocess,sys
from pathlib import Path
h=Path(__file__).resolve().parent
cases=[(.2,-.5,4.15),(.1,1,4.25),(.06,0,4.25),(.06,1,4.4),(.04,-1,4.13),(.015,0,4.2),(.03,1.5,4.5),(.01,2,4.2),(.3,-1.5,4.1),(.3,2.5,4.6),(.06,-1,4.1),(.03,0,3.8)]
for g,y,f in cases:
 kind=f'slot{y:g}'; base=h/'offset'/f'{kind}-{g}-{f}'
 def run(exe,argv,tag):
  dest=base/tag
  if not Path(str(dest)+'.json').exists():subprocess.run([sys.executable,str(h/exe),*map(str,argv),str(dest)],check=True)
 run('slot_ref.py',[g,y,f,18,9,3],'ref')
 run('solve.py',['n',kind,g,f,6,6],'n')
 for order,w in [(3,12),(2,20),(3,24),(1,65),(3,9),(2,36),(3,40)]:
  run('solve.py',['g',kind,g,f,order,w],f'g-{order}-{w}')
