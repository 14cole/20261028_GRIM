"""Generate private timing drivers from the frozen 0068 study."""
from pathlib import Path
def convert(src,name,repl):
    s=Path(src).read_text()
    for a,b in repl:
        assert s.count(a)==1
        s=s.replace(a,b)
    with Path('q',name).open('x') as f:f.write(s)

convert('frozen/drive.py','drive.py',[
    ("assert root in ('stock','shared')","assert root in ('stock','native','shared','repair','narrow','guard')"),
    ("if root=='shared':","if root!='stock':"),
    ("sys.path.insert(0,'extra')","sys.path.insert(0,'challenge')")])
convert('frozen/runner.py','runner.py',[])
