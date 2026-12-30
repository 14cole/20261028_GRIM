"""Missing 3 GHz trial, lower resolution controls and the 5 GHz held orientation."""
from bare import *
import fast
task=sys.argv[2]
if task=='swept':
    g=fast.ds.geo
    g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
    g.TIP_MM=4/fast.ds.long.factor
    solve(4,5,8,16,'swept')
elif task=='fins3':
    fast.HERE=HERE
    fast.run('full',4,3)
else:
    solve(3,int(task),8,16,'trial')
