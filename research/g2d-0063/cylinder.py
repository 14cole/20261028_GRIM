"""New tests track the physical series for the 400:1 core before any audit against dense LU."""
from campaign import *
import shutil
p=Path('core400')
shutil.copytree('base',p)
f=p/'portfolio.py'
f.write_text(f.read_text().replace("'2 100 0 1 0'","'2 400 0 1 0'"))
for n in [192,384,1024]:
    audit('refine400','cyl'+str(n),['new'],kit=str(p))
