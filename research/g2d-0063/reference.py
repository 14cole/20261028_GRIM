"""Independent larger dense reference. Keep the compressed request budget unchanged."""
from campaign import *
available=int(Path('/sys/fs/cgroup/memory.max').read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())
if available<7*2**30:raise MemoryError('need 7 GiB free including headroom')
print(available,flush=True)
# Use the public run option for this additional offline reference only.
import shutil
kit=Path('dense6')
shutil.copytree('base',kit)
p=kit/'run.py'
s=p.read_text()
assert s.count('budget=5. if dense or')==1
p.write_text(s.replace('budget=5. if dense or','budget=6. if dense else 5. if '))
k='wideinsert_16_2.5'
run(Path('large')/k,k,'ref','ref',threads=4,kit=str(kit))
