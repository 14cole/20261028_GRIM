"""Measure one new offscreen GUI solve on an isolated four-CPU Linux allocation."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time
from unittest.mock import patch

from observers import event, solve_worker


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('directory', type=Path)
    p.add_argument('arm', choices=('serial', 'equal', 'split'))
    args = p.parse_args()
    root = args.root.resolve()
    out = args.directory.resolve()
    out.mkdir(parents=True)
    os.environ['SCHEDULE_OUT'] = str(out)
    sys.path.insert(0, str(root/'tools/GHOST'))

    # Each test arm receives a four-logical-CPU machine and the desktop's
    # standard reserve of one. Prefer distinct physical cores where available.
    cores = {}
    for cpu in sorted(os.sched_getaffinity(0)):
        t = Path('/sys/devices/system/cpu') / f'cpu{cpu}/topology'
        location = tuple((t/k).read_text().strip() for k in ('physical_package_id', 'core_id'))
        cores.setdefault(location, cpu)
    if len(cores) < 3:
        raise RuntimeError(f'Need at least three independent physical cores. Available: {cores}')
    affinity = list(cores.values())[:4]
    if len(affinity) < 4:
        affinity += sorted(set(os.sched_getaffinity(0)) - set(affinity))[:4-len(affinity)]
    if len(affinity) != 4:
        raise RuntimeError(f'Need four logical CPUs for the normal desktop grant: {affinity}')
    os.sched_setaffinity(0, affinity)

    import psutil
    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtCore import QEventLoop
    from ghost_backend.ui.solver import SolverTab
    from ghost_backend.execution import frequency_sweep as sweep, options
    from ghost_backend.execution.options import cpu_allocation_scope, fresh_cpu_budget
    assert fresh_cpu_budget(interactive=True) == 3
    with cpu_allocation_scope(3):
        assert options.blas_core_budget() == 3

    app = QApplication([])
    tab = SolverTab()
    tab.show()
    app.processEvents()
    geometry = out/'airfoil.geo'
    shutil.copyfile(root/'airfoil.geo', geometry)
    tab.edit_geo_path.setText(str(geometry))
    tab.cmb_units.setCurrentText('inches')
    tab.cmb_freq_mode.setCurrentIndex(0)
    tab.edit_freq_list.setText('9, 10')
    tab.cmb_elev_mode.setCurrentIndex(1)
    tab.edit_elev_start.setText('-90')
    tab.edit_elev_stop.setText('90')
    tab.edit_elev_step.setText('1')
    tab.chk_export_after_solve.setChecked(True)
    tab.edit_output.setText(str(out/'result.grim'))

    original_plan = sweep._plan
    original_dispatch = sweep.compute_parallel
    def plan(arguments, opts, certified, freqs, workers, budget, team):
        records = original_plan(arguments, opts, certified, freqs, workers, budget, team)
        if args.arm == 'split':
            assert (workers, team) == (2, 3) and [r['frequency'] for r in records] == [10., 9.]
            old = records[0]
            # Recompute CPU-dependent matrix plan, storage and grants for the
            # 10 GHz job; the 9 GHz plan keeps the shipping one-core price.
            extended, = original_plan(arguments, opts, certified, [10.], 1, budget, 2)
            assert extended['cpus'] == 2 and records[1]['cpus'] == 1
            records = [extended, records[1]]
            assert sum(r['memory_gib'] for r in records) <= budget
            assert sum(r['temporary_disk_bytes'] for r in records) <= sweep._scratch_capacity(opts)
            event('repriced', frequency=10., old_cost=old['cost'], new_cost=extended['cost'],
                  old_ram=old['memory_gib'], new_ram=extended['memory_gib'],
                  old_scratch=old['temporary_disk_bytes'], new_scratch=extended['temporary_disk_bytes'],
                  backend=extended['selection']['selected'], batch=extended['angle_batch_size'])
        event('plan', width=workers, team_budget=team, ram_available=budget,
              records=[{k:r[k] for k in ('frequency','cpus','memory_gib','temporary_disk_bytes','cost')} for r in records])
        return records

    def dispatch(solve, arguments, directory, store, opts, precision, certified, freq_workers, budget, **kwargs):
        event('budget', cpus=fresh_cpu_budget(), blas_cores=options.blas_core_budget(), ram_available=budget)
        if args.arm == 'serial':
            freq_workers = 1
        return original_dispatch(solve,arguments,directory,store,opts,precision,certified,freq_workers,budget,**kwargs)

    root_process = psutil.Process()
    peak = 0
    seen = {}
    initial_cpu = sum(root_process.cpu_times()[:2])
    stop = threading.Event()
    def monitor():
        nonlocal peak
        while not stop.is_set():
            total = 0
            for proc in [root_process, *root_process.children(recursive=True)]:
                try:
                    total += proc.memory_info().rss
                    seen[proc.pid] = max(sum(proc.cpu_times()[:2]), seen.get(proc.pid,0.))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            peak = max(peak,total)
            stop.wait(.2)
    errors = []
    def critical(owner,title,message,*items):
        errors.append([title,message])
        return QMessageBox.Ok

    original_setup = tab._capture_run_setup
    def setup():
        # All three arms get the same GUI defaults and explicit RAM ceiling.
        request = original_setup()
        request['execution_options'] = dict(request['execution_options'],ram_budget_gib=12.)
        return request
    results = dict(arm=args.arm,affinity=affinity,cores_map=list(cores.items()),
                   physical_host=psutil.cpu_count(logical=False),solver_cpus=3,ram_ceiling_gib=12)
    start = time.monotonic()
    sampler = threading.Thread(target=monitor,daemon=True)
    sampler.start()
    try:
        with ExitStack() as stack:
            stack.enter_context(patch.object(sweep,'_plan',plan))
            stack.enter_context(patch.object(sweep,'compute_parallel',dispatch))
            stack.enter_context(patch.object(sweep,'_compute',solve_worker))
            stack.enter_context(patch.object(tab,'_capture_run_setup',setup))
            stack.enter_context(patch.object(QMessageBox,'critical',critical))
            tab.btn_run.click()
            assert tab._solve_thread is not None, errors
            tab._solve_worker.frequency_completed.connect(lambda key,f,_: event('saved',frequency=f))
            loop = QEventLoop()
            tab._solve_thread.finished.connect(loop.quit)
            loop.exec()
            app.processEvents()
    finally:
        elapsed = time.monotonic()-start
        stop.set()
        sampler.join()
        events=[json.loads(row) for row in (out/'events.jsonl').read_text().splitlines()]
        result=tab.last_result or {}
        results.update(wall_seconds=elapsed, peak_tree_rss_gib=peak/2**30,
            mean_tree_cores=(sum(seen.values())-initial_cpu)/elapsed,
            publications=[dict(frequency=e['frequency'],elapsed=e['t']-start) for e in events if e['kind']=='saved'],
            execution=result.get('metadata',{}).get('frequency_execution'),errors=errors,status=tab.lbl_status.text())
        (out/'run.json').write_text(json.dumps(results,indent=2))
        print(json.dumps({k:v for k,v in results.items() if k!='cores_map'}),flush=True)
        tab.close()
        app.processEvents()
    assert (out/'result.grim').is_file() and not errors


if __name__ == '__main__':
    main()
