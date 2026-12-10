"""Compare Dense and Compressed on a complete two-frequency bistatic workstation job."""
from argparse import ArgumentParser
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import numpy as np
import psutil

GIB = 1024**3
POLS = ('VV', 'HH')
EXPECTED = '3a246338e62650e802fd20676005e8c7ca0a8c6d'
EXPECTED_GHOST_TREE = 'e804028b9f4379111a4b62ba802899dafcf0a248'


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def discover_tree(supplied):
    for tree in ([supplied.resolve()] if supplied else [*Path(__file__).resolve().parents, Path.cwd()]):
        if (tree / 'tools/GHOST/ghost_backend/twod/solver.py').is_file():
            return tree
    raise ValueError('Pass --root pointing to the candidate GRIM checkout.')


def cgroup_files():
    """Find v1/v2 memory controls visible from this process, including parent limits."""
    if platform.system() != 'Linux':
        return []
    paths = set()
    for line in Path('/proc/self/cgroup').read_text().splitlines():
        _, names, path = line.split(':', 2)
        if not names or 'memory' in names.split(','):
            root = Path('/sys/fs/cgroup') if not names else Path('/sys/fs/cgroup/memory')
            # Container-namespace paths can map the group directly at root.
            node = (root / path.strip('/')).resolve()
            if not node.is_relative_to(root):
                node = root
            while True:
                limit = node / ('memory.max' if not names else 'memory.limit_in_bytes')
                used = node / ('memory.current' if not names else 'memory.usage_in_bytes')
                if limit.is_file() and used.is_file():
                    value = limit.read_text().strip()
                    if value.isdigit() and int(value) < (1 << 60):
                        paths.add((int(value), used))
                if node == root:
                    break
                node = node.parent
    return sorted(paths)


def memory(groups):
    vm = psutil.virtual_memory()
    return min([vm.available] + [max(0, cap - int(used.read_text())) for cap, used in groups])


def host(groups):
    import scipy
    from ghost_backend.twod.solver import _solve_memory_limit_gb
    from ghost_backend.execution.options import fresh_cpu_budget
    from ghost_backend.twod.assembly.native import far, near, table
    vm = psutil.virtual_memory()
    hints = []
    if platform.system() == 'Linux':
        for info in ('product_name', 'sys_vendor'):
            p = Path('/sys/devices/virtual/dmi/id') / info
            if p.is_file():
                hints.append(p.read_text().strip())
    elif platform.system() == 'Windows':
        try:
            cmd = ['powershell.exe', '-NoProfile', '-Command',
                   '$c=Get-CimInstance Win32_ComputerSystem; $c.Manufacturer; $c.Model']
            s = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=True)
            hints += s.stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            pass
    virtual = any(term in ' '.join(hints).lower() for term in
                  ('virtual', 'vmware', 'amazon ec2', 'google compute', 'qemu', 'kvm', 'hyper-v', 'openstack'))
    return dict(os=platform.platform(), logical_cpu_count=psutil.cpu_count(),
                desktop_cpu_grant=fresh_cpu_budget(interactive=True), allocated_cpu_grant=fresh_cpu_budget(),
                native_libraries_available=dict(near=near.available(),far=far.library() is not None,table=table.library() is not None),
                python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, psutil=psutil.__version__,
                visible_total_gib=vm.total/GIB, visible_available_gib=vm.available/GIB,
                effective_capacity_gib=min([vm.total] + [n for n, _ in groups])/GIB,
                effective_available_gib=memory(groups)/GIB, solver_default_limit_gib=_solve_memory_limit_gb(),
                cgroup_limits_gib=[cap/GIB for cap, _ in groups], machine_model=hints,
                hosting='virtualized hardware indicated' if virtual else 'physical or virtual unconfirmed',
                ci=bool(os.environ.get('GITHUB_ACTIONS')))


