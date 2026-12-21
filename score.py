"""Paired timings and sensitivity. Standard library, no solver imports."""
from pathlib import Path
from statistics import median
import csv,json
from shapes import FAMILIES,CASES

def save(name,rows):
    with Path('results',name+'.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

metrics=['wall','solver','assembly','operators','factor','peak']

def trial(key,mode,j,arm):
    stem=Path('work/run')/key/('time'+mode+str(j)+arm)
    z=json.loads(stem.with_suffix('.json').read_bytes())
    tag='stock0' if (mode,arm)==('compressed','base') else mode+arm
    ref=json.loads((Path('work/check')/key/(tag+'.json')).read_bytes())
    assert z['threads']==1 and z['quality'] and z['key']==key
    assert (z['mode'],z['method'])==(mode,arm)
    for name in ('fields','seeds','scene','backend','parts','n','rhs','pair_count'):
        assert z.get(name,{})==ref.get(name,{}),(name,stem)
    stages=z['stages']
    return dict(wall=float(stem.with_suffix('.wall').read_text()),solver=z['seconds'],
        assembly=stages['hmatrix_assembly' if mode=='compressed' else 'operators'],
        operators=stages['operators'],factor=stages['factorization'],peak=z['peak'],
        field_sha=z['fields'],backend=z['backend'],n=z['n'],rhs=z['rhs'])

def pairs(mode,allow_partial=False):
    rows=[]
    for name,keys in FAMILIES.items():
        for key in keys:
            first=CASES.index(key)<4 and mode=='auto'
            for j in range(4 if first else 3):
                order=(CASES.index(key)+(0 if j==3 else j))%2
                row=dict(mode=mode,family=name,key=key,rep=j,include=int(not(first and j==0)),
                         first='radial' if order else 'base')
                try:
                    for arm in ('base','radial'):
                        row.update({arm+'_'+m:v for m,v in trial(key,mode,j,arm).items()})
                except FileNotFoundError:
                    if allow_partial:continue
                    raise
                for m in metrics:
                    row[m]=100*(row['radial_'+m]/row['base_'+m]-1.)
                rows.append(row)
    return rows

def stats(rows,mode):
    selected=[r for r in rows if int(r['include']) and r['mode']==mode]
    assert len(selected)==48
    bycase=[]
    for family,keys in FAMILIES.items():
        for key in keys:
            sub=[r for r in selected if r['key']==key]
            assert len(sub)==3 and len({r['first'] for r in sub})==2
            case=dict(mode=mode,family=family,key=key)
            for m in metrics:
                varying=[float(r[m]) for r in sub]
                case[m]=median(varying)
                if m in ('solver','wall','peak'):
                    case[m+'_min']=min(varying)
                    case[m+'_max']=max(varying)
                    case[m+'_wins']=sum(v<0. for v in varying)
            bycase.append(case)
    byfamily=[]
    summary={}
    for family in FAMILIES:
        byfamily.append(dict(mode=mode,family=family,**{
            m:median(c[m] for c in bycase if c['family']==family) for m in metrics}))
    for m in metrics:
        def score(skip='',second=False):
            return median(median(c[m] for c in bycase if c['family']==f and c['key']!=skip and
              (not second or c['key']==keys[1])) for f,keys in FAMILIES.items() if f!=skip)
        values=[score(f) for f in FAMILIES]
        a,b=[sum(float(r[s+'_'+m]) for r in selected) for s in ('base','radial')]
        summary[m]=dict(median=score(),without_foil=score('foil'),second=score(second=True),
            leave_out=[min(values),max(values)],family_wins=sum(f[m]<0 for f in byfamily),
            case_wins=sum(c[m]<0 for c in bycase),pair_wins=sum(float(r[m])<0 for r in selected),
            worst=max((c[m],c['key']) for c in bycase),best=min((c[m],c['key']) for c in bycase),
            pair_extremes=[min(float(r[m]) for r in selected),max(float(r[m]) for r in selected)])
        if m!='peak':summary[m].update(stock_seconds=a,radial_seconds=b,aggregate=100*(b/a-1))
    return bycase,byfamily,summary

if __name__=='__main__':
    rows=[]
    cases=[]
    families=[]
    scores={}
    for mode in ('auto','compressed'):
        rows+=pairs(mode)
        c,f,s=stats(rows,mode)
        cases+=c
        families+=f
        scores[mode]=s
        print(mode,*[(m,round(s[m]['median'],2),s[m]['case_wins']) for m in metrics])
    save('timing',rows)
    save('cases',cases)
    save('families',families)
    Path('results/scores.json').write_text(json.dumps(scores,indent=2)+'\n')
