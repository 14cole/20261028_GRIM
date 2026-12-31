"""Replay all tables from the independent quadrilateral controls."""
from compare19 import *
import pairs19

def tables():
    c,out=load()
    d=geometry_steps(c)
    q=pd.concat([pairs19.paired(c,x) for x in 'SOK'],ignore_index=True)
    s=summary(c)
    out['levels.csv.gz']=d
    out['paired.csv.gz']=q
    out['range.csv.gz']=s
    assert len(d)==6*16*432 and len(q)==1296 and len(s)==2592
    for suffix,by in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol']),('_region',['region'])]:
        out['counts'+suffix+'.csv']=counts(d,by)
        paired_by=['depth_bin'] if suffix=='_depth' else by
        out['paired_counts'+suffix+'.csv']=pairs19.counts(q,paired_by)
        out['range_counts'+suffix+'.csv']=s.groupby(['run']+by,sort=False).agg(n=('pol','size'),
             max_four_dB=('four_range_dB','max'),max_ten_dB=('ten_range_dB','max'),
             four_close=('four_close','sum'),four_over3=('four_over3','sum'),ten_over3=('ten_over3','sum')).reset_index()
    return out

def run(make):
    out=tables()
    for name,data in out.items():
        assert len(data)>0 and np.isfinite(data.select_dtypes('number')).all().all(),name
        save(HERE,name,data,make)
        if make:save(HERE,name,data,False)
    from tables19 import report
    path=HERE/"tables.md"
    if make:path.write_text(report(out),encoding="utf-8")
    assert path.read_text(encoding="utf-8")==report(out)
    if make:
        from figures19 import charts
        charts(out)
    print('Verified 12 independent vehicle solves, compact QR, 41,472 level pairs, 1,296 signed design changes and six four-way reference ranges.')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['generate'])
    run(bool(sys.argv[1:]))
