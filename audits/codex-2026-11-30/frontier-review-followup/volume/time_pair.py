"""Count both prospectively fixed high-accuracy meshes, plus validation and refusals, in a fresh worker tree."""
import json,subprocess,sys,os,time
from pathlib import Path
root=Path(__file__).resolve().parent
case=sys.argv[1]
freq={'held':4.347601665727379,'twin':5}[case]
# These two fine levels were chosen in the original fixture ladder; treat this cost
# as a retrospective workflow comparison on known fixtures, not a prospective accuracy policy.
dest=root/'paired'/case;dest.mkdir(parents=True,exist_ok=True)
timed=time.perf_counter()
for ppw,depth in [(8,8),(12,10)]:
    base=dest/f'field{ppw}'
    subprocess.run([sys.executable,str(root/'solve.py'),str(root/'inputs'/(case+'.geo')),str(freq),'4',
                    str(ppw),str(depth),str(base),'--gap-check'],check=True)
import numpy as np
with np.load(dest/'field8.npz') as a,np.load(dest/'field12.npz') as b:
    change={p:float(max(abs(a[p]-b[p]))/max(abs(b[p]))) for p in ('TE','TM')}
    np.savez_compressed(dest/'fields.npz',angles=b['angles'],TE=b['TE'],TM=b['TM'])
quality=json.loads((dest/'field12.json').read_text())['gap_geometry']
(dest/'outcome.json').write_text(json.dumps({'flow':'two preselected quartic FEM meshes',
    'change':change,'gap':quality,'pair_start_to_file_s':time.perf_counter()-timed},indent=2)+'\n')
