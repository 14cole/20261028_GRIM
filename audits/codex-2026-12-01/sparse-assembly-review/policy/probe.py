"""Run the actual candidate/native builder and independently sample cross-columns in every far list."""
import fcntl, hashlib, json, os, sys, tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
study=Path(os.environ['CLAUDE_STUDY']).resolve()
sys.path[:0]=[str(study),str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST')]
import nested,exhaustive
import ghost_backend.compressed.hmatrix as hm
mode,case,freq=sys.argv[1:]
archive_name={('shipping','mixed','12'):'e_ship',('nested','mixed','12'):'e_nest',('shipping','mixed','24'):'b_shipping',('nested','mixed','24'):'d3',('shipping','plain','120'):'xx_plain_shipping',('nested','plain','120'):'xx_plain_nested'}[(mode,case,freq)]
out=ROOT/'results'/f'{case}{freq}_{mode}'
# Prevent duplicate operator builds when running this campaign from several slots.
lock_path=Path(tempfile.gettempdir())/('gh-sparse-screen-'+hashlib.sha256(str(out.resolve()).encode()).hexdigest()+'.lock')
lock=lock_path.open('a');fcntl.flock(lock,fcntl.LOCK_EX)
if out.with_suffix('.screen.json').exists():
    print('Already available',out,flush=True)
    sys.exit(0)
archive=json.loads((study/'results'/(archive_name+'.json')).read_text())['assemblies'][0]
ground={item['cluster']:item for item in archive['exhaustive']['lists']}
ref_archive={('mixed','12'):'e_ship',('mixed','24'):'b_shipping',('plain','120'):'xx_plain_shipping'}[(case,freq)]
baseline=json.loads((study/'results'/(ref_archive+'.json')).read_text())['assemblies'][0]['evaluated']
class CompletedOperatorAudit(BaseException):
    pass

def screen(targets,rec):
    first=targets[0]
    data=dict(git='d633b9e',strategy=mode,fixture=case,ghz=float(freq),n=first.n,shipping_coefficients=baseline,charge={8:0,32:0},lists=[])
    source=exhaustive.CHECK_ORACLE[0];fetch=hm._Fetcher(source,first.order,lambda:None)
    byid=[{r.row:r for r in t.far+t.dense_far} for t in targets]
    all_rows=np.arange(first.n)
    selected_error_data={}
    def fingerprint(v):return hashlib.sha256(np.ascontiguousarray(v).view(np.uint8)).hexdigest()
    assert len(byid[0])==len(ground)
    for key,r0 in sorted(byid[0].items()):
        m=r0.stop-r0.start;w=len(r0.columns);rows=all_rows[r0.start:r0.stop]
        result=dict(cluster=int(key),m=m,w=w,truth=[ground[key][f't{j}']['worst_row_over_limit'] for j in range(len(targets))],gates={})
        for k in (8,32):
            cols=np.floor((np.arange(k)+.5)*w/k).astype(int)
            assert len(set(cols))==k
            vals=fetch(rows,r0.columns[cols])
            data['charge'][k]+=m*k
            lower=[]; hashes=[]
            for j,(v,t,d) in enumerate(zip(vals,targets,byid)):
                approx=d[key].values(columns=cols)
                relative=np.abs(v-approx).sum(axis=1)/(hm.OPERATOR_ERROR_LIMIT*t.operator_norm)
                lower.append(float(relative.max()))
                hashes.append([fingerprint(v),fingerprint(approx)])
            result['gates'][k]=dict(partial=lower,extrapolated=[x*w/k for x in lower],sha256_exact_and_approx=hashes)
        if max(result['truth'])>1 or max(max(x['extrapolated']) for x in result['gates'].values())>1:
            exact=fetch(rows,r0.columns)
            diff=[np.abs(v-d[key].values())/(hm.OPERATOR_ERROR_LIMIT*t.operator_norm) for v,d,t in zip(exact,byid,targets)]
            result['fresh_truth']=[float(e.sum(axis=1).max()) for e in diff]
            for j,e in enumerate(diff):selected_error_data[f'cluster{key}_pol{j}']=e
        data['lists'].append(result)
    if selected_error_data:
        np.savez_compressed(out.with_suffix('.blocks.npz'),**selected_error_data)
    (out.with_suffix('.screen.json')).write_text(json.dumps(data,indent=1)+'\n')
    if float(freq)>=24.:
        if selected_error_data:
            from archive_blocks import preserve
            preserve(out.with_suffix('.blocks.npz'))
        raise CompletedOperatorAudit()
nested.HOOK[0]=screen
sys.argv=[str(study/'job.py'),mode,case,freq,'40','fixed','1',str(out)]
try:
    exec(compile((study/'job.py').read_bytes(),str(study/'job.py'),'exec'),{'__name__':'__main__','__file__':str(study/'job.py')})
except CompletedOperatorAudit:
    print('Completed operator verification; large job stops before factorization.',flush=True)
