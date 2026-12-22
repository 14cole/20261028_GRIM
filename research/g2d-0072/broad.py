"""Sequential within a pair, alternating order. One logical CPU per timing lane."""
from pair import pairs
from probe import arms
from run_audit import panel
import sys
lane=int(sys.argv[1])
for i in range(lane,len(panel),2):
    for group,policy in [('auto','automatic'),('compressed','compressed')]:
        a,b='refined','combined'
        if ((i+i//2)%2)^(group=='compressed'):a,b=b,a
        pairs(group,[panel[i]],a,b,policy=policy)
