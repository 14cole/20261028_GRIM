"""Scale probes. Both methods use the same panel and the same 5.5 GiB allowance."""
import sys, json
from pathlib import Path
import compare
from compare import trial, np
from transfer import heldout
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry

def make(key):
    if key=='shell':
        s,path,u,f,p=heldout('freshbacked')
        for seg in s['segments']:
            seg['properties'][1]=str(round(int(seg['properties'][1])*6.65))
        return s,path,u,6.4,p
    assert key in ('fan','fansmall')
    n=4980 if key=='fan' else 280
    lines=['Title: separated asymmetric test']
    for idx,(x,ps) in enumerate([(11,[(-.123,-.017),(-.045,.027),(.033,.019),(.112,.061)]),
                               (20,[(-.087,-.057),(-.002,-.086),(.083,-.059)]),
                               (10,[(-.033,.083),(.059,.127)])]):
        lines+=['Segment: sheet%d'%idx,'properties: 1 %d %d 0 0'%(n,x)]
        for a,b in zip(ps,ps[1:]):
            lines.append(' '.join('%.14g'%v for v in (*a,*b)))
        lines.append('')
    lines+=['IBCS_Resistances:','10 constant 75 -20 0 0','11 constant 18 12 0 0','20 linear 15 3 190 24','','Dielectrics:','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(trial.G),'meters',12. if key=='fan' else 2.75,1

if __name__=='__main__':
    key,arm=sys.argv[1:3]
    trial.specimen=make
    opts=trial.automatic_options
    if key!='fansmall':
        trial.automatic_options=lambda _:opts(5.5)
        scope=trial.execution_scope
        def auto(o,**kw):
            o['factorization']='automatic'
            return scope(o,**kw)
        trial.execution_scope=auto
    compare.trial_case(key,arm,arm)
