"""Check numerical identity before recording a speed comparison."""
import statistics
def table(index):
    items=[]
    for case in ('contrast100','ecc','extreme','skew3750'):
        for pair in ([0] if case=='skew3750' else [4,5]):
            before,after=('calibrated','cached') if not pair else ('time%dscoped'%pair,'time%dcached'%pair)
            a,b=[index[case,k] for k in (before,after)]
            for f in ('parts','fields','mesh','scene','batches','quality','rhs','seeds','condition'):
                assert a[f]==b[f],(case,f)
            ev=b['events']
            assert ev['built']==2 and ev['reused']>0 and ev['scale_bytes']==32*b['n']
            items.append(dict(case=case,round=pair,unknowns=b['n'],before_s=a['seconds'],after_s=b['seconds'],
                before_sweep=a['stages']['rhs_compression'],after_sweep=b['stages']['rhs_compression'],
                before_peak=a['peak'],after_peak=b['peak'],reuses=ev['reused'],scale_bytes=ev['scale_bytes'],digest=b['fields']))
    return items
