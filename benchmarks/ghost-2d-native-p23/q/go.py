from panel import primary,cross,linear,stress
from harness import audit
from runner import one
import sys
g,i,width=sys.argv[1:4]
cases={'series':['circle%d_%d'%(p,n) for p in [2,3] for n in [80,160,320]],'trial':primary[:6],'audit':primary+cross+linear,'extra':stress,'threads':primary[::3],'project':primary[1::4],'tile':primary[4:7]}.get(g)
if cases:
    for k in cases[int(i)::int(width)]:
        audit(g,k,threads=4 if g=='threads' else 1)
