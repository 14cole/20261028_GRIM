"""Compare baseline/candidate exponents to the first occurrence of each exact arc input."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def observations(root):
    import numpy as np
    sys.path.insert(0, str(root.resolve()/'tools/GHOST'))
    from ghost_backend.twod import geometry as g
    system = g._wedge_exponent
    def edge(a,b,kind):
        a,b=np.array(a,float),np.array(b,float)
        length=float(np.linalg.norm(b-a))
        return a,b,length,0.17*length,kind,1 if kind==3 else 0,0
    vertices=[(0.,0.),(.9,0.),(.17,.4)]
    polygon=[edge(x,y,3) for x,y in zip(vertices,vertices[1:]+vertices[:1])]
    hinged=[edge((0.,0.),(1.,.2),1),edge((0.,0.),(.6,.7),1)]
    f=np.arange(1.,7.)
    # Recurrent non-consecutive values, changes in one or both channels, and
    # a TE-only change of one representable step away from 2.0.
    tab=g.MediumTable(f,np.array([2.,2.,3.,2.,3.,np.nextafter(2.,3.)],complex),
                       np.array([1.2,1.2,1.2,1.4,1.4,1.4],complex))
    distinct=g.MediumTable(f,np.arange(2.,8.,dtype=complex),np.arange(4.,10.,dtype=complex))
    out={}
    for name,edges,model,fs in [
        ('flat',polygon,(2.5-.03j,1.3-.02j),f.tolist()),
        ('repeated_and_distinct',polygon,tab,f.tolist()),
        ('all_distinct',polygon,distinct,f.tolist()),
        ('outside_table',polygon,tab,[.5,1.,3.,7.]),
        ('single_tone',polygon,tab,[4.]),
        ('multiple_wall_arcs',hinged,tab,f.tolist()),
        ('no_frequency',polygon,tab,[]),
    ]:
        calls=[]; lookups=[]
        lib=g.MaterialLibrary({}, {1:model})
        lookup=lib.get_medium
        def medium(flag,freq):
            lookups.append((flag,freq))
            return lookup(flag,freq)
        lib.get_medium=medium
        def count(sectors,walled,pol):
            exponent=system(sectors,walled,pol)
            calls.append([[[float(w).hex(),float(k).hex()] for w,k in sectors],walled,pol,float(exponent).hex()])
            return exponent
        g._wedge_exponent=count
        sharp=g._sharp_vertices(edges,lib,fs)
        out[name]=dict(calls=calls,frequencies=fs,lookups=lookups,information=lib.information,
                       warnings=lib.warnings,sharp={str(k):[v.hex() for v in vals] for k,vals in sharp.items()})
    return out


def run(main,cand,outdir):
    def get(root):
        return json.loads(subprocess.check_output([sys.executable,__file__,'--observe',str(root)]))
    a,b=get(main),get(cand)
    result={}
    for name,record in a.items():
        c=b[name]
        for key in ('frequencies','lookups','information','warnings','sharp'):
            assert record[key]==c[key],(name,key)
        calls=record['calls']
        arc_size=2*max(1,len(record['frequencies']))
        assert len(calls)%arc_size==0
        unique=[]
        for begin in range(0,len(calls),arc_size):
            seen=set()
            for event in calls[begin:begin+arc_size]:
                key=json.dumps(event[:3])
                if key not in seen:
                    seen.add(key)
                    unique.append(event)
        assert unique==c['calls'],name
        if name=='all_distinct': assert len(unique)==len(calls)
        if name=='repeated_and_distinct': assert 2<len(unique)/(len(calls)//arc_size)<arc_size
        result[name]=dict(stock=len(calls),candidate=len(unique),arcs=len(calls)//arc_size,
                          graded_vertices=len(record['sharp']),material_lookups=len(record['lookups']))
    (outdir/'focused.json').write_text(json.dumps(result,indent=2))
    (outdir/'focused-traces.json').write_text(json.dumps({'main':a,'candidate':b},separators=(',',':')))
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--observe',type=Path)
    parser.add_argument('roots',type=Path,nargs='*')
    args=parser.parse_args()
    if args.observe:
        print(json.dumps(observations(args.observe)))
    else:
        main,cand,outdir=args.roots
        run(main,cand,outdir)
