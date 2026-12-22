"""Separate processes, sequential large problems, no solver forecast overrides."""
from campaign import *
for k,order in [('wideember_8.2_2',['parent','lean','solo']),('wideinsert_16_2.5',['solo','lean','parent'])]:
    for a in order:
        limit=Path('/sys/fs/cgroup/memory.max')
        if limit.exists() and limit.read_text().strip()!='max':
            for i in range(180):
                if int(limit.read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())>5*1024**3:
                    break
                time.sleep(2)
            else:raise MemoryError('insufficient host headroom')
        run(Path('scale')/k,k,a,'time'+a,backend='automatic')
