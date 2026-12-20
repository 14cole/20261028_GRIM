"""Research copy only. One scalar per target list, outside the validation code."""
from pathlib import Path
import sys,shutil
base,out=[Path(v).resolve() for v in sys.argv[1:]]
assert not out.exists() and base not in out.parents
shutil.copytree(base/'tools'/'GHOST',out/'tools'/'GHOST',symlinks=True)
p=out/'tools/GHOST/ghost_backend/compressed/hmatrix.py'
assert not p.is_symlink()
s=p.read_text()
key="                targets_tolerance=[t * float(__import__('os').getenv('ALLOW','1')) for t in targets_tolerance]"
assert s.count(key)==1
p.write_text(s.replace(key,key+"""
                variant=__import__('os').getenv('STUDY_VARIANT','base')
                if variant!='base':
                    from allowance import multiplier
                    targets_tolerance=[tol*multiplier(variant,t,a,b,columns) for tol,t in zip(targets_tolerance,targets)]
"""))
