"""Select main, the archived v1 witness, or one arithmetic-scope sensitivity in memory."""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ['GRIM_ROOT']).resolve()
sys.path[:0] = [str(ROOT / 'tools/GHOST'), str(HERE.parent / 'guard')]
from ghost_backend.twod.assembly import thin_gap
from precision_frame import edited


def install(mode):
    if mode == 'main':
        return
    source = edited(Path(thin_gap.__file__).read_text())
    if mode == 'all':
        start = source.index('    def relative_height(points):')
        end = source.index('    from decimal import Decimal, localcontext', start)
        source = source[:start] + '    close = np.ones(len(outer0), dtype=bool)\n' + source[end:]
    elif mode != 'v1':
        raise ValueError(mode)
    exec(compile(source, '<frame_scope_'+mode+'>', 'exec'), thin_gap.__dict__)
