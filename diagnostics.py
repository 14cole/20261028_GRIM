from metrics import *
from ghost_backend.geometry.io import build_geometry_text
for name in ['box','nested']:
    snap=parse_geometry(geo(cases[name]))
    for fn in [mono,bi,bc,s.solve_bistatic_rcs_2d_survey]:
        r=run('diag'+name+fn.__name__,build_geometry_text(*snap),fn)
        print('true count',len(snap[1]),'reported',r['metadata'].get('segment_count'))
p=meridian('flat')
for v in [1,1.3]:
    run('diagshell'+str(v),geo([bulk(p),(5,0,1,2,p*[.6,.8])],0,{1:'1.01 0 1 0',2:f'{v} 0 1 0'}),bor,[45.],workers=1)
