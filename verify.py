"""Offline comparison of the study tables with the observations. No solver imports."""
import json,gzip,hashlib,sys,tempfile,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
def check(ok):
    if not ok:raise ValueError('Evidence mismatch')
for line in (root/'SHA256SUMS.txt').read_text().splitlines():
    digest,rel=line.split('  ',1)
    p=root/rel
    check(p.resolve().is_relative_to(root) and not p.is_symlink())
    check(hashlib.sha256(p.read_bytes()).hexdigest()==digest)
with tempfile.TemporaryDirectory()as tmp:
    work=Path(tmp)
    for name in ('base','bounded','metrics'):
        folder=work if name=='base' else work/name
        folder.mkdir(exist_ok=True)
        for f,r in json.loads((root/'observations'/(name+'.json')).read_bytes()).items():
            check(Path(f).name==f and f.endswith('.json'if name=='metrics'else'.gz'))
            with (gzip.open(folder/f,'xt') if f.endswith('.gz') else (folder/f).open('x')) as file:json.dump(r,file)
    for p in root.glob('G2D-*.md'):shutil.copy(p,work)
    for prog in ('pack27','pack28','metricscheck'):
        subprocess.run([sys.executable,'-I','-B',str(root/'scripts'/(prog+'.py'))],cwd=work,check=True)
    for p in root.glob('G2D-*.csv'):check(p.read_bytes()==(work/p.name).read_bytes())
print('Inventory and both regenerated tables verified')
