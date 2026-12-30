"""Offline audit from the review checkout. Checks use NumPy, pandas and Matplotlib."""
import re,sys,subprocess
from zipfile import ZipFile
from pathlib import Path

HERE=Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Enable Python assertions to verify this review.')

def files():
    for report in HERE.rglob('*.md'):
        for path in re.findall(r'\]\(([^)#]+)',report.read_text(encoding='utf-8')):
            if not path.startswith(('https://','http://')):
                assert (report.parent/path).exists(),(report,path)
    for script in HERE.rglob('*.py'):
        compile(script.read_bytes(),str(script),'exec')
    for script in HERE.rglob('*.sh'):
        subprocess.run(['bash','-n',script],check=True)
    archives=list(HERE.rglob('*.npz'))
    for path in archives:
        with ZipFile(path) as z:assert z.testzip() is None,path
    print('Verified local links, Python and Bash syntax and',len(archives),'NPZ archives.',flush=True)

if __name__=='__main__':
    files()
    subprocess.run([sys.executable,"-B",HERE/"aggregate.py"],check=True)
    subprocess.run([sys.executable,'-B',HERE/'finer.py','5','check'],check=True)
    for sub in ['R2/strips','R2/wall','R4/refined','R5/axial']+[f'R{i}' for i in range(1,7)]:
        subprocess.run([sys.executable,'-B',HERE/sub/'check.py'],check=True)
