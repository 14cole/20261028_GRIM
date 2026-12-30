"""Single-process variant worker with optional Linux advisory locks for concurrent screening."""
from extras import extra,root,todo
import fcntl,sys
temp=root/'trial'
temp.mkdir(exist_ok=True)
def priority(case):
    t,f=case
    if sys.argv[1:]==['short'] and t=='B':return -2
    if t=='E':return -1
    if case in todo[:6]:return 0
    if t=='A' and f in [2.95,2.97]:return 1
    return 2
for t,f in sorted(todo,key=priority):
    if (temp/'stop').exists():break
    with (temp/f'{t}_{f:g}.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:continue
        extra(t,f)
