"""Recheck the archived field, Mie convergence, and rank jump diagnostics.
Run without switches to reproduce the console summary. --save updates derived CSVs.
"""
from radial import A, LIGHT, sphere, shell
from pathlib import Path
from math import pi, log10
from collections import defaultdict
from itertools import combinations
import csv, json, sys


def dbsm(z):
    return 10*log10(4*pi*abs(z)**2)


def db(z, reference):
    return 20*log10(abs(z / reference))


def read():
    return [json.loads(line) for line in Path('screen.jsonl').read_text().splitlines()]


def truth(j):
    if j['family'] == 'part':
        return None, None, None
    layers = () if j['family']=='band' else shell(j['delta'],j.get('loss',False),j.get('split',False),j.get('outer_mu',2.))
    x = j['x']
    ref = sphere(x,layers,32)
    low = sphere(x,layers,20)
    diff, pct = abs(db(low,ref)), 100*abs(low/ref-1)
    assert diff < .01 and pct < .1
    return complex(ref), diff, pct


def score(z, ref):
    err = db(z,ref)
    return dict(measured_dBsm=dbsm(z), ref_dBsm=dbsm(ref), error_dB=err,
                magnitude_pct=100*abs(abs(z/ref)-1), complex_pct=100*abs(z/ref-1),
                below_ref_peak_dB=0., miss=abs(err)>3.)


def check(records):
    levels = []
    jumps = []
    trios = defaultdict(list)
    fault = None
    for index, rec in enumerate(records,1):
        j = rec['job']
        ref, diff, pct = truth(j)
        if 'error' in rec:
            print('Refusal or error',index,rec['error'][:150])
            continue
        status = ('certified' if rec['cert'] else 'unconfirmed') if j.get('cert') else 'direct'
        row = dict(index=index, family=j['family'], status=status, x=j['x'],
                   GHz=j['x']*LIGHT/(2*pi*A)*1e-9, delta=j.get('delta'),
                   nodes=j.get('nodes'), cond=rec.get('cond'))
        if ref is not None:
            row.update(ref_re=ref.real, ref_im=ref.imag, cutoff_diff_dB=diff, cutoff_diff_pct=pct)
        for pol in ['VV','HH']:
            for look, re, im in rec[pol]:
                z = complex(re,im)
                case = dict(row, pol=pol, angle=look, observed_re=re, observed_im=im)
                if ref is not None:
                    case.update(score(z,ref))
                    if fault is None and abs(case['error_dB'])<.1:
                        fault = (index,pol,look,case['error_dB'],score(1.5*z,ref))
                        assert fault[-1]['miss']
                levels.append(case)
                if abs(j.get('delta',1.)) <= 1e-8:
                    other = {k:v for k,v in j.items() if k!='delta'}
                    trios[json.dumps(other,sort_keys=True),pol,look].append((j['delta'],index,z,ref))
    for (_,pol,look),items in trios.items():
        for (di,i,a,ra),(dj,j,b,rb) in combinations(sorted(items),2):
            assert di!=dj
            r = dict(first=i,second=j,pol=pol,angle=look,delta_i=di,delta_j=dj,jump_dB=db(b,a))
            if ra is not None:
                r.update(reference_change_dB=db(rb,ra),reference_change_pct=100*abs(rb/ra-1),
                         jump_pct=100*abs((b-a)/ra),below_ref_peak_dB=0.)
            else:
                r.update(relative_to_first_pct=100*abs(b/a-1))
            jumps.append(r)
    if fault is not None:
        print('Fault at %d %s %.2f degrees, %.8f -> %.8f dB, caught' % (*fault[:4],fault[-1]['error_dB']))
    print('Jobs',len(records),'field samples',len(levels),'comparisons',len(jumps))
    with_reference = [r for r in levels if 'error_dB' in r]
    if with_reference:
        print('Max truncation disagreement',max(r['cutoff_diff_dB'] for r in with_reference),'dB,',
              max(r['cutoff_diff_pct'] for r in with_reference),'%')
    for family in ('band','rank'):
        for status in ('direct','certified','unconfirmed'):
            selected = [r for r in levels if r['family']==family and r['status']==status]
            if not selected:
                continue
            for key in ('error_dB','complex_pct'):
                worst = max(selected,key=lambda r:abs(r[key]))
                print(f"{family} {status} {key} worst {worst[key]:.9g} on #{worst['index']} {worst['pol']} {worst['angle']} deg")
    for key in ['jump_dB','jump_pct','relative_to_first_pct']:
        selected = [r for r in jumps if key in r]
        if selected:
            worst = max(selected,key=lambda r:abs(r[key]))
            print(f"{key} worst {worst[key]:.9g} on {worst['first']} -> {worst['second']} {worst['pol']} {worst['angle']} deg")
    return levels, jumps


def save(name,rows):
    if not rows:
        return
    fields = dict.fromkeys(key for row in rows for key in row)
    with open(name+'.csv','w',newline='') as file:
        writer = csv.DictWriter(file,list(fields),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    levels, jumps = check(read())
    if '--save' in sys.argv:
        save('levels',levels)
        save('jumps',jumps)
