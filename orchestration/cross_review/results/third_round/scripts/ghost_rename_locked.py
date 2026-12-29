"""CEM Tools, rename copies in the same folder with overwrite, when one target can't be replaced (on Windows: it is open in another program)."""
import sys; from assembly_lab import *
import pathlib
from ghost_backend.data_tools.cem_tools import operations as op
d0=fresh("c3"); real=os.replace; realp=pathlib.Path.replace
def show(folder): return {p.name:p.read_text() for p in sorted(folder.iterdir())}
def go(title,names,kw,rep,locked,**o):
    d=d0/str(len(list(d0.iterdir()))); d.mkdir()
    for n in names: (d/n).write_text("content of "+n)
    def guard(src,dst,*a,**k):
        if Path(dst).name in locked: raise PermissionError(13,"The process cannot access the file because it is being used by another process",str(src),None,str(dst))
        return real(src,dst,*a,**k)
    os.replace=guard; pathlib.Path.replace=lambda self,t: (guard(self,t),Path(t))[1]
    try: r=op.rename_files(d,d,kw,rep,**o); s="ok, wrote "+",".join(p.name for p in r.written)
    except Exception as e: s=type(e).__name__+": "+str(e)[-150:].replace(str(d),"")
    finally: os.replace=real; pathlib.Path.replace=realp
    after=show(d); lost=[n for n in names if "content of "+n not in after.values()]
    print(title,"|",s,"|",after,"| CONTENT LOST:",lost,flush=True)
go("chain, last target locked",["a.grim","aa.grim","aaaa.grim"],"a","aa",["aaaa.grim"],overwrite=True)
go("chain, first target locked",["a.grim","aa.grim"],"a","aa",["aa.grim"],overwrite=True)
go("copies a->b over old b, last locked",["a1.grim","a2.grim","b1.grim","b2.grim"],"a","b",["b2.grim"],overwrite=True)
go("nothing locked",["a.grim","aa.grim"],"a","aa",[],overwrite=True)
