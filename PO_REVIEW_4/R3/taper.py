"""Isolated one-pass weighting experiment. No application source is written."""
import inspect,textwrap
from cases import *
from trial import joints,CheckedJoints

def weight(foot,reach):
    # One inside the lower boundary, zero beyond the upper boundary.
    x=np.clip((1.+HALF-foot[:,:,None]/reach)/(2*HALF),0.,1.)
    return x*x*(3.-2.*x)

def weighted(source):
    replacements={
        "edges.part[some], reach.max())":"edges.part[some], (1.+HALF)*reach.max())",
        "over = foot[:, :, None] <= reach":"over = weight(foot, reach)",
        "short.share * ~over.any(axis=1)":"short.share * np.prod(1. - over, axis=1)",
        "short.share * (over[:, side] & ~over[:, 1 - side])":"short.share * over[:, side] * (1. - over[:, 1 - side])",
        "np.where(over, np.where(np.isfinite(foot), foot, 0.0)[:, :, None], 0.0)":
            "(over * np.where(np.isfinite(foot), foot, 0.0)[:, :, None])"
    }
    for old,new in replacements.items():
        assert source.count(old)==1,old
        source=source.replace(old,new)
    namespace=dict(vars(joints),weight=weight,HALF=HALF)
    exec(compile(textwrap.dedent(source),'<review-only>', 'exec'),namespace)
    return namespace['as_one']

class Taper(joints.Joints):
    as_one=weighted(inspect.getsource(joints.Joints.as_one))

    def _narrowed(self,low,high,gap,some,points,into,normals,rise,part):
        # Make upper-bound quantization small compared with a micrometer.
        while len(some) and (high-low).max()>1.e-10:
            mid=(low+high)/2
            on,way=self._covered(points[some]+mid[:,None]*into[some],into[some],
                                 normals[some],rise[some],part[some])
            low,high=np.where(on,low,mid),np.where(on,mid,high)
            gap[some[on]]=way[on]
        return high

class StableTaper(Taper):
    """Use the same search brackets for a contact common to two sweeps."""
    def _feet(self,points,into,normals,rise,part,farthest):
        endpoint=self.level
        while endpoint<farthest:endpoint*=2.
        foot,gap=super()._feet(points,into,normals,rise,part,endpoint)
        far=foot>farthest
        foot[far]=np.inf
        gap[far]=0.
        return foot,gap
