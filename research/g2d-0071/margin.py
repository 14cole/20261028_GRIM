"""Independent replay of the strict fallback, using two extra cross fit seeds."""
from run_audit import check
for rep in [0,1]:
    for k in ['pecnear','xfer_p2','skew400','extreme']:
        check('margin'+str(rep),k,['refined'],'proj',rep)
