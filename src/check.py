"""Read only published data. Verify hashes and recompute every scorecard table."""
from pathlib import Path
import hashlib, tempfile, csv, json, sys
import numpy as np
import tables

def files():
    seen=set()
    for line in Path('SHA256SUMS.txt').read_text().splitlines():
        h,p=line.split('  ',1)
        path=Path(p)
        if (path.is_absolute() or '..' in path.parts or path.is_symlink() or p in seen or
                hashlib.sha256(path.read_bytes()).hexdigest()!=h):
            raise ValueError('invalid or altered record '+p)
        seen.add(p)
    actual={str(p.as_posix()) for p in Path('.').rglob('*')
            if p.is_file() and not set(p.parts).intersection({'.git','__pycache__','SHA256SUMS.txt'})}
    assert seen==actual,actual.symmetric_difference(seen)
    return len(actual)
def main():
    if not __debug__:raise ValueError('requires assertions')
    count=files()
    for p in Path('.').rglob('*.json'):
        if '.git' not in p.parts:json.loads(p.read_text(),parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    for p in Path('mono').glob('*-dense-fast.npy'):
        d=np.load(p,allow_pickle=False);h=np.load(str(p).replace('-dense-','-standard-'),allow_pickle=False)
        assert d.shape==h.shape==(361,2)
        a=tables.read(p.with_suffix('.json'))['agreement']
        peak=abs(d).max(axis=0)
        w=abs(d)/peak>=1.e-4
        ratio=h[w]/d[w]
        for key,v in [('field',(abs(d-h)/peak).max()),('phase',abs(np.angle(ratio,deg=True)).max()),('db',abs(20*np.log10(abs(ratio))).max())]:
            assert np.isclose(v,a[key],rtol=1e-8,atol=1e-15)
    with tempfile.TemporaryDirectory() as folder:
        dst=Path(folder)
        tables.generate(dst)
        assert sorted(x.name for x in dst.glob('*'))==sorted(x.name for x in Path('tables').glob('*'))
        for table in dst.glob('*.csv'):
            assert table.read_bytes()==(Path('tables')/table.name).read_bytes(),table
    print('Verified',count,'artifacts and all generated tables.')
if __name__=='__main__':main()
