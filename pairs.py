"""One CPU per lane. Keep capture pairs separate from timed pairs."""
from pathlib import Path
import json,subprocess,sys,os,time
def launch(key,lane,first,last):
    os.sched_setaffinity(0,{lane})
    for rep in range(first,last+1):
        for i in range(2):
            arm=('base','radial')[(lane+rep+i)%2]
            tag=arm if rep==0 else 'time'+str(rep)+arm
            file=Path('work')/key/(tag+'.json')
            assert not file.exists()
            t=time.perf_counter()
            subprocess.run([sys.executable,'-B','large.py',key,arm,tag],check=True)
            elapsed=time.perf_counter()-t
            file.with_suffix('.wall').write_text(str(elapsed))
if __name__=='__main__':launch(sys.argv[1],*map(int,sys.argv[2:]))
