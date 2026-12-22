"""Extend the post-validation design to the other paired transmission operator."""
from pathlib import Path
import shutil
shutil.copytree('late','shared')
p=Path('shared/ghost_backend/compressed/sharing.py')
s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('for a paired regional assembly only','for transmission operators only')
replace("    return type(oracle) is PairedOracle and getattr(oracle,'partner_spool',None) is None","""    from ghost_backend.compressed.coefficients import PairedNativeOracle
    native=(type(oracle) is PairedNativeOracle and
            all(source.kind=='dielectric' for source in oracle.oracles))
    return (type(oracle) is PairedOracle or native) and getattr(oracle,'partner_spool',None) is None""")
replace('    if late:\n        for a,b in zip(left.near,right.near,strict=True):\n            left.checkpoint()\n            try_store(a,b)', '''    # Both calibration and validation have finished. No partial reads.
    for a,b in zip(left.near,right.near,strict=True):
        left.checkpoint()
        try_store(a,b)''')
replace("        logical_bytes=sum(t.nbytes for t in blocks))","""        logical_bytes=sum(t.nbytes for t in blocks))
    if right.evidence['saved_bytes']>=8*1024**2:
        from ghost_backend.execution.memory import release_free_heap
        release_free_heap()""")
replace("    def __getitem__(self,key):\n        return self.unpack()[key]", """    def __getitem__(self,key):
        # Required by the operator's independent integrity scan.
        return self.unpack()[key]""")
p.write_text(s)
shutil.copytree('lab','extra')
src=Path('prior/extra.py').read_text()
part=src.split("p.write_text(p.read_text().replace('def make(g,key):','''")[1].split("'''")[0]
p=Path('extra/portfolio.py')
p.write_text(p.read_text().replace('def make(g,key):',part))
