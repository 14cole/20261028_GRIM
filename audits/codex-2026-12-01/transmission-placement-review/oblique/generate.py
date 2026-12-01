"""Write exact original and rigidly translated oblique inputs, and the preregistered sweep."""
from pathlib import Path
import sys,json,numpy as np
root=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(src));import bodies,multi
c,m=bodies.oblique()
(root/'inputs').mkdir(exist_ok=True)
(root/'inputs/oblique.geo').write_text(multi.geo(c,m))
shift=np.array([.00073,-.00113])
translated=[([np.asarray(p)+shift for p in line],l,r) for line,l,r in c]
(root/'inputs/translated.geo').write_text(multi.geo(translated,m))
star=json.loads((src/'results/b/fstar_oblique.json').read_text())['fstar']
spec=[(x,star*(1+y),'oblique') for x,y in [('minus3',-.03),('minus1',-.01),('star',0),('near',.001),('plus1',.01),('plus2',.02),('off',.03),('plus5',.05),('plus10',.10)]]
spec.append(('trans',star,'translated'))
(root/'inputs/sweep.json').write_text(json.dumps(spec,indent=2)+'\n')
