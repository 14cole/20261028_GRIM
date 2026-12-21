from pathlib import Path
import json,statistics as st,sys,csv,io,hashlib
P=Path(__file__).parent
src=P/'observations' if (P/'observations').is_dir() else P
def read(tag):
 return json.loads((src/(tag+'.json')).read_text())
fixtures='match circle384 circle768 grain900 h119 magnetic oval400 p2 rotated'.split()
def case(name):
 x=read(name); z=x['checks']; ops=x['ops']
 assert sum(q[2] for q in z)==722 and x['backend']=='cpu_hmatrix' and len(ops)==2
 rows=[name,x['n'],x['gate'],x['condition'],max(q[3] for q in z),sum(q[5] for q in z),max(q[4] for q in z),sum(q[6] for q in z),*x['field'],x['over'],x['db'],x['phase'],x['low'],sum(q['retained_bytes'] for q in ops),ops[0]['geometry_coefficients'],max(q['max_rank'] for q in ops),x['sha']]
 return rows
def tab(file,rows):
 out=io.StringIO()
 csv.writer(out,lineterminator='\n').writerows(rows)
 s=out.getvalue()
 if '--create' in sys.argv:(P/file).write_text(s)
 else:assert (P/file).read_text()==s
def run():
 rows=[['case','n','gate','condition','physical','physical_misses','equilibrated','equilibrated_misses','field_VV','field_HH','field_misses','dB','deg','below_minus80','stored_bytes','requests','max_rank','field_sha256']]
 for f in fixtures:
    rec=read(f+'-baseLU'); assert sum(x[2] for x in rec['checks'])==722
    for arm in ['base','row','svd']:
        m=case(f+'-'+arm)
        assert m[1]==rec['n']
        rows.append(m)
 for tag in ('match-extra','lcircle-extra','lcircle-row4','lmag-extra','lmag-row4'):
    rows.append(case(tag))
 tab('audit.csv',rows)
 for a in ('base','row','svd'):
    sub=[r for r in rows[1:] if r[0].endswith('-'+a)]
    print(a,len(sub),*[sum(r[i] for r in sub)for i in (5,7,10,13)],'maxima',*[float('%.4g'%max(r[i] for r in sub))for i in (4,6,11,12)])
    for i in (14,15,16):
        ratios=[x[i]/case(x[0].split('-')[0]+'-base')[i] for x in sub]
        print(i,'median %.4f max %.4f'%(st.median(ratios),max(ratios)))
 for name in ('circle384','circle768'):
    for a in ['baseLU','base','row','svd']:
        r=read(name+'-'+a);print(name,a,[round(t,10)for t in r['counts']['analytic']['error']])
 for name in ('nested','foil'):
    vals=[read('disk-'+name+'-'+a) for a in ['mem-1','disk-1','watch-1','watch-2']]
    assert len({(v['sha'],*v['solves']) for v in vals})==1
    assert all(v['gate'] for v in vals) and all(q['owned'] and q['old']==q['new'] for q in vals[-1]['observations'])
 for arm in ('base','row'):
    y=read('wing-'+arm)
    obs=y['observations'][-2:]
    assert len(obs)==2 and all(t['phase'] and t['rows']==128 for t in obs)
    print(arm,'wing',sum(t['memory'] for t in obs),[t['error'] for t in obs],obs[1]['outcome'])
 if '--early' in sys.argv:return
 rows=[['trial','solver_s','assembly_s','factor_s','peak_MiB','retained_bytes','requests','hash']]
 for f,ctl in [('ts','match'),('tc','circle768')]:
    for arm in ('base','row'):
        ts=[]
        for j in ['1','2']:
            rec=read(f+j+'-'+arm);ref=read(ctl+'-'+arm)
            assert rec['sha']==ref['sha'] and rec['gate'] and rec['ops']==ref['ops']
            s=rec['stages'];ops=rec['ops']
            z=[rec['tag'],rec['wall'],s['hmatrix_assembly'],s['factorization'],rec['rss'],sum(v['retained_bytes'] for v in ops),ops[0]['geometry_coefficients'],rec['sha']]
            rows.append(z);ts.append(z)
        print(f,arm,[round(st.median(v),3) for v in list(zip(*ts))[1:5]])
 tab('times.csv',rows)
if __name__=='__main__':run()
