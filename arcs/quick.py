"""Reproduce the dip with the stored or a fresh GHOST result and a live prototype."""
import argparse
import json
import numpy as np
from cases import CASES,LOOKS_DEG,RADIUS_M,DB_LIMIT,FIELD_LIMIT
from panels import Mesh
from reference import exact
from measure import errors


def main(live):
    args=CASES['dip']
    if live:
        from replay import run
        g=run('dip',16)
    else:
        with open('ghost.jsonl') as f:
            g=json.loads(next(f))
    assert g['n']==16 and g['case']=='dip' and 'refused' not in g
    ghost=np.array(g['VV']['B']) @ [1,1j]
    smooth=exact(*args,'VV')
    chord=Mesh(16,10,92,False).fields(*args,LOOKS_DEG)['VV']
    arc=Mesh(16,4,36,True).fields(*args,LOOKS_DEG)['VV']
    print('VV |B| at 11.25 degrees, followed by the maximum absolute dB error vs smooth')
    for name,v in [('reference',np.full_like(ghost,smooth)),('GHOST',ghost),
                   ('chord',chord),('arc',arc)]:
        print(f'{name:10} {abs(v[LOOKS_DEG==11.25][0]):.9f} {abs(errors(v,smooth)["dB"]):.7f}')
    assert abs(errors(ghost,smooth)['dB']) > DB_LIMIT
    assert abs(errors(chord,smooth)['dB']) > DB_LIMIT
    assert abs(errors(arc,smooth)['dB']) < DB_LIMIT
    assert max(abs(arc/smooth-1)) < FIELD_LIMIT
    assert max(abs(ghost-chord))/max(abs(chord)) < FIELD_LIMIT


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    main(parser.parse_args().live)
