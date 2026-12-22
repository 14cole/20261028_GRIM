"""Re-measure all overlapping CPU intervals in whole blocks. Never overwrite measurements."""
from pathlib import Path
import os,sys,subprocess,time
from panel import CASES
d=Path(__file__).resolve().parent
# Time windows including guard bands. Retain original samples as scheduling diagnostics.
blocks=[('loose',2),('notch',2),('magnet',2),('islands',1),('shield',1),('offset',2)]
def replace(k,j):
    return (k,j) in blocks or k=='freshstrips'
def run(k,j):
    order=['stock','stream','radial','joint'] if k=='freshstrips' else ['stock','joint']
    if (j+(0 if k=='freshstrips' else CASES.index(k)))%2:order.reverse()
    for arm in order:
        tag='timecompressed'+arm+str(j)
        t=time.monotonic()
        subprocess.run([sys.executable,'-B','job.py',k,'compressed',arm,tag],
            check=True,env=dict(os.environ,G59_OUT='repeat'))
        (d/'repeat'/k/(tag+'.wall')).write_text(str(time.monotonic()-t))
if __name__=='__main__':
    i=int(sys.argv[1])
    group=[blocks[:3],blocks[3:],[('freshstrips',j) for j in range(3)]][i]
    for k,j in group:run(k,j)
