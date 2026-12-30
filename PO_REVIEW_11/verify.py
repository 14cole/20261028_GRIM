"""Verify archived data, plots, repeated counts and all report links offline."""
from pathlib import Path
from zipfile import ZipFile
import re,subprocess,sys
ROOT=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Use Python without -O to enable all checks.')
for page in ROOT.rglob('*.md'):
    for name in re.findall(r'\]\(([^)#]+)',page.read_text(encoding='utf-8')):
        if not name.startswith(('http://','https://')):
            assert (page.parent/name).exists(),(page,name)
for path in ROOT.rglob('*.py'):compile(path.read_bytes(),str(path),'exec')
for path in ROOT.rglob('*.sh'):subprocess.run(['bash','-n',path],check=True)
archives=list(ROOT.rglob('*.npz'))
for path in archives:
    with ZipFile(path) as z:assert z.testzip() is None,path
print('Verified local report links, syntax and',len(archives),'field archives.',flush=True)
for path in ['aggregate.py','R1/check.py','R2/check.py','R3/check.py','R3/fine/check.py',
             'R4/check.py','R5/check.py','R6/check.py','R6/refine.py']:
    subprocess.run([sys.executable,'-B',ROOT/path],check=True)
