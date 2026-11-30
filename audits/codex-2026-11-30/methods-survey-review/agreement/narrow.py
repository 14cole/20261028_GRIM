"""Check Claude's exact order/depth on the 60 micrometre challenge from the parallel slot review."""
import subprocess,sys,shutil
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
key='narrow-0.06-15'
s=here.parent/'slot'/'results'
p=here/'prior'/key;p.mkdir(exist_ok=True)
records={'R':'gal-gap0.06-N28-d13-P3','Rgal':'gal-gap0.06-N18-d12-P3','Rny':'ny-gap0.06-o8-d8-q32-aligngrade','Rny_coarse':'gal-gap0.06-N34-d12-P2'}
data={}
for tag,stem in records.items():
 a=np.load(s/(stem+'.npz')); data.update({tag+'_'+pol:a[pol] for pol in ('TE','TM')})
np.savez_compressed(p/'fields.npz',angles=np.arange(0.,360.,2.),**data)
for a,b in [(6,6),(8,8)]:
 for ext in ('json','npz'):
  shutil.copy2(s/f'ny-gap0.06-o{a}-d{b}-q32-stock.{ext}',here/'results'/f'{key}-n-{a}-{b}.{ext}')
for degree,ppw in [(3,8),(3,15),(2,20),(3,24),(2,32),(3,32),(1,30),(1,55),(3,40),(3,10),(3,12),(3,18),(3,20),(2,13),(2,48),(3,60)]:
 out=here/'results'/f'{key}-g-{degree}-{ppw}'
 if not Path(str(out)+'.json').exists():subprocess.run([sys.executable,str(here/'solve.py'),'g','narrow','.06','15',str(degree),str(ppw),str(out)],check=True)
