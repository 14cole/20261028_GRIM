"""Build read-only research inputs in new scratch roots. No in-place application."""
import hashlib,json,shutil,sys
from pathlib import Path

def make(source,out,arm):
    if arm not in ('candidate','memory','accuracy'):
        raise ValueError('unknown research arm')
    edits=json.loads((Path(__file__).resolve().parent/'changes'/(arm+'.json')).read_bytes())
    changes={}
    for item in edits:
        rel=Path('ghost_backend')/item['file']
        if rel.is_absolute() or '..' in rel.parts or rel.suffix!='.py':
            raise ValueError('invalid path')
        blob=(source/rel).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=item['source']:
            raise ValueError('unexpected source '+str(rel))
        lines=blob.replace(b'\r\n',b'\n').decode().splitlines(keepends=True)
        for i,j,insert in reversed(item['edits']):
            lines[i:j]=insert
        result=''.join(lines).encode()
        if b'\r\n' in blob:result=result.replace(b'\n',b'\r\n')
        if hashlib.sha256(result).hexdigest()!=item['output']:
            raise ValueError('output mismatch '+str(rel))
        changes[rel]=result
    shutil.copytree(source,out/arm)
    for rel,data in changes.items():
        (out/arm/rel).write_bytes(data)

if __name__=='__main__':
    for arm in ['candidate','memory','accuracy']:
        make(Path(sys.argv[1]),Path(sys.argv[2]),arm)
