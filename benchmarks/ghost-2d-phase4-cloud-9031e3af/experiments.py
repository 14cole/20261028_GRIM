"""Research hooks used only by independently spawned trial processes."""
import inspect
import numpy as np
def install(hm,mode,results):
    if mode=='U':
        hm._paired_densities=lambda targets:False
    if mode in ('L','LR'):
        src=inspect.getsource(hm._assemble)
        needle='    levels = sorted('
        assert src.count(needle)==1
        src=src.replace(needle,'''    if paired_densities:
        label=np.full(first.n,-1,dtype=np.int32)
        for (idx,side),(start,count_dof) in first.oracle.layout['dof_map'].items():
            label[start:start+count_dof]=idx
        label=label[order]
        assert (label>=0).all()
    all_paired,full_fraction=paired_densities,svd_fraction
    levels = sorted(''')
        needle='            m, w = b - a, len(columns)'
        assert src.count(needle)==1
        src=src.replace(needle,needle+'''
            coupled = bool(all_paired and (np.any(label[a:b]!=label[a]) or np.any(label[columns]!=label[a])))
            if all_paired:
                tally['mixed' if coupled else 'same']+=1
            paired_densities=coupled
            svd_fraction=.5 if all_paired and not coupled else full_fraction''')
        results.update(mixed=0,same=0)
        ctx=dict(vars(hm),tally=results)
        exec(src,ctx)
        hm._assemble=ctx['_assemble']
    if mode in ('R','LR','M'):
        initialize=hm._fit_scales
        def adjusted(target):
            rows,cols=initialize(target)
            weights=rows/target.compression_rows
            results.setdefault('weights',[]).append([float(np.min(weights)),float(np.max(weights)),float(np.mean(weights>=7.9999))])
            return rows*(weights if mode!='M' else np.sqrt(weights)),cols
        hm._fit_scales=adjusted
def tune(hm,mode,record):
    if mode in ('W','S','T'):return
    if mode[0]!='x':return install(hm,mode,record)
    a,b=map(float,mode[1:].split('_'))
    init=hm._fit_scales
    def adjust(target):
        rows,cols=init(target)
        rw=rows/target.compression_rows
        cw=cols/target.compression_columns
        record.setdefault('weights',[]).append([[float(np.min(q)), float(np.max(q)),float(np.mean(q>=7.9999))] for q in (rw,cw)])
        return rows*rw**(a-1.),cols*cw**(b-1.)
    hm._fit_scales=adjust

def tail(hm,value):
    base=hm._truncation_fraction
    hm._truncation_fraction=lambda targets:min(float(value),base(targets))
