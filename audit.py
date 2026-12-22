"""Independent full products and single-buffer dense LU, one polarization at a time."""
import hashlib, json, time, sys, resource, gc, os
from types import SimpleNamespace
from pathlib import Path
here=Path(__file__).resolve().parent
lab=here.parent/'lab'
sys.path.insert(0,str(lab))
import large
from large import trial,probe,np
from controls import control
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import regions,combined_regions as cr,dielectric,sheet
from ghost_backend.twod.assembly import scatter
from ghost_backend.linalg import dense
from ghost_backend.execution import cpu
class Finished(Exception): pass

def run(key,arms):
    reference=Path(os.environ.get('CAPTURES',lab/'work'))
    reduced=key.startswith('small')
    name=key.removeprefix('small')
    docs=json.loads((lab/'results'/('reduced.json' if reduced else 'large.json')).read_bytes())[name]
    scene,path,units,f,p=(control if reduced else large.shape)(name)
    original=solver._build_linear_coupled_infos
    @cpu.kernel_tables
    def capture(mesh,mats,freq,pol,k0):
        assert cpu.current_state() is not None
        digest=hashlib.sha256(np.array([node.xy for node in mesh.nodes],dtype='<f8').tobytes())
        digest.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in mesh.elements],dtype='<i8').tobytes())
        assert digest.hexdigest()==docs['mesh']
        for j,channel in enumerate(('TE','TM')):
            if os.environ.get('ONLY',channel)!=channel:continue
            infos=original(mesh,mats,freq,channel,k0)
            start=time.monotonic()
            n=docs['size']
            limit=Path('/sys/fs/cgroup/memory.max')
            if limit.exists() and limit.read_text().strip().isdigit():
                assert int(limit.read_text())-int(limit.with_name('memory.current').read_text())>16*n*n+2*2**30
            blocks=None
            if name in ('skew3750','shield15'):
                matrix,layout=scatter.assemble_multi(mesh,infos,channel,8,8)
                blocks=cr.condition_balance_blocks(layout)
                rhs=lambda t:regions.rhs_many(mesh,layout,k0,t)
            elif name=='magnetic':
                matrix=dielectric.assemble_system(mesh,infos,channel,k0)
                rhs=lambda t:dielectric.rhs_many(mesh,k0,t,readonly=True)
            else:
                assert name=='cards'
                matrix,ends=sheet.assemble_system(mesh,infos,channel,k0)
                rhs=lambda t:sheet.rhs_many(mesh,k0,t,channel,ends)
            assert isinstance(matrix,np.ndarray) and matrix.shape==(n,n)
            elapsed=time.monotonic()-start
            bad,norm,rows=dense.checked_row_norms(matrix)
            assert bad is None
            scaling=dense.equilibrated_scaling_and_norm_1(matrix,row_max=rows)
            assert scaling is not None
            if blocks is not None:
                scaling=cr.balanced_condition_scaling(matrix,scaling,blocks)
            params=SimpleNamespace(matrix_inf=norm,_condition_scaling=scaling)
            results=[]
            for t,theta in enumerate((np.arange(256.),np.arange(256.,361.))):
                b=rhs(theta)
                idx=2*j+t
                ref=docs['batches'][idx]
                assert ref['excitation']==probe.sha(b)
                batch={'columns':len(theta),'rhs':ref['excitation']}
                folder=here/'work'/key
                if name=='skew3750':
                    mask,density=regions.exterior_projection(mesh,layout)
                    second=cr.exterior_double_density(mesh,layout)
                else:
                    assert key=='cards'
                    mask,density=None,lambda x:x
                    second=None
                def project(x,theta):
                    v=solver._farfield_linear_density_many(mesh,density(x),k0,theta,
                        'DLP' if key=='cards' and channel=='TE' else 'SLP',element_mask=mask,projection='matched',order=8)
                    if second is not None:
                        v+=solver._farfield_linear_density_many(mesh,second(x),k0,theta,'DLP',element_mask=mask,projection='matched',order=8)
                    return v
                def err(x,res):
                    phys,eq=dense.DenseFactor.backward_errors_by_column(params,x,b,res)
                    assert np.isfinite(phys).all() and np.isfinite(eq).all()
                    return [float(phys.max()),float(eq.max()),int(sum(phys>1.e-12)),int(sum(eq>1.e-12))]
                for arm in arms:
                    meta=json.loads((folder/(arm+'.json')).read_bytes())
                    assert meta['scene']==docs['scene'] and meta['mesh']==docs['mesh']
                    rec=meta['batches'][idx]
                    assert rec['b']==ref['excitation']
                    x=np.load(folder/(arm+'-x%d.npy'%idx),allow_pickle=False)
                    assert probe.sha(x)==rec['x'] and x.shape==b.shape
                    field=np.load(folder/(arm+'.npy'),allow_pickle=False)
                    assert probe.sha(field)==meta['fields']
                    y=project(x,theta)
                    mismatch=float(abs(y-field[theta.astype(int),j]).max()/abs(field[:,j]).max())
                    assert mismatch < 1e-12,(j,arm,mismatch)
                    e=b-matrix@x
                    row=dict(reprojection=mismatch,total=err(x,e))
                    if (folder/(arm+'-r%d.npy'%idx)).exists():
                        rem=np.load(folder/(arm+'-r%d.npy'%idx),allow_pickle=False)
                        row.update(retained=err(x,rem),operator=err(x,e-rem))
                        del rem
                    batch[arm]=row
                    del x,e
                results.append(batch)
            print(key,channel,elapsed,results[0],flush=True)
            from scipy.linalg import lu_factor,lu_solve
            trans=0 if matrix.flags.f_contiguous else 1
            buffer=matrix.T if trans else matrix
            assert buffer.flags.f_contiguous and buffer.flags.writeable
            lu,piv=lu_factor(buffer,overwrite_a=True,check_finite=False)
            assert np.shares_memory(matrix,lu)
            fields=[]
            for theta in (np.arange(256.),np.arange(256.,361.)):
                fields.append(project(lu_solve((lu,piv),rhs(theta),trans=trans),theta))
            ref_field=np.concatenate(fields)
            assert np.isfinite(ref_field).all()
            vs={}
            for arm in arms:
                test=np.load(folder/(arm+'.npy'),allow_pickle=False)[:,j]
                vs[arm]=trial.compare(np.tile(test[:,None],(1,2)),np.tile(ref_field[:,None],(1,2)))
                vs[arm]['misses']//=2
                vs[arm]['nulls']//=2
                del vs[arm]['vv'],vs[arm]['hh']
            out=dict(key=key,n=n,channel=channel,mesh=docs['mesh'],norm=float(norm),reference=probe.sha(ref_field),
                     batches=results,vs=vs,assembly=elapsed,total=time.monotonic()-start,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            print(channel,vs,flush=True)
            with (here/'results'/('full-'+key+'-'+channel+'.json')).open('x') as f0:
                json.dump(out,f0,allow_nan=False,indent=2)
                f0.write('\n')
            del matrix,buffer,lu,params,scaling,b,rows
            gc.collect()
        raise Finished
    solver._build_linear_coupled_infos=capture
    options=dict(trial.automatic_options(7.5),basis_order=p,mesh_strategy='global',angle_batch_size=256,assembly_threads=1,blas_threads=1)
    try:
        with trial.execution_scope(options,limit_blas=True),trial.compact_samples():
            solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=units,material_base_dir=path,
                strict_quality_gate=True,compute_condition_number=True)
    except Finished:pass
    else:raise AssertionError('expected audit-only stop')
    finally:solver._build_linear_coupled_infos=original
if __name__=='__main__':run(sys.argv[1],sys.argv[2:])
