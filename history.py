"""Check the public-in-repo tabulations. No pooling with matched measurements."""
import hashlib,json,csv,sys
from pathlib import Path
from score import write,ensure

def prior(kit):
    hashes={}
    for line in (kit/'SHA256SUMS.txt').read_text().splitlines():
        expected,name=line.split(None,1)
        hashes[name]=expected
    def file(name):
        s='tables/'+name
        p=kit/s
        ensure(hashlib.sha256(p.read_bytes()).hexdigest()==hashes[s],s)
        return p
    def selected(name):
        with file(name).open(newline='') as f:
            return [r for r in csv.DictReader(f) if r['case']=='air' and r['arm'] in ('main','native')]
    freq=selected('frequencies.csv')
    fs={float(r['ghz']):r for r in selected('fields.csv') if r['arm']=='native' and r['reference']=='air-main'}
    data=[]
    for i in range(1,11):
        row=dict(GHz=i,equal=fs[i]['identical'],vs_main=max(float(fs[i][p]) for p in ['vv','hh']))
        for k in ('main','native'):
            record,=[r for r in freq if r['arm']==k and float(r['ghz'])==i]
            for m in ('n','backend','condition','failures','elapsed','operators_s','hmatrix_assembly_s','factorization_s',
                      'retained_mib','coefficients','operator_rank','inverse_rank'):
                row[k+'_'+m]=record[m]
        ensure(row['main_n']==row['native_n'],'prior sizes differ')
        data.append(row)
    write('historical_air.csv',data)
    for r in selected('sweeps.csv'):
        ensure(r['gates']=='True','prior gates')
        print(r['arm'],r['wall'],r['rss_mib'])
    print('same',sum(v['equal']=='True' for v in data),'max discrepancy',max(v['vs_main'] for v in data))
    for case in json.loads(file('series.json').read_text()):
        print(case['case'],case['orders'],case['rows'][-1]['peak'])
if __name__=='__main__':prior(Path(sys.argv[1]))
