"""Find schedules on held-out geometries and record both real planner queries."""
import sys,math
from unittest.mock import patch
from plan import plans,fs
def probe(name,freq,cap):
    plan=plans(name,freq,cap-.22)
    width,room,jobs=original=plan[0]
    # Use exactly one call per width to preview the two-team plan.
    q=plan[-1]
    with patch.object(fs,'_plan',return_value=q[2]):
        after=fs._mixed_plan(original,dict(frequencies_ghz=freq),dict(assembly_threads=4,blas_threads=4),cap-.22,4)
    packs=lambda r:''.join(f"{j['frequency']:g}{j['selection']['selected'][0]}@{j['memory_gib']:.2f} " for j in r)
    print(name,cap,width if sum(sorted(r['memory_gib'] for r in jobs)[:width])<=room else 'fewer',after[0],packs(jobs),flush=True)
if __name__=='__main__':
    for case,lo,hi in [('pair',39,40),('magnet',47,48),('coat',53,54)]:
        for cap in [6.4,8.5]:
            probe(case,[2.,4.,6.,8.,float(lo),float(hi)],cap)
