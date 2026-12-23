import sys
from cases77 import *
from harness import audit
group,i,n=sys.argv[1:4]
cases={'audit':panel+extra+poly,'threads':panel[::3],'project':panel[1::4],'tile':panel[:3],'large':large,'series':['cyl192','cyl768']}[group]
for case in cases[int(i)::int(n)]:
    audit(group,case,threads=4 if group=='threads' else 1)
