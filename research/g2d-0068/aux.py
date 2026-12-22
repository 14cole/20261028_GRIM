"""Non-overlapping per-lane verification jobs after normal comparisons."""
import sys,subprocess,time,json
from pathlib import Path
from runner import one
if __name__=='__main__':
    for i,k in enumerate(['duet','mantle']):
        d=Path('data/warm')/k
        d.mkdir(parents=True,exist_ok=True)
        for arm in (['stock','shared'] if not i else ['shared','stock']):
            t=time.perf_counter()
            subprocess.run([sys.executable,'q/warm.py',arm,k],check=True)
            (d/(arm+'.wall')).write_text(str(time.perf_counter()-t))