def geometry(panels):
    # A lossy, displaced, skewed dielectric boundary. Same literal input for both solvers.
    raw = [(-.20,-.18),(-.17,.20),(.20,.16),(.17,-.20)]
    scale = math.sqrt(panels / 1536)
    pts = [(scale*x+.023, scale*y-.011) for x, y in raw]
    body = ['Title: lossy asymmetric dielectric', '', 'Segment: dielectric 3',
            f'properties: 3 {panels//4} 0 1 0']
    body.extend(' '.join(f'{v:.16g}' for v in (*a,*b)) for a,b in zip(pts,pts[1:]+pts[:1]))
    return '\n'.join([*body, '', 'IBCS_Resistances:', '', 'Dielectrics:', '1 4.0 -0.2 1.0 0.0', ''])


def grid(count, phase):
    a = [round(-180 + phase + 360 * i / count, 7) for i in range(count)]
    return a[1::2] + a[::2]


def setup(cfg, out, panels, mode, budget):
    from ghost_backend.execution.options import automatic_run
    from ghost_backend.runs.inputs import load_geometry_snapshot
    geo = out/'fixture.geo'
    text = geometry(panels)
    if not geo.exists() or geo.read_text(encoding='utf-8') != text:
        geo.write_text(text, encoding='utf-8')
    snap, material_dir = load_geometry_snapshot(str(geo), {})
    args = dict(geometry_snapshot=snap, geometry_units='meters', material_base_dir=material_dir,
                incidence_angles_deg=cfg['incidences_deg'], observation_angles_deg=cfg['receivers_deg'],
                frequencies_ghz=cfg['frequencies_ghz'])
    opts = dict(automatic_run('bistatic')['execution_options'], factorization=mode, basis_order=1,
                mesh_grading=False, ram_budget_gib=budget)
    return geo,args,opts


