"""Independent post-discovery enrichment of the two near-threshold reference families."""
from pathlib import Path
import json,os,shutil,subprocess,sys
root=Path(__file__).resolve().parent
for scene,n in [('junction',112),('junction',92),('thin',112)]:
 p=3
 src=root/'reference_tools/results'/f'{scene}-n{n}-r1.00-p3-dense-0'
 if not Path(str(src)+'.json').exists():
  subprocess.run(['taskset','-c',os.environ.get('CPU','2'),sys.executable,str(root/'reference_tools/run.py'),sys.argv[1],scene,str(n),'1',str(p),'dense','0','--ghz','3'],check=True)
 if not json.loads(Path(str(src)+'.json').read_text())['passed']:
    print('Quality gate rejected', scene, n, flush=True); continue
 for ext in ['npz','json']:
    shutil.copyfile(Path(str(src)+'.'+ext),root/'references'/f'{scene}-3-s{n}-P3.{ext}')
