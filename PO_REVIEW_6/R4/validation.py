"""Apply the fixed three-part variant to the remaining three new cases."""
from laws import *
data={}
started=start()
with (HERE/'validation_cost.csv').open('w') as fp:
    logger=csv.writer(fp,lineterminator='\n')
    logger.writerow('case family nose triangles solids irregular method direction extent_m used_m pieces traced tubes cpu_s wall_s peak_MiB'.split())
    for i in (1057,1074,1107):
        run(i,'quartered',logger,data)
        fp.flush()
np.savez_compressed(HERE/'validation.npz',**data)
np.savez_compressed(HERE/'validation_run.npz',cpu_s=time.process_time()-started[0],wall_s=time.perf_counter()-started[1],
                    peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
origin()
