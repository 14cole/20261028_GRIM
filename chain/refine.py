"""Double angular density only. Compare identical requests on the same geometry."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import solve
from ghost_backend.assembly.fields import make_delta_grim
from near_null import run
import numpy as np

if __name__=='__main__':
    original=Path.cwd()
    with TemporaryDirectory(dir='.') as folder:
        try:
            os.chdir(folder)
            solve.AZ=np.arange(0.,360.,1.5)
            for name in ('small','large'):
                solve.run(name,48,solve.F)
            make_delta_grim('small48.grim','large48.grim','change.grim')
            run(spacing=1.5)
        finally:
            os.chdir(original)
