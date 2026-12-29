"""in memory only: the skin beside a joined edge rises as far as every point of the way to its walls, not only as far as the bends that count"""
import inspect, textwrap
from my import *
src=textwrap.dedent(inspect.getsource(SR.Roundings._join))
old="        # The skin bulges along the edge as well"
old=[l for l in src.splitlines() if 'The skin bulges along the edge as well' in l][0]
pad=old[:len(old)-len(old.lstrip())]
new=[pad+"every_ = np.flatnonzero((way.stop <= reach) & (spot[way.bend] >= 0))",pad+"rows_ = spot[way.bend[every_]]",pad+"far_ = way.point[every_] - start[rows_] - middle[rows_]",pad+"for k in (0, 1):",pad+"    np.maximum.at(clear[:, k], rows_, np.einsum('ij,ij->i', far_, normals[rows_, k]))"]
src=src.replace(old,'\n'.join(new+[old])); space=vars(SR); exec(compile(src,'patched_join','exec'),space); PATCHED=space.pop('_join'); PLAIN=SR.Roundings._join
class fix:
    def __enter__(s): SR.Roundings._join=PATCHED
    def __exit__(s,*a): SR.Roundings._join=PLAIN
