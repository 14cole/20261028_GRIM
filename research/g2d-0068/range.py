"""Run one independent held-out broadband frequency sequence using paired order."""
from runner import pair
from pathlib import Path
import sys,time

def free():
    c=Path('/sys/fs/cgroup')
    return (int((c/'memory.max').read_text())-int((c/'memory.current').read_text()))/2**30
if __name__=='__main__':
    case=sys.argv[1]
    for i in range(1,11):
        # Dispatch headroom only. All solver memory limits remain in force.
        while free()<3.9:time.sleep(2)
        pair('range',case,i,(i+(case=='duet'))%2,gb=3.0)
