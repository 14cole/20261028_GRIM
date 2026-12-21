"""Alternate orders in fresh processes, requiring equality to captured results per arm."""
import os,subprocess,json,time,sys
from pathlib import Path

def one(key,mode,tag,threads=1):
    name=Path('work')/key/tag
    assert not name.with_suffix('.json').exists()
    start=time.perf_counter()
    subprocess.run([sys.executable,'-B','compare.py',key,mode,tag,'0',str(threads)],check=True)
    name.with_suffix('.wall').write_text(str(time.perf_counter()-start))
if __name__=='__main__':
    for ix,key in enumerate(sys.argv[2:]):
        modes=dict(far=['base','lean','adj'],share=['base','radial','dual','together'],large=['base','together'])[sys.argv[1]]
        for j in range(3):
            arms=modes[::-1] if (ix+j)%2 else modes
            if j==2 and len(modes)>2:arms=arms[1:]+arms[:1]
            for arm in arms:
                one(key,arm,'time'+sys.argv[1]+str(j)+arm)
