"""Shared CPU backend relative runtime prior.

The prior ranks work; it is not a wall-time or optimality guarantee. It retains
the measured dense preference on small/medium systems. Both desktop and
execution-node scheduling use it.
"""
import math
from ghost_backend.execution.runtime import ScopedValue

_LAYER_LU_ATTEMPT = ScopedValue('ghost_required_in_memory_layer_lu', False)


def layer_lu_attempt(selection, mode):
    """Keep a chosen Dense attempt and its nested certified mesh pair in memory."""
    active = (_LAYER_LU_ATTEMPT.get() if selection is None else
              selection.get('ranking', {}).get('nonlocal_layer_lu_preference', False))
    return _LAYER_LU_ATTEMPT.override(mode == 'dense' and active)


def layer_lu_required():
    return _LAYER_LU_ATTEMPT.get()


def check_layer_lu_attempt(plan):
    if layer_lu_required() and (not plan.get('nonlocal_layer_in_memory_lu') or
            plan['peak_bytes'] > (1.-AUTOMATIC_MEMORY_MARGIN) * plan['capacity_bytes']):
        raise MemoryError('Automatic thin-layer Dense LU no longer fits its in-memory plan with headroom.')


MODEL = 'stage_work_v6'
BACKENDS = ('dense', 'compressed')

# Conservative small-host starting policy, not a universal time crossover.
# Both candidates must still pass full per-solve memory admission.
AUTOMATIC_DENSE_LIMIT = 10000
# The same where Compressed runs on the FMM (``ghost_backend.fmm``).
AUTOMATIC_FMM_LIMIT = 6000
AUTOMATIC_MEMORY_MARGIN = .2


def rank_automatic(candidates, budget_gib, unknowns, *, diagnostics=None, margin=AUTOMATIC_MEMORY_MARGIN):
    decision = {}
    ranked = rank_candidates(candidates, budget_gib, margin, diagnostics=decision, prefer_dense=False)
    limit = AUTOMATIC_FMM_LIMIT if candidates.get('compressed', {}).get('fmm') is True else AUTOMATIC_DENSE_LIMIT
    preferred = 'dense' if int(unknowns) < limit else 'compressed'
    if (preferred == 'compressed' and decision['margin_applied'] and len(ranked) == 2
            and candidates['dense'].get('nonlocal_layer_in_memory_lu') is True
            and candidates['compressed']['peak_gb'] <= candidates['dense']['peak_gb']):
        # Frequency and batch workers only retain a retry that fits the peak
        # of the chosen backend. Keep Compressed funded if Dense loses RAM.
        preferred = 'dense'
        decision['nonlocal_layer_lu_preference'] = True
    if preferred in ranked:
        ranked.remove(preferred)
        ranked.insert(0, preferred)
    decision.update(selected=ranked[0], policy='memory_and_size_v1',
                    unknowns=int(unknowns), dense_limit=limit,
                    preferred=preferred, preference_changed_winner=ranked[0] != decision['cost_winner'])
    if diagnostics is not None:
        diagnostics.clear()
        diagnostics.update(decision)
    return ranked


def work_threads(dofs, options):
    """The assembly and matrix-size BLAS teams used by the configured solver."""
    from ghost_backend.execution.options import effective_assembly_threads, allocated_cpu_budget, blas_core_budget
    setting=options.get('blas_threads',1)
    desired=(1 if dofs<=256 else 4 if dofs<=1024 else 8 if dofs<=2048 else blas_core_budget()) if setting=='auto' else int(setting)
    if setting=='auto':desired=min(desired,blas_core_budget())
    return effective_assembly_threads(),min(max(1,desired),allocated_cpu_budget())


