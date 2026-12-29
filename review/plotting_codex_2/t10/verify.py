from pathlib import Path
import csv

root = Path(__file__).parent
def hashes(test):
    lines = (root/(test+'.txt')).read_text().splitlines()
    return {s.split()[0]:s.split()[-1] for s in lines if s.startswith(('isar_composite ','isar_image '))}
for l,r in [('small','small_scope'),('large','legacy')]:
    a,b = hashes(l), hashes(r)
    assert a['isar_composite']==b['isar_composite']
    if l=="small":
        assert a['isar_image']==b['isar_image']
    print(l,r,'all common image bytes agree')
for p in sorted(root.glob('*.csv')):
    with p.open() as fp:
        rows = list(csv.DictReader(fp))
    assert all(row['dialog']=='False' for row in rows)
    print(p.name,'largest gap (seconds)',max(float(r['gap_s']) for r in rows))
for name in ('whole','small','large'):
    if (root/('paint_'+name+'.txt')).exists():
        assert hashes(name)==hashes('paint_'+name)
        print(name,'same native images with natural Qt paint')
