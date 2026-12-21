"""Run calibration-triggered cross repair on the frozen 0049 failure."""
import json,sys
from probe import h,ROOT
import wing3,localfix
mode=sys.argv[1]
if mode!='stock':
    localfix.install(h,mode)
    import live;live.rebind(h)
wing3.run('stock',2)
d=ROOT/'local'/'foil-stock'
r=json.loads((d/'results.json').read_text())
r['correction']=localfix.summary()
r['arm']=mode
r['events']=[x for x in localfix.events if x.get('refit')]
(d/'observed.json').write_text(json.dumps(r,allow_nan=False))
d.rename(d.parent/('wing-'+mode))
print(r['correction'])
