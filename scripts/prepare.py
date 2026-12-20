"""Create a separate experiment copy. No endpoint, native, forecast or validation edits."""
from pathlib import Path
import sys,shutil
before,after=map(lambda p:Path(p).resolve(),sys.argv[1:])
path=Path('tools/GHOST/ghost_backend/compressed/hmatrix.py')
assert (before/path).is_file() and not after.exists() and before not in after.parents
shutil.copytree(before,after,symlinks=False)
s=(after/path).read_text()
old="        seed = None\n    covered = len(np.unique(np.searchsorted(tree.stop[leaves], rows, side='right')))"
assert s.count(old)==1
(after/path).write_text(s.replace(old,'''        if __import__('os').getenv('STUDY_REPAIR')=='yes' and _paired_densities(targets):
            from repair import plan
            rows=plan(first,rows)
'''+old))
