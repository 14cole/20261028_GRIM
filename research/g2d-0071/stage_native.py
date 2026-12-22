"""Build private research trees from pinned source. No product checkout writes."""
from pathlib import Path
from hashlib import sha256
import shutil
from build import change

def stage():
    target=Path('built')
    shutil.copytree('stock',target)
    twod=target/'ghost_backend/twod'
    source=Path('base/native')
    op=twod/'operators.py'
    names={'radial':('_integrate_linear_touching_pairs_sk_batched','base','moments','batch'),
           'panels':('_integrate_linear_pairs_box_sk_batched','stock','panels','adapter')}
    manifest={}
    for mod,(fn,old,lib,entry) in names.items():
        binary='lib'+lib+'.so'
        shutil.copyfile(source/binary,twod/binary)
        manifest[binary]=sha256((twod/binary).read_bytes()).hexdigest()
        code=(source/(mod+'.py')).read_text().split('def install():')[0]
        code=code.replace('from ghost_backend.twod import operators as op','from . import operators as op\nfrom ._near_loader import resolve')
        if mod=='radial':
            code=code[:code.index('radial=ct.CDLL')]+'''def _library():
    function = resolve("libmoments.so","radial")
    if function is not None:
        function.argtypes=[I,I,P,P,F,F]+[P]*9+[I]*3+[P,P]
        function.restype=I
    return function
radial=_library()
'''+code[code.index('base=op.'):]
            code=code.replace('if geometry is None','if radial is None or geometry is None')
        else:
            code=code[:code.index('    try: fn=')]+'''    fn=resolve("libpanels.so","panel59")
    if fn is None:return None
'''+code[code.index('    fn.argtypes='):]
            code=code.replace('return None if status else (g,d)','return None if status or not (np.isfinite(g).all() and np.isfinite(d).all()) else (g,d)')
            code=code.replace('if (not elements','if (native is None or not elements')
        code=code.replace(old+'=op.'+fn,old+'=op._python'+fn)
        (twod/('_near_'+mod+'.py')).write_text(code)
        change(op,'def '+fn+'(', 'def '+fn+'''(*args, **kwargs):
    from ._near_'''+mod+''' import '''+entry+'''
    return '''+entry+'''(*args, **kwargs)


def _python'''+fn+'(')
    (twod/'_near_loader.py').write_text('''"""Local fixed-name Linux research kernels. Never download or build during solve."""
from pathlib import Path
import ctypes
import hashlib
import sys

PINNED = '''+repr(manifest)+'''

def resolve(name, symbol):
    if sys.platform != 'linux' or name not in PINNED:
        return None
    path = Path(__file__).resolve().with_name(name)
    try:
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != PINNED[name]:
            return None
        return getattr(ctypes.CDLL(str(path)), symbol)
    except (OSError, AttributeError):
        return None
''')
    return manifest
if __name__=='__main__':print(stage())
