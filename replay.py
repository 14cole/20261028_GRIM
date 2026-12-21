"""Replay into a new directory with two pinned, locally available source exports."""
import os,sys
import subprocess
from pathlib import Path
from summarize import paths,report

def main():
    if len(sys.argv)!=2 or not __debug__:
        raise SystemExit("Usage: python -B replay.py NEW_OUTPUT_DIRECTORY")
    here=Path(__file__).resolve().parent
    out=Path(sys.argv[1]).resolve()
    G=Path(os.environ['G']).resolve()
    U=Path(os.environ['U']).resolve()
    if not (G/'ghost_backend').is_dir() or not (U/'shapes.py').is_file():
        raise SystemExit("Export the two pinned inputs and set G and U")
    env=dict(os.environ,G=str(G),PYTHONPATH=os.pathsep.join(map(str,[G,U,here])),
             GHOST_2D_MIRROR_LU='0',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    out.mkdir(exist_ok=False)
    for p,key,s,g in paths():
        (out/p).parent.mkdir(exist_ok=True)
        script={'second':'both','large':'scale'}.get(g,'experiment')+'.py'
        subprocess.run([sys.executable,'-B',str(here/script),key,str(s),str(out/p)],
                       cwd=out,env=env,check=True)
    os.chdir(out)
    report()
if __name__=='__main__':main()