def stage_work(resources, n_angles, mode, assembly_threads=1, blas_threads=1):
    """Nonnegative work proxies, never measured seconds or a rank prediction.

    Near corrections and far coefficients stay separate so calibrated assembly
    can bound their contributions without fitting an underdetermined mixture.
    The compressed inverse has no promised rank advantage in the prior.
    """
    from ghost_backend.linalg.hierarchical import automatic_twod_hierarchical, HIERARCHICAL_MIN_UNKNOWNS
    import os
    if mode not in BACKENDS:raise ValueError('Unknown automatic backend.')
    n=max(1,int(resources['nodes'])); d=max(1,int(resources['system_dofs']))
    angles=max(1,int(n_angles)); kernels=max(1.,resources.get('operator_matrices',3)/3.)
    width=max(2,int(resources.get('basis_width',2)))
    far=max(1.,float(resources.get('operator_entries',n*n*kernels)))
    near=max(0.,float(resources.get('geometric_near_pairs',0)))*width*width*kernels
    assembly_threads=max(1,int(assembly_threads));blas_threads=max(1,int(blas_threads))
    threshold=int(os.environ.get('GHOST_HIERARCHICAL_MIN_UNKNOWNS','') or HIERARCHICAL_MIN_UNKNOWNS)
    hierarchical=automatic_twod_hierarchical(d)
    # Continuous at the actual LU/HODLR switch. Unknown rank does not promise
    # a compressed speedup; local measured stages supersede the work prior.
    factor=(min(d,max(1,threshold))*d*d*max(1.,math.log2(d)/math.log2(max(2,threshold)))
            if hierarchical else d**3)
    model=resources.get('hmatrix_storage')
    from ghost_backend.compressed import hmatrix
    if mode=='compressed' and model is not None and model['method']=='fmm_model' and hmatrix.selected(d):
        # FMM (ghost_backend.fmm): the assembly follows its near coefficients, the
        # inverse its stored entries times the rank, and a batch of angles reads the
        # operator and the inverse a few times. Calibrated with four threads on five
        # systems of 1,764 to 10,302 unknowns.
        entries=float(model['inverse_bytes'])/16
        return dict(assembly_far=3.*float(model['coefficients'])/assembly_threads,assembly_near=0.,
            compression=0.,factorization=300.*entries*model['inverse_rank']/blas_threads,
            rhs=9.*(float(model['retained_entries'])+entries)*angles/blas_threads,other=1.,
            factor_regime='compressed_fmm',assembly_threads=assembly_threads,blas_threads=blas_threads)
    if mode=='compressed' and model is not None and hmatrix.selected(d):
        # Hierarchical operator (compressed.hmatrix): coefficient queries cost
        # about 3.6 dense-assembly entries each (no reciprocal reuse), its
        # inverse scales with the inverse rank, and solves read both factors
        # about three times (one refinement step). Calibrated on the 20k-DOF
        # PEC cylinder at 10 GHz.
        rank=max(1,int(model['inverse_rank']))
        entries=float(model['retained_entries'])+float(model['inverse_bytes'])/16
        return dict(assembly_far=3.6*float(model['coefficients'])/assembly_threads,assembly_near=0.,
            compression=0.,factorization=3500.*d*rank*rank/blas_threads,rhs=3*entries*angles/blas_threads,other=1.,
            factor_regime='compressed_hmatrix',assembly_threads=assembly_threads,blas_threads=blas_threads)
    return dict(assembly_far=far/assembly_threads,assembly_near=near/assembly_threads,
        compression=(d*d*min(d,512)/assembly_threads if mode=='compressed' else 0.),
        factorization=factor/blas_threads,rhs=d*d*angles/blas_threads,other=1.,
        factor_regime='compressed_hodlr' if mode=='compressed' else 'hodlr' if hierarchical else 'lu',
        assembly_threads=assembly_threads,blas_threads=blas_threads)


def relative_cost(resources, n_angles, mode, assembly_threads=1, blas_threads=1):
    """Conservative stage prior until both backends have usable measurements."""
    if resources.get('analytic_zero'):
        return .001
    work=stage_work(resources,n_angles,mode,assembly_threads,blas_threads)
    return (.025+7e-7*(work['assembly_far']+work['assembly_near'])+
            4e-12*(work['factorization']+work['compression'])+2e-10*work['rhs'])


