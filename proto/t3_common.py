"""Use refenv/bin/python ref/t3.py then venv/bin/python proto/t3_compare.py."""
import numpy as np, json,sys
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute as c
print(c.__file__)
from ibc import impedance_rows as ir,s_parameters as sp,design_search as ds,material_dispersion as md
cases=json.loads(Path('cases/t3.json').read_text())
z0=376.730313668
def L(layers,table=None):
    def mat(e,m):
        if table:return c.MaterialTable([f for f,_ in table],[e-.06j for _,e in table],[1]*len(table))
        return c.ConstantMaterial(complex(e),complex(m))
    return [c.LoadedLayer(.0254*d,False,0,mat(e,m) if d else None,None,not d,e if not d else 0) for d,e,m in layers]
