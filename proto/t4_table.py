"""Join PEC-normalized experimental results to independent predictions.
Input files out/t4_{po,strip,disk}.csv contain -E(coated)/E(PEC), complex,
and absolute PEC power in linear units. Emit signed errors in dB & degrees.
"""
import csv,cmath,math,pathlib
def fmt(z):return f'{z:.8g}'
def db(z):return 20*math.log10(abs(z))
def deg(z):return math.degrees(cmath.phase(z))
def read(fn):
    with open(fn) as f:return list(csv.DictReader(f))
def key(r):return (r['material'],r['angle'],r['pol'])
def join():
    cases=read('cases/t4.csv')
    with open('out/t4_table.csv','w') as fp:
        table=csv.writer(fp,lineterminator='\n')
        cols=['material','angle','pol','slab_db','scalar_db','bias_db','slab_deg','scalar_deg','bias_deg']
        values={key(r):list(key(r))+[fmt(float(r[i])) for i in ('exact_db','ibc_db','error_db','phase_deg','ibc_phase_deg','error_deg')] for r in cases}
        for place in ['po','strip','disk']:
            fn=pathlib.Path(f'out/t4_{place}.csv')
            if not fn.exists():continue
            rows={key(r):r for r in read(fn)}
            cols += [place+'_'+q for q in ['db','deg','err_vs_scalar_db','err_vs_scalar_deg','pec_err_db']]
            for r in cases:
                data=rows.get(key(r))
                if data:
                    g=complex(data['gamma'])
                    ratio=g/complex(r['gamma_ibc'])
                    pec=float(data['pec'])/float(data['pec_expected'])
                    values[key(r)].extend([fmt(q) for q in (db(g),deg(g),db(ratio),deg(ratio),db(pec)/2)])
                else:
                    values[key(r)].extend(['']*5)
        table.writerow(cols)
        table.writerows(values.values())

def coverage(kind,width,ppw):
    fn=pathlib.Path(f'out/t4_{kind}_{width}_{ppw}.csv')
    if not fn.exists():return {}
    rows={key(r):r for r in read(fn)}
    if len(rows)!=(68 if kind=='strip' else 4):return {}
    return rows

def convergence():
    import shutil
    ref={key(r):complex(r['gamma_ibc']) for r in read('cases/t4.csv')}
    for kind in ('strip','disk'):
        for width in (8,16,32):
            a,b=(coverage(kind,width,d) for d in (10,16))
            if not a or not b:continue
            def differences(which):
                def error(t):
                    qa=complex(a[t]['gamma'])
                    qb=complex(b[t]['gamma'])
                    qref=ref[t]
                    return [abs(db(qb/qa)),abs(deg(qb/qa)),abs(db(qb/qref)),abs(deg(qb/qref)),abs(10*math.log10(float(b[t]['pec'])/float(b[t]['pec_expected'])))]
                return [fmt(max(col)) for col in zip(*(error(k) for k in which))]
            print(kind,width,'mesh dB, mesh deg, vs scalar dB, vs scalar deg, bare dB',*differences(a))
            if kind=='strip':
                print('through 60',*differences([k for k in a if int(k[1])<=60]))
            shutil.copyfile(f'out/t4_{kind}_{width}_16.csv',f'out/t4_{kind}.csv')

if __name__=='__main__':
    from t4_run import c
    convergence()
    join()
