"""Higher resolution HH because 0.1205 dB last change exceeds 0.1 dB."""
from jump import fem,db
from pathlib import Path
import numpy as np
a=np.fromstring(next(x for x in Path(__file__).with_name('jump.log').read_text().splitlines() if x.startswith('HH GHOST')).split('[')[1].strip(']'),sep=' ')
for p,l in [(5,4),(5,5),(5,6)]:
    v=fem('HH',p,l)
    print('HH',p,l,abs(v),'dB',db(a/v),'pct',abs(abs(a)-abs(v))/max(abs(v))*100,flush=True)
