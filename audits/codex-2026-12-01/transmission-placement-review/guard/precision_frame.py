"""Build a narrow panel-local coordinate fix as an unapplied source patch."""
from pathlib import Path
import difflib, inspect, os
import numpy as np

HELPER = '''
def _collinear_frames(outer0, outer1, inner0, inner1, tangent, inner_length, normal, rtol):
    """Accurate foot, signed height and normal components for cancellation-prone pairs."""
    # Cancellation in h or n.tangent can exceed the requested tolerance if both
    # endpoints are nearly on the same line. The cutoff only selects arithmetic.
    def relative_height(points):
        dx = points - inner0
        return abs(dx[:, 1] * tangent[:, 0] - dx[:, 0] * tangent[:, 1]) / inner_length
    close = np.maximum(relative_height(outer0), relative_height(outer1)) < 32 * np.finfo(float).eps / max(rtol, np.finfo(float).eps)
    if not np.any(close):
        return None
    from decimal import Decimal, localcontext
    frame = np.zeros((len(close), 6))
    def point(array, i):
        return tuple(Decimal.from_float(float(x)) for x in array[i])
    with localcontext() as context:
        context.prec = 70
        for i in np.flatnonzero(close):
            a, b, c, d, n = (point(array, i) for array in (outer0, outer1, inner0, inner1, normal))
            vx, vy = d[0]-c[0], d[1]-c[1]
            length = (vx*vx + vy*vy).sqrt()
            def project(x, y):
                return (vx*x + vy*y)/length, (vx*y - vy*x)/length
            frame[i] = (*project(a[0]-c[0], a[1]-c[1]), *project(b[0]-a[0], b[1]-a[1]), *project(*n))
    return close, frame

'''
def edited(src):
    pos=src.index('def thin_gap_moments(');src=src[:pos]+HELPER+src[pos:]
    pos='    qt, qw = _gauss(OUTER_ORDER)'
    assert src.count(pos)==1
    src=src.replace(pos,'    local = _collinear_frames(outer0, outer1, inner0, inner1, tangent, inner_length, normal, rtol)\n'+pos)
    marker='        blocks = []\n        for part in parts:'
    assert src.count(marker)==1
    src=src.replace(marker,'''        origins, tangents, normals = inner0[rows], tangent[rows], normal[rows]
        if local is not None:
            close, frames = local
            use = close[pair]
            if np.any(use):
                selected = use.repeat(len(qt))
                frame = frames[pair[use]]
                x[selected] = (frame[:, None, :2] + xi[use, :, None] * frame[:, None, 2:4]).reshape(-1, 2)
                origins[selected] = 0.
                tangents[selected] = [1., 0.]
                normals[selected] = np.repeat(frame[:, 4:6], len(qt), axis=0)
        blocks = []
        for part in parts:''')
    src=src.replace('_inner(x, inner0[rows], tangent[rows], inner_length[rows], normal[rows],','_inner(x, origins, tangents, inner_length[rows], normals,')
    return src

def install(module):
    src=Path(module.__file__).read_text()
    trial=edited(src)
    exec(compile(trial, '<compensated thin_gap.py>', 'exec'),module.__dict__)

if __name__=='__main__':
    p='tools/GHOST/ghost_backend/twod/assembly/thin_gap.py'
    path=Path(os.environ['GRIM_ROOT'])/p;src=path.read_bytes().decode()
    crlf='\r\n' in src
    trial=edited(src.replace('\r\n','\n'))
    if crlf:trial=trial.replace('\n','\r\n')
    Path('compensated-frame.patch').write_bytes(''.join(difflib.unified_diff(src.splitlines(True),trial.splitlines(True),fromfile='a/'+p,tofile='b/'+p)).encode())
