import json, csv
from pathlib import Path

def read(side):
    return json.loads((Path(__file__).parent/side/'observations.json').read_text())['status']

a,b=read('stock'),read('patched')
assert len(a)==len(b)==15 and sum(v=='FAIL' for v in a.values())==7
assert a['Frequency.test_joint']=='FAIL' and a['Geometry.test_outline']=='PASS'
assert b==dict(a,**{'Frequency.test_joint':'PASS'})
for side,num in [('stock',3),('patched',0)]:
    with (Path(__file__).parent/side/'levels.csv').open() as fp:
        z=[abs(float(x['difference_dB'])) for x in csv.DictReader(fp) if x['test']=='joint_8.835']
    assert len(z)==24 and sum(v>3 for v in z)==num
    if not num:assert max(z)<=1.e-6
print("Only the joint test changed. The outline and controls still pass.")
