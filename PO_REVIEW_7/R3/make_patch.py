"""Print a line-ending aware diff of the two local changes. The project is read-only."""
from difflib import unified_diff
import inspect
from pathlib import Path
import sys
import textwrap
from trial import m,all_sides,bend_check,radius_check,HERE

def diff():
    path=Path(m.__file__)
    rel='GRIM_Backend/po/calculation/mesh_estimate.py'
    assert path.as_posix().endswith(rel)
    endings='\r\n' if b'\r\n' in path.read_bytes() else '\n'
    before=after=path.read_text()
    for fn in (bend_check(),radius_check()):
        old=inspect.getsource(getattr(m._Bounces,fn.__name__))
        assert before.count(old)==1
        after=after.replace(old,textwrap.indent(fn.candidate_source,'    '))
    assert after.count('class _Bounces:')==1
    after=after.replace('class _Bounces:',inspect.getsource(all_sides)+'\n\nclass _Bounces:')
    compile(after,'<standalone candidate>','exec')
    def lines(s):return s.replace('\n',endings).splitlines(keepends=True)
    return ''.join(unified_diff(lines(before),lines(after),'a/'+rel,'b/'+rel))

if __name__=='__main__':
    patch=diff()
    review='\n'.join(row.rstrip() for row in patch.splitlines())+'\n'
    if sys.argv[1:]==['review']:
        (HERE/'local.diff').write_text(review)
    else:
        assert review==(HERE/'local.diff').read_text()
        sys.stdout.buffer.write(patch.encode())
