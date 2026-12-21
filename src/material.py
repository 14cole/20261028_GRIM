"""Isolated asymmetric sweeps. Always run in a new interpreter from the kit root."""
from pathlib import Path
import run
from run import solver,fs,execution_scope,compact_samples,automatic_options,run_fresh
def setup(name):
    if name=='foil':
        return run.load_geometry_snapshot(str(run.G/'ghost_backend/airfoil.geo'),{})+('inches',)
    path=Path(__file__).resolve().parents[1]/'fixtures'/(name+'.geo')
    return run.load_geometry_snapshot(str(path),{})+('meters',)
if __name__=='__main__':
    run.setup=setup
    run.run()
