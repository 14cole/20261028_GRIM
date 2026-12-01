"""Compare production Dense with the regional oracle under several query shapes."""
import argparse, json, os, sys
from pathlib import Path
import numpy as np

base=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--ghz',type=float,default=2.5);p.add_argument('--ppw',type=int,default=8)
p.add_argument('--out',default='check');p.add_argument('--literal',action='store_true',help='direct SciPy operator kernels without the shipping CPU table state');args=p.parse_args()
study=Path(os.environ['SPARSE_STUDY']).resolve()
sys.path[:0]=[str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'), str(study),str(study.parents[1]/'claude-2026-11-30/survey-rebuttal'),str(study.parents[1]/'claude-2026-11-30/precision-review')]
import fx, multi, shapes
from ghost_backend.twod.formulations import regions
from ghost_backend.compressed.regional_coefficients import PairedOracle
from ghost_backend.twod import operators
backup=regions.assemble_system
capture={}

def inspect(mesh,infos,pol,*args,**kw):
    a,layout=backup(mesh,infos,pol,*args,**kw)
    capture[pol]=dict(mesh=mesh,infos=infos,A=a.copy(order='C'))
    return a,layout
regions.assemble_system=inspect
ch,media=shapes.mixed()
text=multi.geo(ch, media, density=args.ppw)
angles=np.arange(0,360,2)
from fx import methods
fixed=methods.ghost(text,args.ghz,angles,threads=1,factorization='dense',basis_order=3)
assert set(capture)=={'TE','TM'}
mesh=capture['TE']['mesh']
N=len(capture['TE']['A'])
print('matrix dimensions',N,len(mesh.elements),flush=True)
data={p:capture[p]['A'] for p in ('TE','TM')}
data.update({p+'_field':fixed[p] for p in ('TE','TM')})
data['angles']=angles
res=dict(main='394f782',GHZ=args.ghz,PPW=args.ppw,N=N,panels=len(mesh.elements),degree=3,field_metadata=fixed['info'],queries={})
dest=base/'results';dest.mkdir(exist_ok=True)
(dest/(args.out+'.geo')).write_text(text)
ids=np.arange(N); rng=np.random.default_rng(20261201)
scr=[rng.permutation(ids) for _ in range(2)]
def new_oracle():
    return PairedOracle(mesh,capture['TE']['infos'],capture['TM']['infos'],None)
def metric(x,a):
    d=abs(x-a); i,j=np.unravel_index(np.argmax(d),d.shape)
    return dict(absmax=float(d[i,j]),row_ratio=float(d.sum(axis=1).max()/abs(a).sum(axis=1).max()),fro_rel=float(np.linalg.norm(d)/np.linalg.norm(a)),ij=[int(i),int(j)],different=int(np.count_nonzero(d)))
def chunks(ii,n):return [ii[i:i+n] for i in range(0,len(ii),n)]
def run_shape(name,rs,cs,paired=True):
    op=new_oracle(); bank=[np.empty((N,N),np.complex128) for _ in range(2)]
    for r in rs:
        for c in cs:
            block=op.get_with_error(r,c) if paired else [o.get_with_error(r,c) for o in op.oracles]
            for d,(a,err) in zip(bank,block):
                assert not np.any(err)
                d[np.ix_(r,c)]=a
    scores={p:metric(a,data[p]) for p,a in zip(('TE','TM'),bank)}
    res['queries'][name]=scores
    print(name, scores,flush=True)
    return bank

# Use actual shipping kernels and table selection when the solver normally binds them.
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.execution.cpu import CPUState, _STATE
from contextlib import nullcontext
state=CPUState(kernel_only=True)
state.reuse_operators=False
with cpu_allocation_scope(1), (nullcontext() if args.literal else _STATE.override(state)):
    dense=[data[p] for p in ('TE','TM')]
    bank=run_shape('full',chunks(ids,max(1,min(N,16*1024**2//24//N))),[ids])
    tile=run_shape('contiguous',chunks(ids,max(61,(N+2)//3)),chunks(ids,max(71,(N+3)//4)))
    mixed=run_shape('shuffled',chunks(scr[0],max(62,(N+2)//3)),chunks(scr[1],max(66,(N+3)//4)))
    singles=run_shape('individual_oracles',chunks(ids,max(90,(N+2)//3)),chunks(ids,max(129,(N+1)//2)),False)
    records=[]
    for pol,idx in [('TE',0),('TM',1)]:
        same=metric(tile[idx],mixed[idx]);res.setdefault('tile_vs_shuffled',{})[pol]=same
        # Highest grouped-query difference and two reproducible controls.
        for method,m in [('full',bank),('contiguous',tile),('shuffled',mixed),('individual',singles)]:
            di=abs(m[idx]-dense[idx]);rr,cc=np.unravel_index(np.argmax(di),di.shape);records.append((int(rr),int(cc)))
        records += [(N//2,N//2),(3*N//5,4*N//5),(N//12,N//12+1)]
    records=sorted(set(records));target_rows=np.unique([r for r,c in records]);target_cols=np.unique([c for r,c in records])
    for pol,i in [('TE',0),('TM',1)]:
        data[f'{pol}_inspected_dense']=dense[i][np.ix_(target_rows,target_cols)]
        for label,m in [('full',bank),('contiguous',tile),('shuffled',mixed),('individual',singles)]:
            data[f'{pol}_inspected_'+label]=m[i][np.ix_(target_rows,target_cols)]
    data['inspected_rows']=target_rows;data['inspected_cols']=target_cols
    o=new_oracle()
    for r,c in records:
        rr=np.array([r]);cc=np.array([c])
        reads={'single':o.get_with_error(rr,cc),'row':[(x[:,cc],e) for x,e in o.get_with_error(rr,ids)],'column':[(x[rr,:],e) for x,e in o.get_with_error(ids,cc)]}
        entry={}
        for pol,ix in [('TE',0),('TM',1)]:
            vals={k:complex(v[ix][0][0,0]) for k,v in reads.items()}
            entry[pol]={k:abs(val-dense[ix][r,c]) for k,val in vals.items()}
            for k,v in vals.items(): data[f'{pol}_{r}_{c}_{k}']=v
        res.setdefault('singletons',{})[f'{r},{c}']=entry
(dest/(args.out+'.json')).write_text(json.dumps(res,indent=2)+'\n')
np.savez_compressed(dest/(args.out+'.npz'),**{k:v for k,v in data.items() if k not in ('TE','TM')})
print('done',N,res['tile_vs_shuffled'],flush=True)
