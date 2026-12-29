"""Independent comparison of two representations through one BEM solver."""
import csv,json
import numpy as np
from cases import CASES,LOOKS_DEG,PANELS,DB_LIMIT,FIELD_LIMIT,RADIUS_M
from reference import exact,pec
from panels import Mesh


def errors(values,ref):
    diff = 20*np.log10(abs(values/ref))
    i = int(np.argmax(abs(diff)))
    return dict(dB=float(diff[i]),peak_pct=float(100*max(abs(values/ref-1))),
                angle=float(LOOKS_DEG[i]),actual=float(abs(values[i])),
                reference=float(abs(ref)))


def add_change(fields):
    fields['change'] = {pol:fields['film'][pol]-fields['air'][pol] for pol in ('HH','VV')}


def references():
    def calc(order):
        v = {name:{pol:exact(*args,pol,order=order) for pol in ('HH','VV')}
             for name,args in CASES.items()}
        add_change(v)
        return v
    low,high = calc(18),calc(28)
    print('relative Bessel change',max(abs(low[n][p]/high[n][p]-1)
          for n in low for p in low[n]))
    assert max(abs(low[n][p]/high[n][p]-1) for n in low for p in low[n])<1e-8
    for pol,v in high['air'].items():
        x,r,*_ = CASES['air']
        print('air shell vs PEC',pol,abs(v/pec(x*r,pol)-1))
        assert abs(v/pec(x*r,pol)-1)<1e-8
    for p,v in high['change'].items():
        print('change relative to bare core (dB)',p,20*np.log10(abs(v/high['air'][p])))
    return high


def run():
    refs = references()
    data = {}
    with open('levels.csv','w') as f:
        writer = None
        for p,q,ns in [(4,36,PANELS),(4,68,[8,16,32]),(6,68,[8,16,32,64])]:
            for n in ns:
                for arcs in [True,False]:
                    key = ('arc' if arcs else 'chord')+f'-{n}-{p}-{q}'
                    mesh = Mesh(n,p,q,arcs)
                    fields = {name:mesh.fields(*args,LOOKS_DEG) for name,args in CASES.items()}
                    add_change(fields)
                    data[key] = fields
                    for name,vals in fields.items():
                        for pol,values in vals.items():
                            err = errors(values,refs[name][pol])
                            row = dict(kind='arc' if arcs else 'chord',n=n,p=p,q=q,
                                       unknowns=3*p*n,case=name,pol=pol,**err)
                            if writer is None:
                                writer = csv.DictWriter(f,fieldnames=row.keys(),lineterminator='\n')
                                writer.writeheader()
                            writer.writerow(row)
                    print(key,'done',flush=True)
            f.flush()
    # Common factor faults after solving, away from truncation error.
    v=data['arc-32-6-68']['magnetic']['HH']
    ref=refs['magnetic']['HH']
    for factor in [1.,1.02,2.]:
        err=errors(factor*v,ref)
        print('isolation fault',factor,err)
        assert (err['peak_pct']>100*FIELD_LIMIT)==(factor>1)
        assert (abs(err['dB'])>DB_LIMIT)==(factor>1.02)
    data['exact'] = {key:{pol:np.array([val]) for pol,val in vals.items()}
                     for key,vals in refs.items()}
    with open('fields.json','w') as f:
        json.dump({k:{name:{pol:np.stack([v.real,v.imag],axis=-1).tolist()
            for pol,v in vals.items()} for name,vals in output.items()}
            for k,output in data.items()},f)


if __name__=='__main__':
    run()
