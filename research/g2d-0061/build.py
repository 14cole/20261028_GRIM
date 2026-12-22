"""Create an isolated proxy variant of the pinned tools/GHOST from its checked source."""
from pathlib import Path
from hashlib import sha256
import shutil,sys,re
here=Path(__file__).resolve().parent
def checked(blob,digest):
    if sha256(blob).hexdigest()!=digest:raise ValueError('input or output revision drift')
    return blob
def build(base,target):
    p=Path('ghost_backend/compressed')
    src=checked((base/p/'hmatrix.py').read_bytes(),'33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b')
    patch=checked((here/'hmatrix.patch').read_bytes(),'51c202297da9ee657824c6cbeb15e7000f71732a3da87aa599d3f13c59b84833')
    impl=checked((here/'nested.py').read_bytes(),'e02d7bfdb6726e59bb2b0b4b2249d2aa78f6d96ff11347d0f9525e53fa27f331')
    lines=src.replace(b'\r\n',b'\n').splitlines(True)
    for h in reversed(patch.split(b'@@ -')[1:]):
        num=int(h.split(b',')[0])-1
        body=h.splitlines(True)[1:]
        minus=[s[1:] for s in body if s[:1] in (b' ',b'-')]
        plus=[s[1:] for s in body if s[:1] in (b' ',b'+')]
        if lines[num:num+len(minus)]!=minus:raise ValueError('wrong patch context')
        lines[num:num+len(minus)]=plus
    final=checked(b''.join(lines),'42376a0b7e03e4354b1e105c00771e9369f42fbfdb4edc044585af9d27d163f7')
    if target.exists() or (base/p/'nested.py').exists() or base.resolve() in target.resolve().parents:raise ValueError('require clean, separate paths')
    shutil.copytree(base,target,ignore=shutil.ignore_patterns('__pycache__'))
    (target/p/'nested.py').write_bytes(impl)
    (target/p/'hmatrix.py').write_bytes(final)
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
