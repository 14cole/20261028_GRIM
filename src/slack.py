"""Bounded research reservation for dense workers. Never shrink grants or assume peak RSS from measurements."""
import math
def pad(records,width,available):
    if not records or width<2 or len(records)<width or any(r.get('temporary_disk_bytes') for r in records):return 0.
    def size(r):return max(r['memory_gib'],r.get('paired_memory_gib',0.))
    if any(not 0<size(r)<math.inf for r in records):return 0.
    dense=[r for r in records if r['selection']['selected']=='dense']
    if not dense:return 0.
    # Protect every possible cohort including partner allowances, not just the cheapest wave.
    free=available-math.fsum(sorted(map(size,records),reverse=True)[:width])
    if not 0<free<math.inf:return 0.
    extra=min(.25,.75*free/min(width,len(dense)))
    for r in dense:
        r['memory_gib']+=extra
        if 'paired_memory_gib' in r:r['paired_memory_gib']=size(r)
    return extra
