"""Visibility experiment using the new submission and a separately patched scratch copy."""
from pathlib import Path
import sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'R3'))
from testbed import *
from probe import checked
from unittest.mock import patch
from tempfile import TemporaryDirectory
from contextlib import contextmanager, nullcontext
from types import ModuleType
import subprocess
OUT=BASE/'evidence'
OUT.mkdir(exist_ok=True)

@contextmanager
def independent():
    with TemporaryDirectory() as folder:
        f=Path(folder)/'GRIM_Backend/po/calculation/mesh_estimate.py'
        f.parent.mkdir(parents=True)
        # The original source uses CRLF. Normalize the scratch file only.
        f.write_text(Path(m.__file__).read_text())
        subprocess.run(['git','apply',str(BASE/'slot.patch')],cwd=folder,check=True)
        copy=ModuleType(m.__name__)
        copy.__file__=str(f)
        exec(compile(f.read_bytes(),str(f),'exec'),copy.__dict__)
        with patch.object(m.MeshBody,'_some',copy.MeshBody._some):
            yield

def slot(center=16,width=150,half=1.,flip=False,upper=True,lower_step=3,upper_step=5):
    h=center*np.tan(np.radians(10))+3
    geom=[([-100,0,-50],[0,width,0]),
          ([center-1,0,-35],[center+1,width,h-half]),
          ([-150,200,-50],[-100,350,0]),([-100,200,-50],[-50,350,upper_step]),
          ([-150,-200,-50],[-100,-50,0]),([-100,-200,-50],[-50,-50,lower_step])]
    if upper:geom.append(([center-1,0,h+half],[center+1,width,30]))
    return np.concatenate([checks.box(a,b,flip) for a,b in geom])*.001
