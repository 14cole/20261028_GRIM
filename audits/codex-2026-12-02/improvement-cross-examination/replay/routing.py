"""Rerank actual public GHOST resource forecasts. No solve or real allocation of a matrix."""
import json, os, re, sys, subprocess, time
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options, selection
from ghost_backend.execution.policy import rank_candidates
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.preparation import preparation_scope
from ghost_backend.twod import solver
source=Path(os.environ['CLAUDE_RESULTS'])
dest=Path(__file__).resolve().parent
thin=(source/'thin6000.geo').read_text()
conductor=(source/'dense10000.geo').read_text()
geos={'nonlocal':thin,'pec':conductor,'pec6000':(source/'dense6000.geo').read_text(),
      'one_local_pol':thin.replace('4.0 -0.3 1.5 -0.2','4.0 -0.3 1.0 0.0'),
      'per_wave_pec':re.sub(r'properties: 2 \d+', 'properties: 2 -300', conductor)}
assert geos['one_local_pol']!=thin and geos['per_wave_pec']!=conductor
for key, value in geos.items(): (dest/(key+'.geo')).write_text(value)
snaps={k:build_geometry_snapshot(*parse_geometry(v)) for k,v in geos.items()}
base_options=options.validate_options(dict(options.EFFICIENT_DEFAULTS,factorization='automatic',mesh_strategy='global',mesh_grading=False,basis_order=1))
data=[]
def run(case, frequencies, budget, cpus=3, force_h_off=False, simulate=False, pol=None, certified=False, storage="auto"):
    common=dict(base_options, dense_residual_storage=storage)
    args=dict(geometry_snapshot=snaps[case],frequencies_ghz=frequencies,elevations_deg=list(range(0,360,2)),geometry_units='meters')
    if pol: args['polarization']=pol
    started=time.perf_counter()
    hostdict=dict(GHOST_HMATRIX_MIN_UNKNOWNS='0') if force_h_off else {}
    with patch.dict(os.environ,hostdict),options.cpu_allocation_scope(cpus), options.execution_scope(common,assembly_threads=cpus,memory_budget_gib=budget),linear_precision('double'):
        host=solver._solve_memory_limit_gb()
        memory = patch.object(solver,'_solve_memory_limit_gb',return_value=budget) if simulate else nullcontext()
        with memory:
            record=dict(fixture=case,freqs=frequencies,configured_gib=budget,planner_limit_gib=solver._solve_memory_limit_gb(),physical_host_capped_gib=host,simulated_exact_budget=simulate,cpus=cpus,forced_H_disabled=force_h_off,polarization=pol,certified=certified,configured_residual_storage=storage)
            try:
                selected=selection.select_backend(args,common,certified)
            except MemoryError as err:
                record.update(error=str(err))
            else:
                rows=selected['meshes']
                meshes=[dict(frequency=r['frequency_ghz'],phase=r['phase'],pol=r['polarization'],form=r['formulation'],n=r['unknowns'],nodes=r['resources']['nodes'],h=bool(r['resources'].get('hmatrix_storage')),
                             compressed_model=r.get('backend_memory_plans',{}).get('compressed',{}).get('model'),
                             compressed_storage_limit=r.get('backend_memory_plans',{}).get('compressed',{}).get('storage_limit_bytes'),
                             dense_bytes_on_disk=r.get('backend_memory_plans',{}).get('dense',{}).get('temporary_disk_bytes'),
                             dense_storage=r.get('backend_memory_plans',{}).get('dense',{}).get('residual_storage')) for r in rows]
                candidates=selected['candidates']; decision=selected['ranking']
                cost_only=rank_candidates(candidates,selected['admission_budget_gib'],decision['margin_fraction'],prefer_dense=False)[0]
                all_nonlocal=all(r['form']=='thin_dielectric_layer' and r['n']==2*r['nodes'] and not r['h'] for r in meshes)
                any_nonlocal=any(r['form']=='thin_dielectric_layer' and r['n']==2*r['nodes'] and not r['h'] for r in meshes)
                per_row_h=[r['h'] for r in meshes]
                record.update(selected=selected['selected'],candidates={k:{kk:vv for kk,vv in val.items() if kk in ['cost','peak_gb','hmatrix']} for k,val in candidates.items()},meshes=meshes,admission=decision,retry=selected['retry_order'],batch=selected['angle_batch_size'],
                              cost_only=cost_only,broad_no_H_cost=selected['selected'] if candidates['compressed'].get('hmatrix') else cost_only,
                              all_nonlocal_cost=cost_only if all_nonlocal else selected['selected'],
                              all_nonlocal_prefer_admitted_dense=('dense' if 'dense' in decision['admitted'] else selected['selected']) if all_nonlocal else selected['selected'],any_nonlocal=any_nonlocal,
                              only_in_ram_nonlocal_prefer_dense=('dense' if (all_nonlocal and 'dense' in decision['admitted'] and all(r['dense_storage']=='memory' for r in meshes)) else selected['selected']),all_nonlocal=all_nonlocal,has_mixed_H_rows=len(set(per_row_h))>1)
    record['probe_seconds']=time.perf_counter()-started
    data.append(record)
    (dest/'routing.json').write_text(json.dumps(data,indent=2))
    print(case,frequencies,budget,cpus,force_h_off,simulate,record.get('selected'),record.get('cost_only'),record.get('all_nonlocal'),round(record['probe_seconds'],2),flush=True)
def cases():
    for case,f in [('nonlocal',9),('pec',2)]:
        with preparation_scope():
            for budget in (3.5,4,5,6,32):
                run(case,[f],budget)
            run(case,[f],32,simulate=True)
    # The active environment affects hierarchical eligibility when the forecasts
    # are originally computed; each override gets a fresh preparation scope.
    for cpus in [1,2,4]:
        with preparation_scope(): run('nonlocal',[9],32,cpus=cpus,simulate=True)
    for case in ['pec','pec6000']:
        with preparation_scope(): run(case,[2],32,force_h_off=True,simulate=True)
    with preparation_scope():
        run('one_local_pol',[9],32,simulate=True)
        run('one_local_pol',[8,9],32,simulate=True)
    with preparation_scope():
        for f in [[.5],[15.],[.5,15.]]: run('per_wave_pec',f,32,simulate=True)
    with preparation_scope(): run('pec6000',[2],32,simulate=True)
    with preparation_scope():
        for cap in (3.5,4,5,6,32):
            run('nonlocal',[9],cap,storage='memory')
if __name__=='__main__': cases()
