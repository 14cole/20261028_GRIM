"""Apply the supplied diff to disposable source copies, then load the two modules in memory."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch
import shutil
import subprocess
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R3=ROOT/'PO_REVIEW_3'
sys.path[:0]=[str(R3/'R5'),str(R3/'R2')]
import regressions as checks
from GRIM_Backend.po.calculation import joints,small_roundings

def separate():
    def load(mod, name):
        result=ModuleType(mod.__name__)
        result.__file__=str(name)
        exec(compile(name.read_bytes(),str(name),'exec'),result.__dict__)
        return result
    with TemporaryDirectory() as d:
        prefix=Path('GRIM_Backend/po/calculation')
        dest=Path(d)/prefix
        dest.mkdir(parents=True)
        for file in ('small_roundings.py','joints.py'):
            shutil.copyfile(ROOT/prefix/file,dest/file)
        subprocess.run(['git','apply',str(HERE/'cutoff.patch')],cwd=d,check=True)
        new=load(small_roundings,dest/'small_roundings.py')
        with patch.dict(sys.modules,{new.__name__:new}):
            return load(joints,dest/'joints.py').Joints

Changed=separate()

@contextmanager
def trial(on=True):
    with patch.object(checks.m,'Joints',Changed if on else joints.Joints):
        yield
