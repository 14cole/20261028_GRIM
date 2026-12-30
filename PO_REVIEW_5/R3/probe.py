"""Run the exact-cutoff trial on temporary copies of the two submitted files."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch
from functools import lru_cache
import subprocess,sys,shutil

@lru_cache(None)
def candidate():
    from GRIM_Backend.po.calculation import joints,small_roundings
    def load(mod, path):
        copy=ModuleType(mod.__name__)
        copy.__file__=str(path)
        exec(compile(path.read_bytes(), str(path), 'exec'), copy.__dict__)
        return copy
    with TemporaryDirectory() as d:
        dst=Path(d)/'GRIM_Backend/po/calculation'
        dst.mkdir(parents=True)
        for mod in (joints,small_roundings):
            shutil.copyfile(mod.__file__,dst/Path(mod.__file__).name)
        subprocess.run(['git','apply',str(Path(__file__).resolve().with_name('probe.patch'))],cwd=d,check=True)
        rounding=load(small_roundings,dst/'small_roundings.py')
        with patch.dict(sys.modules,{rounding.__name__:rounding}):
            return load(joints,dst/'joints.py').Joints

@contextmanager
def checked():
    from GRIM_Backend.po.calculation import mesh_estimate as m
    with patch.object(m,'Joints',candidate()):
        yield