def forecast(cfg,out,panels,mode,budget):
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.execution.selection import select_bistatic_backend
    _,args,opts = setup(cfg,out,panels,mode,budget)
    workers = 1 if mode=='dense' else min(len(args['frequencies_ghz']),cfg['workers'])
    with cpu_allocation_scope(max(1,cfg['cpus']//workers)):
        rows = []
        for f in args['frequencies_ghz']:
            selected = select_bistatic_backend(dict(args,frequencies_ghz=[f]),opts,
                                               compact_output=True,write_recovery=True)
            rows.append(dict(ghz=f, peak_gib=selected['candidates'][mode]['peak_gb'],
                             unknowns=max(m['unknowns'] for m in selected['meshes'])))
        return rows


def pick_panels(cfg,out,budget):
    # Size a funded same-mesh Dense reference, with ordinary admission left active.
    target = .80 * budget
    lo, hi = 4, 5000  # units of 4; stock public solver accepts up to 20,000 panels
    selected = 0
    while lo <= hi:
        m = (lo + hi)//2
        try:
            peak = max(p['peak_gib'] for p in forecast(cfg,out,4*m,'dense',budget))
        except MemoryError:
            peak = math.inf
        if peak <= target:
            selected = 4*m
            lo = m+1
        else:
            hi = m-1
    if not selected:
        raise MemoryError('The smallest Dense reference does not fit the available budget.')
    return selected


def run_solver(cfg,out,mode):
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.execution.recovery_export import export_run
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey
    budget = cfg['grants_gib'][mode]
    geo,args,opts = setup(cfg,out,cfg['panels'],mode,budget)
    run_dir = out/mode
    run_dir.mkdir()
    rec = RecoveryRun.create(run_dir,args,opts,'double',False,source_path=str(geo))
    workers = 1 if mode=='dense' else cfg['workers']
    t = time.monotonic()
    with compact_samples(), cpu_allocation_scope(cfg['cpus']):
        result = run_fresh(solve_bistatic_rcs_2d_survey,args,opts,'double',False,
                           recovery=rec,frequency_workers=workers)
    solve_wall = time.monotonic()-t
    execution = result['metadata']['frequency_execution']
    rec = RecoveryRun.open(rec.directory)
    if rec.completed()!=cfg['frequencies_ghz']:
        raise ValueError('Recovered frequency order or coverage is wrong.')
    result = rec.result()
    channels = []
    for f in rec.completed():
        md=rec.header(f)['metadata']
        if md.get('mesh_convergence_certified') or not md['quality_gate']['passed']:
            raise ValueError('Unexpected mesh certification or failed gate.')
        report={}
        for p in POLS:
            row=md['channel_metadata'][p]
            allowed={'cpu_compressed','cpu_hmatrix'} if mode=='compressed' else {'cpu'}
            if row['linear_backend'] not in allowed or not row['quality_gate']['passed'] or row['panel_count'] != cfg['panels']:
                raise ValueError(f'Unexpected {mode} result: {p}, {row["linear_backend"]}, {row["panel_count"]} panels.')
            report[p]=dict(backend=row['linear_backend'],panels=row['panel_count'],condition=row['condition_est_max'],
                           residual=row['residual_norm_max'])
        channels.append(dict(ghz=f,channels=report))
    cuts = sorted(cfg['incidences_deg'])
    paths=[run_dir/f'cut_{i:04d}.grim' for i in range(len(cuts))]
    (run_dir/'exporting').touch()
    export_run(result,[str(p) for p in paths],source_path=str(geo))
    save(run_dir/'record.json',dict(seconds_to_recover=solve_wall,export_seconds=time.monotonic()-t-solve_wall,
         requested_frequency_workers=workers,frequency_execution=execution,frequencies=channels,
         recovery=str(rec.directory.relative_to(out)),exports=[p.name for p in paths]))
    print(mode,'published',flush=True)


def monitor(cfg,out,mode,groups):
    args=[sys.executable,str(Path(__file__).resolve()),'--root',str(cfg['root']),'--out',str(out),'--child',mode]
    t=time.monotonic()
    peak=0; phases={'solve_and_recovery':0,'final_export':0}
    low=memory(groups)
    with (out/f'{mode}.log').open('w', encoding='utf-8') as log:
        process=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
        root=psutil.Process(process.pid)
        while process.poll() is None:
            try:
                rss=0
                for p in [root,*root.children(recursive=True)]:
                    try:
                        rss+=p.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.AccessDenied):
                        pass
                phase='final_export' if (out/mode/'exporting').exists() else 'solve_and_recovery'
                phases[phase]=max(phases[phase],rss)
                peak=max(peak,rss)
            except psutil.NoSuchProcess:
                pass
            low=min(low,memory(groups))
            time.sleep(.05)
    stats=dict(wall_seconds=time.monotonic()-t,exit_code=process.returncode,peak_tree_rss_gib=peak/GIB,
               phase_peak_tree_rss_gib={k:v/GIB for k,v in phases.items()},min_effective_available_gib=low/GIB,
               ratio_of_solver_grant=peak/GIB/cfg['grants_gib'][mode],sample_interval_seconds=.05)
    save(out/f'{mode}-measurement.json',stats)
    if process.returncode:
        # Preserve the Python refusal or native exit code when only the JSON report is copied.
        log_path = out / (mode + '.log')
        with log_path.open('rb') as log:
            log.seek(max(0, log_path.stat().st_size - 1500))
            tail = log.read().decode('utf-8', errors='replace').strip()
        raise RuntimeError(f'{mode} exit {process.returncode}. {tail}')
    return stats


def compare_exports(cfg,out):
    from ghost_backend.io.grim import load_grim_npz
    errors=np.zeros((len(POLS),len(cfg['frequencies_ghz'])))
    peaks=np.zeros_like(errors)
    for i,inc in enumerate(sorted(cfg['incidences_deg'])):
        amps=[]
        for mode in ('dense','compressed'):
            with load_grim_npz(out/mode/f'cut_{i:04d}.grim') as z:
                for key,expected in [('frequencies',sorted(cfg['frequencies_ghz'])),
                                     ('azimuths',sorted(cfg['receivers_deg'])),('polarizations',POLS)]:
                    if not np.array_equal(z[key],expected):
                        raise ValueError(f'Unexpected {mode} export axis: {key}.')
                import re
                match=re.search(r'theta_inc_deg=([-+\d.eE]+)',str(z['history'].item()))
                # The GUI export history uses six significant digits, while the filenames
                # in recovery use six decimal places. Verify the incidence in stored units.
                if match is None or match[1] != f'{inc:g}':
                    raise ValueError(f'Incidence identity mismatch: expected {inc:g}.')
                field=z['rcs_amp_real']+1j*z['rcs_amp_imag']
                if field.shape!=(len(cfg['receivers_deg']),1,len(cfg['frequencies_ghz']),len(POLS)):
                    raise ValueError('Unexpected complex field shape.')
                if not np.isfinite(field).all():
                    raise ValueError('Nonfinite field in export.')
                amps.append(field[:,0])
        errors=np.maximum(errors,np.max(np.abs(amps[1]-amps[0]),axis=0).T)
        peaks=np.maximum(peaks,np.max(np.abs(amps[0]),axis=0).T)
    if np.any(peaks<=0):
        raise ValueError('Expected nonzero reference amplitude.')
    normalized=errors/peaks
    return dict(frequencies_ghz=sorted(cfg['frequencies_ghz']),
                max_abs_difference_over_dense_peak={p:list(row) for p,row in zip(POLS,normalized)},
                sample_count=2*len(cfg['incidences_deg'])*len(cfg['receivers_deg'])*len(cfg['frequencies_ghz']),
                tolerance=1e-8,passed=bool(np.max(normalized)<1e-8))


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,help='GRIM checkout to run; default is the checkout containing this script.')
    ap.add_argument('--out',type=Path,help='New or empty evidence directory.')
    ap.add_argument('--smoke',action='store_true',help='Small real GUI-compatible solve, for verifying the runner.')
    ap.add_argument('--plan-only',action='store_true',help='Size the same-mesh pair and write its frequency forecasts.')
    ap.add_argument('--panels',type=int,help='Total panels (multiple of four). Default sizes Dense near current grant.')
    ap.add_argument('--grant-gib',type=float,help='Ceiling for both backends. Default is the current solver budget, up to 32 GiB for this experiment.')
    ap.add_argument('--dense-grant-gib',type=float,help='Override the Dense ceiling, still subject to the solver live limit.')
    ap.add_argument('--compressed-grant-gib',type=float,help='Override the Compressed ceiling; default is bounded by the estimated pool reservation.')
    ap.add_argument('--workers',type=int,default=2,help='Requested Compressed frequency workers. Dense always runs serially across frequencies.')
    ap.add_argument('--cpus',type=int,help='Requested CPU grant. Default uses solver desktop CPU detection.')
    ap.add_argument('--frequencies',type=float,nargs='+',default=[12.25,11.75])
    ap.add_argument('--incidences',type=int)
    ap.add_argument('--receivers',type=int)
    ap.add_argument('--child',choices=['dense','compressed'],help=__import__('argparse').SUPPRESS)
    a=ap.parse_args()
    root=discover_tree(a.root)
    sys.path.insert(0,str(root/'tools/GHOST'))
    now=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=(a.out or Path.cwd()/('bistatic-workstation-'+now)).resolve()
    if a.child:
        run_solver(json.loads((out/'plan.json').read_text()),out,a.child)
        return
    if out.exists() and any(out.iterdir()):
        ap.error('--out already contains files. Choose a new directory.')
    if a.panels is not None and (not 4<=a.panels<=20000 or a.panels%4):
        ap.error('--panels must be 4..20000 in multiples of four.')
    if not a.frequencies or any(not math.isfinite(f) or f<=0 for f in a.frequencies) or len(a.frequencies)!=len(set(a.frequencies)):
        ap.error('Choose distinct positive finite frequencies.')
    for n in (a.cpus,a.workers,a.incidences,a.receivers):
        if n is not None and n<1:
            ap.error('Counts must be positive.')
    out.mkdir(parents=True,exist_ok=True)
    groups=cgroup_files()
    system=host(groups)
    try:
        system['product_head']=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
        system['tracked_ghost_tree']=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD:tools/GHOST'],text=True,stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(
            ['git', '-C', str(root), 'status', '--porcelain', '--', 'tools/GHOST'], text=True
        ).strip()
        system['source_matches_product_commit'] = system['tracked_ghost_tree'] == EXPECTED_GHOST_TREE and not dirty
    except (OSError,subprocess.SubprocessError):
        system.update(product_head=None,source_matches_product_commit=None)
    save(out/'host.json',system)
    summary={'host':system,'outcome':'planning','fixture_type':'specified P1, lossy asymmetric bulk dielectric',
             'target_commit':EXPECTED,'qualification':'Field agreement, grant admission, and physical host coverage are reported separately.'}
    save(out/'summary.json',summary)
    try:
        cpus=min(a.cpus or system['desktop_cpu_grant'],system['allocated_cpu_grant'])
        inc = a.incidences or (3 if a.smoke else 12)
        obs = a.receivers or (17 if a.smoke else 721)
        budget=min(system['solver_default_limit_gib'],a.grant_gib or (4 if a.smoke else 32))
        upper_dense=min(a.dense_grant_gib or budget,budget)
        if any(v is not None and (not math.isfinite(v) or v<=0) for v in
               [a.grant_gib,a.dense_grant_gib,a.compressed_grant_gib]) or upper_dense<=0:
            raise ValueError('Use positive finite RAM grants; the solver must detect free memory.')
        cfg=dict(root=str(root),cpus=cpus,workers=a.workers,frequencies_ghz=a.frequencies,
                 incidences_deg=grid(inc,.31),receivers_deg=grid(obs,.73))
        panels=a.panels or (256 if a.smoke else pick_panels(cfg,out,upper_dense))
        dense_rows=forecast(cfg,out,panels,'dense',upper_dense)
        cr=forecast(cfg,out,panels,'compressed',budget)
        width=min(a.workers,len(a.frequencies),cpus)
        if a.compressed_grant_gib is None:
            from ghost_backend.execution.frequency_sweep import WORKER_GIB
            # Fund each worker process in addition to the solver's per-frequency
            # reservation. If the live limit is lower, ordinary admission decides.
            peaks = sorted((row['peak_gib'] for row in cr), reverse=True)[:width]
            reserve = width * WORKER_GIB + 1.25 * sum(peaks)
            compressed_budget = min(budget, 1.12 * reserve)
        else:
            compressed_budget=min(budget,a.compressed_grant_gib)
        cr=forecast(cfg,out,panels,'compressed',compressed_budget)
        cfg.update(panels=panels,grants_gib={'dense':upper_dense,'compressed':compressed_budget},
                   per_frequency_forecast={'dense':dense_rows,'compressed':cr},automatic_size=not(a.panels or a.smoke),
                   geometry_sha256=hashlib.sha256((out/'fixture.geo').read_bytes()).hexdigest())
        save(out/'plan.json',cfg)
        print('Plan:',panels,'panels.',cfg['grants_gib'],'GiB.',out,flush=True)
        summary.update(outcome='planned',plan='plan.json',runs={},
                       settings=dict(panels=panels,cpus=cpus,requested_workers=a.workers,
                         incidence_count=inc,receiver_count=obs,frequencies_ghz=a.frequencies,
                         geometry_sha256=cfg['geometry_sha256'],grants_gib=cfg['grants_gib'],
                         per_frequency_forecast=cfg['per_frequency_forecast']))
        save(out/'summary.json',summary)
        if a.plan_only:
            return
        for mode in ('dense','compressed'):
            print('Starting',mode,flush=True)
            rec=monitor(cfg,out,mode,groups)
            summary['runs'][mode]=rec
            summary['runs'][mode]['recovery_and_export']=json.loads((out/mode/'record.json').read_text())
            save(out/'summary.json',summary)
        summary['fields']=compare_exports(cfg,out)
        if not summary['fields']['passed']:
            raise ValueError('Fields exceed the predeclared full-grid tolerance of 1e-8.')
        summary['effective_capacity_in_32gb_class']=28<=system['effective_capacity_gib']<=33
        summary['measured_peak_fraction_of_effective_capacity']={
            k:v['peak_tree_rss_gib']/system['effective_capacity_gib'] for k,v in summary['runs'].items()}
        summary['measured_tree_rss_within_grant']={k:v['ratio_of_solver_grant']<=1 for k,v in summary['runs'].items()}
        summary['outcome']='passed' if all(summary['measured_tree_rss_within_grant'].values()) else 'measured_tree_rss_above_grant'
        save(out/'summary.json',summary)
        print(summary['outcome'],summary['fields'],out/'summary.json',flush=True)
        if summary['outcome']!='passed':
            raise SystemExit(2)
    except Exception as exc:
        summary.update(outcome='failed',reason=f'{type(exc).__name__}: {exc}')
        save(out/'summary.json',summary)
        raise

if __name__=='__main__':
    main()
