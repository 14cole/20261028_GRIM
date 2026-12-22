"""Try an identically meshed dense reference under the existing host guard after all pressure runs."""
from campaign import *
k='wideinsert_16_2.5'
d=Path('large')/k
for a in ['new','stock']:
    run(d,k,a,a)
if len(sys.argv)>1:
    available=int(Path('/sys/fs/cgroup/memory.max').read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())
    print('available',available,'bytes')
    if available<6.25*2**30:raise RuntimeError('leave headroom')
    run(d,k,'ref','ref',threads=4)
