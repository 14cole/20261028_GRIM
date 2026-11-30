"""Postprocess shipping low-rank factors into optional, same-cluster right bases."""
import argparse,json
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from scipy.linalg import qr,svd

TOLS=(1e-8,1e-10,1e-12)
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('manifest',type=Path)
a=p.parse_args()
manifest=json.loads(a.manifest.read_text())
base=f"{manifest['case']}-{manifest['target']}"
with np.load(a.raw/(base+'.npz')) as z:
    raw={name:z[name] for name in z.files}
groups=defaultdict(list)
for row in manifest['far']:
    ident=row['index']
    u=raw['U'+str(ident)];v=raw['V'+str(ident)]
    r=qr(u,mode='economic',check_finite=False)[1]
    offset=0
    for first,last in row['ranges']:
        width=last-first
        vv=v[:,offset:offset+width];offset+=width
        weighted=r@vv
        norm=np.linalg.norm(weighted)
        groups[(first,last)].append((ident,u,vv,weighted,norm))
    assert offset==v.shape[1]

def basis_for(items):
    normalized=np.vstack([x[3]/max(x[4],1e-300) for x in items])
    _,_,b=svd(normalized,full_matrices=False,check_finite=False)
    energy=[]
    for _,_,_,weighted,norm in items:
        if norm==0:
            energy.append(np.zeros(len(b)+1));continue
        w=(weighted/norm) @ b.conj().T
        energy.append(np.r_[np.cumsum(np.sum(abs(w)**2,axis=0)[::-1])[::-1],0.])
    return b,np.sqrt(np.max(energy,axis=0))

def candidate(items,b,tail,tol):
    s=int(np.flatnonzero(tail < tol*.95)[0])
    while True:
        basis=b[:s]
        worst=0.;worst_element=0.
        for _,u,v,weighted,norm in items:
            exact=u@v
            new=u@((v@basis.conj().T)@basis)
            diff=exact-new
            worst=max(worst,float(np.linalg.norm(diff)/max(np.linalg.norm(exact),1e-300)))
            worst_element=max(worst_element,float(np.max(abs(diff))/max(np.max(abs(exact)),1e-300)))
        if worst<=tol or s==len(b):break
        s+=1
    return s,worst,worst_element

def report(items):
    width=items[0][2].shape[1]
    rank_sum=sum(x[2].shape[0] for x in items)
    existing=rank_sum*width
    b,tail=basis_for(items)
    separate=[basis_for([item]) for item in items] if len(items)>1 else [(b,tail)]
    out=[]
    for t in TOLS:
        s,e,me=candidate(items,b,tail,t)
        separate_nums=[]
        sep_storage=0
        for item,(bl,el) in zip(items,separate):
            if len(items)==1:sr,er,mer=s,e,me
            else:sr,er,mer=candidate([item],bl,el,t)
            ir=item[2].shape[0]
            separate_nums.append(sr)
            sep_storage+=min(ir*width,(width+ir)*sr) if er<=t else ir*width
        joint=(width+rank_sum)*s
        good=e<=t and joint<existing
        out.append(dict(tolerance=t,joint_rank=s,sum_individual_numerical_ranks=sum(separate_nums),individual_ranks=separate_nums,
                 raw_factor_rank_sum=rank_sum,original_V_entries=existing,shared_entries=joint,shared_chosen=good,
                 individual_entries=sep_storage,shared_worst_frob=e,shared_worst_max=me))
    return out

rows=[]
for span,items in groups.items():
    rows.append(dict(source_span=span,receivers=[x[0] for x in items],group_size=len(items),tests=report(items)))
arr=manifest['arrays']
tot=arr['far']['physical']//16
u_size=sum(row['rank']*(row['stop']-row['start']) for row in manifest['far'])
numerical_all=sum(row['physical'] for row in arr.values())//16
summary={}
for j,t in enumerate(TOLS):
    before=sum(row['tests'][j]['original_V_entries'] for row in rows)
    assert before+u_size==tot
    joint=indiv=best=0;chosen=changed=0;max_error=0.;max_hi=0.;max_y=0.
    multi=[row['tests'][j] for row in rows if row['group_size']>1]
    for row in rows:
        test=row['tests'][j];old=test['original_V_entries']
        new=test['shared_entries'] if test['shared_chosen'] else old
        joint+=new;indiv+=test['individual_entries'];best+=min(new,test['individual_entries'])
        if test['shared_chosen']:
            changed+=1;chosen+=(row['group_size']>1)
            max_error=max(max_error,test['shared_worst_frob']);max_y=max(max_y,test['shared_worst_max'])
    summary[str(t)]=dict(shared_chosen=changed,multi_chosen=chosen,raw_V=before,joint_V=joint,
        available_far_saving=(before-joint)/tot if tot else 0,
        operator_bytes_saving=(before-joint)*16/manifest['op_bytes'],original_far_MiB=16*tot/2**20,
        unchanged_U=u_size,numeric_block_MiB=16*numerical_all/2**20,unchanged_near_dense_far_MiB=(numerical_all-tot)*16/2**20,
        joint_R_threshold_cumulative=sum(x['joint_rank'] for x in multi),
        separate_R_threshold_cumulative=sum(x['sum_individual_numerical_ranks'] for x in multi),
        distinct_raw_factor_rank_cumulative=sum(x['raw_factor_rank_sum'] for x in multi),
        standalone_V=indiv, best_V=best,
        extra_saving_beyond_per_block=(indiv-best)/tot if tot else 0,max_chosen_block_frob_error=max_error,
        max_chosen_block_peak_error=max_y)
out=dict(case=manifest['case'],target=manifest['target'],n=manifest['n'],shipping_tolerance=manifest['tolerance'],
    retained_operator_MiB=manifest['op_bytes']/2**20, retained_lowrank_row_lists=len(manifest['far']),
    distinct_lowrank_receivers=len(set(r['row'] for r in manifest['far'])),source_group_sizes=dict(Counter(len(i) for i in groups.values())),
    summary=summary,source_groups=rows)
(root/'results'/(base+'-ranks.json')).write_text(json.dumps(out,indent=2)+'\n')
for t,rec in summary.items():
    print(base,t,rec['available_far_saving'],rec['operator_bytes_saving'],rec['extra_saving_beyond_per_block'],
          rec['multi_chosen'],len(groups),rec['max_chosen_block_frob_error'],flush=True)
