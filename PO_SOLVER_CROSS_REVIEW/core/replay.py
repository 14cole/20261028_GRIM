"""Rebuild derived tables in a temporary folder using only the packaged numerical fields."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,subprocess,sys,numpy as np
src=Path(__file__).resolve().parent
with TemporaryDirectory() as tmp:
 d=Path(tmp)
 for ext in ['*.npy','modes*.npz']:
  for f in (src/'raw').glob(ext):shutil.copy(f,d)
 shutil.copy(src/'page.html',d)
 # Temporary array containers for score.po only. No complete .grim response is reconstructed.
 with np.load(src/'raw'/'po_fields.npz') as g:
  for name in g:
   assert name.startswith('po_') and Path(name).name==name
   with (d/(name+'.grim')).open('wb') as out:np.savez(out,rcs_complex=g[name][:,:,None,:])
 for script in ['post','study','paired_check','viewer','audit']:
  subprocess.run([sys.executable,'-B',str(src/(script+'.py'))],cwd=d,check=True)
 files=list(d.glob('*.csv'))+[d/'PO_looks.html']
 for f in files:
  if f.read_bytes()!=(src/f.name).read_bytes():raise SystemExit('Rebuilt file differs on this system — '+f.name)
 print('Byte-identical tables and viewer',len(files))
