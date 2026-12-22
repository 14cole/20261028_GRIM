"""Prepare an isolated driver using the G2D-0061 frozen numerical kit."""
from pathlib import Path
import shutil
out=Path('lab')
shutil.copytree('base',out)
p=out/'run.py'
s=p.read_text()
def change(before,after):
    global s
    assert s.count(before)==1, before
    s=s.replace(before,after)
change("    saved=[]",'''    saved=[]
    pending=[]
    width=128 if ('half' in tag or 'combo' in tag) else 256
    if 'solo' in tag or 'combo' in tag:
        from ghost_backend.compressed import runtime
        original_build=runtime.hierarchical
        def single(oracle,*a,**kw):
            if getattr(oracle,'oracles',None):
                return None,'research sequential'
            return original_build(oracle,*a,**kw)
        runtime.hierarchical=single''')
change('angle_batch_size=256','angle_batch_size=width')
change('            i=len(saved)','''            live=x
            if width==128:
                # Reblock copies only in audit processes. Do not change live solve results.
                if not pending and rhs.shape[1]==128:
                    pending.append((rhs.copy(),x.copy()))
                    return live
                if pending:
                    assert rhs.shape[1]==128
                    first,prev=pending.pop()
                    rhs=np.column_stack((first,rhs))
                    x=np.column_stack((prev,x))
                else:
                    assert rhs.shape[1]==105
            i=len(saved)''')
change("            return x\n        sweep.solve=capture","            return live\n        sweep.solve=capture")
change('assert len(saved)==4','assert not pending and len(saved)==4')
change('        proxy=getattr','        width=width,proxy=getattr')
p.write_text(s)
