"""Reproducible source overlays on a private copy. No product flags."""
import shutil
from pathlib import Path
root=Path(__file__).resolve().parent
for name in ['early','late']:
    shutil.copytree('parent',name)
    c=Path(name)/'ghost_backend/compressed'
    shutil.copyfile(root/'sharing.py',c/'sharing.py')
    p=c/'hmatrix.py'
    s=p.read_text()
    def replace(a,b):
        global s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if name=='early':
        replace('    def store_near(index, result):','''    from . import sharing
    stream = sharing.prepare(oracle, targets)
    def store_near(index, result):''')
        replace('        if partner_spool is not None:\n            partner_spool.store_near','''        if stream:
            sharing.try_store(blocks[0],blocks[1])
        if partner_spool is not None:
            partner_spool.store_near''')
        # This hook is local to the only eligible pair builder.
        replace('    _assemble(oracle, targets)\n    return targets','''    _assemble(oracle, targets)
    from . import sharing
    if sharing.eligible(oracle):
        sharing.finish(*targets,late=False)
    return targets''')
    else:
        replace('    _assemble(oracle, targets)\n    return targets','''    _assemble(oracle, targets)
    from . import sharing
    if sharing.prepare(oracle,targets):
        sharing.finish(*targets,late=True)
    return targets''')
    replace('    def load(self):\n        pass','''    def load(self):
        if getattr(self,'_cold',False):
            from .sharing import restore
            restore(self)''')
    replace("        self.verify_integrity('after assembly, before rebuild')","""        self.verify_integrity('after assembly, before rebuild')
        from .sharing import before_rebuild
        before_rebuild(self)""")
    p.write_text(s)
shutil.copytree('base','lab')
p=Path('lab/run.py')
s=p.read_text().replace("'geometry_coefficients','max_rank'","'shared_blocks','saved_bytes','logical_bytes','geometry_coefficients','max_rank'")
assert 'saved_bytes' in s
p.write_text(s)
