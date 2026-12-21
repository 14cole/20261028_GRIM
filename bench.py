"""One end-to-end solve per process. Three paired repetitions. No residual hook while timing."""
import os,subprocess,sys,time,json
from pathlib import Path
from shapes import CASES
out=Path('work/run')
def main(lane,mode,rounds):
    assert mode in ('auto','compressed') and 0<=lane<4
    os.sched_setaffinity(0,{lane})
    # Different families on each lane, reverse the first method on alternate cases.
    members=[CASES[j] for j in ([0,7,8,15],[1,6,9,14],[2,5,10,13],[3,4,11,12])[lane]]
    for j in range(rounds):
        start=0 if j==0 else len(members)-j
        for k in members[start:]+members[:start]:
            for i in range(2):
                arm=('base','radial')[(j+i+CASES.index(k))%2]
                tag='time'+mode+str(j)+arm
                print(lane,k,tag,flush=True)
                path=out/k/(tag+'.json')
                assert not path.exists()
                t=time.perf_counter()
                subprocess.run([sys.executable,'-B','run.py',k,mode,arm,tag],check=True)
                took=time.perf_counter()-t
                assert 'process' in json.loads(path.read_bytes())
                path.with_suffix('.wall').write_text(str(took))
if __name__=='__main__':
    main(int(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
