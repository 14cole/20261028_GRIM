"""Use the reviewed driver itself; capture its exact mesh and set a single thread."""
import os,sys,runpy
from pathlib import Path
from unittest.mock import patch
import numpy as np
from twin import metrics
import json
root=Path(__file__).resolve().parent
survey=Path(os.environ.get('SURVEY',root.parent/'claude/audits/claude-2026-11-30/frontier-review')).resolve()
os.environ.setdefault('GRIM_ROOT',str(root.parent/'main'))
sys.path.insert(0,str(survey.parents[1]/'claude-2026-11-29/discretization-study'))
import methods
wrapper=methods.ghost
name=sys.argv[1]; out=root/'results'/name;out.mkdir(exist_ok=True,parents=True)
def wrapped(lit,ghz,angles,**kwargs):
    (out/'input.geo').write_text(lit);kwargs['threads']=1
    return wrapper(lit,ghz,angles,**kwargs)
args={'coarse':['5','4','1'],'fine':['8','8','2']}[name]
sys.argv=['cx_ref_ghost.py',*args,str(out/'fields')]
with patch.object(methods,'ghost',wrapped):
    runpy.run_path(str(survey/'cx_ref_ghost.py'),run_name='__main__')
meta=json.loads((out/'fields.json').read_text())|metrics((out/'input.geo').read_text())
(out/'record.json').write_text(json.dumps(meta,indent=2)+'\n')
