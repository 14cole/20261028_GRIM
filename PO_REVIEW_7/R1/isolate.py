"""Apply only the new visibility method, keeping the old joint and step calculations."""
import ast,textwrap
from challenge import *

def run():
    src=Path(sys.argv[1])/'GRIM_Backend/po/calculation/mesh_estimate.py'
    source=src.read_text()
    c=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=='MeshBody')
    fn=next(n for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='_some')
    member=textwrap.dedent('\n'.join(source.splitlines()[fn.lineno-1:fn.end_lineno]))
    local={}
    exec(compile(member,str(src),'exec'),vars(m).copy(),local)
    with patch.object(m.MeshBody,'_some',local['_some']):
        trial('only')
if __name__=='__main__':run()
