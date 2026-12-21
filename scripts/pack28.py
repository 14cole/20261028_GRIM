from pathlib import Path
import gzip,json,csv,hashlib,statistics as st
def get(k):return json.load(gzip.open(k+'.json.gz'))
def fmt(v):return format(v,'.10g') if type(v)==float else v
file=Path('G2D-0028-v001-sampling.csv')
with file.open('w',newline='')as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow('arm,kind,angle_batch,rhs,seed,condition,quality_gate,channels,HH_misses,HH_equil_misses,HH_badrow,angle_low,angle_high,angle_peak,HH_physical,HH_equilibrated,HH_solve,HH_operator,HH_sample_physical,row_hits_64,row_hits_128,row_hits_256,draws_simulated,VV_physical,VV_equilibrated,VV_field,HH_field,field_misses,db,phase_deg,below_floor,seconds,rss_mib,rank_vv,rank_hh,retained_mib,requests_1,fields_sha256'.split(','))
 for k in ['seen','unseen','direct','corr','half','tight','plain1','half1','half2','plain2']:
    d=get(k)
    a=d['stats']
    assert d['gate'] and d['backend']=='cpu_hmatrix' and d['condition']<1e6
    assert d['samples'][0]==d['samples'][1] and len(d['samples'][0])==64
    row=[k,'audit' if a else 'timed',d['width'],d['mode'],d['draws'][0],d['condition'],d['gate'],722]
    if a:
        assert sum(x[2]for x in d['checks'])==722 and not d['over'] and sum(x[6]for x in d['checks'])==0
        v,h=a
        angles=h['miss_angles']
        assert not v['miss_angles'] and len(angles)==(0 if k=='tight' else 38 if k=='half'else 48)
        assert not set(h['badrows'])&set(d['samples'][1])
        if angles:assert angles==list(range(min(angles),max(angles)+1))
        row.extend([len(angles),0,*([h['badrows'][0],min(angles),max(angles)] if angles else ['']*3),h['peak_angle'],h['ph'],h['eq'],h['solve'],h['op'],h['exact_sample'],*([h['hit'][str(count)]for count in (64,128,256)]+[2048] if angles else ['']*4),v['ph'],v['eq'],*d['field'],d['over'],d['db'],d['phase'],d['low']])
    else:
        assert d['sha']==get('half' if k.startswith('half') else 'unseen')['sha']
        row+=['']*23
    row.append(d['wall'])
    if 'ops'in d:
        row.extend([d['rss'],*[r['max_rank'] for r in d['ops']],sum(r['retained_bytes'] for r in d['ops'])/2**20,d['ops'][0]['geometry_coefficients']])
    else:row+=['']*5
    row.append(d['sha'])
    assert len(row)==38,len(row)
    w.writerow([fmt(v) for v in row])
assert get('seen')['sha']==get('unseen')['sha']
assert get('ref')['sha']==get('dense2')['sha']
print(hashlib.sha256(file.read_bytes()).hexdigest())