def workload(meshes, n_angles, mode, options):
    """Small aggregate of the actual planned systems, including their regimes."""
    from ghost_backend.execution.options import execution_scope
    with execution_scope(options):
        return _workload(meshes,n_angles,mode,options)


def _workload(meshes, n_angles, mode, options):
    totals={key:0. for key in ('assembly_far','assembly_near','compression','factorization','rhs','other')}
    systems=[]
    for row in meshes:
        resources=row['resources'];d=int(resources['system_dofs'])
        if resources.get('analytic_zero') or d<=0:return None
        assembly,blas=work_threads(d,options)
        work=stage_work(resources,n_angles,mode,assembly,blas)
        for key in totals:totals[key]+=work[key]
        signature=(row['formulation'],int(row['polynomial_degree']),row['polarization'],
                   work['factor_regime'],assembly,blas)
        systems.append((signature,d))
    if not systems:return None
    systems.sort()
    return dict(work=totals,signature=[list(signature) for signature,d in systems],
                unknowns=[d for signature,d in systems],angles=int(n_angles))


def available_candidates(candidates):
    """Copy candidates for ranking; every backend runs on any CPU host."""
    return {mode:dict(c) for mode,c in candidates.items()}


def rank_candidates(candidates, budget_gib, margin=.2, *, diagnostics=None, prefer_dense=True):
    available=available_candidates(candidates)
    if not available:
        raise RuntimeError('No compatible solver backend is available.')
    for mode,c in available.items():
        if mode not in BACKENDS or any(not math.isfinite(float(c[k])) or c[k] <= 0 for k in ('cost','peak_gb')):
            raise ValueError('Invalid automatic backend forecast.')
    fitting=[m for m,c in available.items() if c['peak_gb'] <= (1-margin)*budget_gib]
    margin_used=bool(fitting)
    if not fitting:
        fitting=[m for m,c in available.items() if c['peak_gb'] <= budget_gib]
    if not fitting:
        description=', '.join('{} {:.2f} GiB'.format(m,c['peak_gb']) for m,c in available.items())
        raise MemoryError('No compatible backend fits the {:.2f} GiB solve budget ({}).'.format(budget_gib,description))
    ranked=sorted(fitting,key=lambda m:(available[m]['cost'],BACKENDS.index(m)))
    cost_winner=ranked[0]
    dense_preference=prefer_dense and 'dense' in ranked and bool(available.get('compressed',{}).get('hmatrix'))
    if dense_preference:
        # Keep the conservative cold-start preference unless the caller has
        # qualified paired timing evidence. Memory admission is always first.
        ranked.remove('dense');ranked.insert(0,'dense')
    if diagnostics is not None:
        diagnostics.clear()
        diagnostics.update(cost_winner=cost_winner, selected=ranked[0], admitted=list(fitting),
            budget_gib=budget_gib, margin_fraction=margin, margin_applied=margin_used,
            excluded={m:('exceeds_budget' if c['peak_gb']>budget_gib else 'outside_memory_margin')
                      for m,c in available.items() if m not in fitting},
            dense_preference_applied=dense_preference,
            dense_preference_enabled=prefer_dense,
            preference_changed_winner=ranked[0]!=cost_winner)
    return ranked


def ranking_reason(decision):
    """Describe the actual policy, independently of the source of its costs."""
    if decision.get('nonlocal_layer_lu_preference'):
        return 'Automatic selected in-memory Dense LU for a fully nonlocal thin layer because both backends fit with RAM headroom.'
    if decision.get('policy') == 'memory_and_size_v1':
        return ('Automatic memory-and-size policy selected {} at {} unknowns; '
                'dense preference is below {} unknowns, subject to RAM admission.').format(
                    decision['selected'], decision['unknowns'], decision['dense_limit'])
    if decision['preference_changed_winner']:
        return ('Dense-first policy selected dense over the lower-cost compressed candidate; '
                'both are admitted by the memory policy.')
    if decision['dense_preference_applied']:
        return 'Dense-first policy and lowest candidate cost agree; memory admission retained.'
    return 'Selected the lowest-cost candidate in the memory-admitted set.'
