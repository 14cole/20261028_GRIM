"""Run from fresh process. PYTHONPATH must point to checkout/tools/GHOST."""
import argparse, json, os, shutil, threading, time, traceback, sys, subprocess
from pathlib import Path
from unittest.mock import patch
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--frequencies',default='1,2,3,4,5,6,7,8,9,10')
    parser.add_argument('--physical-cpus',type=int,default=4)
    parser.add_argument('--max-workers',type=int)
    parser.add_argument('--survey',action='store_true')
    args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False);os.environ['STUDY_OUT']=str(out)
    if hasattr(os,'sched_getaffinity'):
        affinity=sorted(os.sched_getaffinity(0))
        chosen=[];found=set()
        for cpu in affinity:
            topology=Path('/sys/devices/system/cpu/cpu%d/topology'%cpu)
            try: name=(topology/'physical_package_id').read_text().strip()+'_'+(topology/'core_id').read_text().strip()
            except OSError:name=str(cpu)
            if name not in found:
                found.add(name);chosen.append(cpu)
        os.sched_setaffinity(0,chosen[:args.physical_cpus])
    import psutil
    from PySide6.QtWidgets import QApplication,QMessageBox
    from PySide6.QtCore import QEventLoop
    from ghost_backend.ui.solver import SolverTab
    from ghost_backend.execution import frequency_sweep as sweep
    from ghost_backend.execution.options import allocated_cpu_budget
    from observers import event, measured_compute
    source=args.root.resolve()/'airfoil.geo';geom=out/source.name;shutil.copyfile(source,geom)
    try:
        rev=subprocess.check_output(['git','-C',str(args.root),'rev-parse','HEAD'],text=True).strip()
    except (OSError,subprocess.CalledProcessError):
        rev=None
    app=QApplication([]);tab=SolverTab();tab.resize(1100,720);tab.show();app.processEvents()
    tab.edit_geo_path.setText(str(geom));tab.cmb_units.setCurrentText('inches')
    tab.cmb_freq_mode.setCurrentIndex(0);tab.edit_freq_list.setText(args.frequencies)
    tab.cmb_elev_mode.setCurrentIndex(1);tab.edit_elev_start.setText('-90');tab.edit_elev_stop.setText('90');tab.edit_elev_step.setText('1')
    if args.survey:
        tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData('single'))
    tab.chk_export_after_solve.setChecked(True);tab.edit_output.setText(str(out/'result.grim'))
    start=time.monotonic();stop=threading.Event();root_process=psutil.Process()
    procs={};peak=0
    def monitor():
        nonlocal peak
        with open(out/'resources.jsonl','w') as file:
            while not stop.is_set():
                record={}
                for child in [root_process]+root_process.children(recursive=True):
                    try:
                        mem=child.memory_info().rss
                        cpu=child.cpu_times()
                        record[child.pid]=[mem,round(cpu.user+cpu.system,3)]
                    except (psutil.NoSuchProcess,psutil.AccessDenied):pass
                peak=max(peak,sum(v[0] for v in record.values()))
                file.write(json.dumps([time.monotonic(),record])+'\n');file.flush()
                stop.wait(.25)
    thread=threading.Thread(target=monitor,daemon=True);thread.start()
    info=dict(geometry=str(source),source_revision=rev,slurm_mem_per_node_mib=os.environ.get('SLURM_MEM_PER_NODE'),units=tab.cmb_units.currentText(),freq=args.frequencies,workflow=tab.cmb_mesh_workflow.currentText(),angles=[-90,90,1],cpus=allocated_cpu_budget(),affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,start=start,survey=args.survey,requested_max_workers=args.max_workers)
    (out/'inputs.json').write_text(json.dumps(info,indent=2));print(info,flush=True)
    event(event='run_start',start=start)
    errors=[]
    def critical(owner, title, text, *args):
        errors.append([title,text]);event(event='gui_error',message=text);print('ERROR',text,flush=True);return QMessageBox.Ok
    original_plan=sweep._plan
    def observe_plan(*a,**kw):
        records=original_plan(*a,**kw)
        event(event='plan',records=[{k:v for k,v in row.items() if k in ('frequency','memory_gib','cpus','cost','angle_batch_size')} for row in records],args_workers=a[4],budget=a[5],cores=a[6])
        return records
    try:
        with patch.object(sweep,'_compute',measured_compute),patch.object(sweep,'_plan',observe_plan),patch.object(QMessageBox,'critical',critical):
            if args.max_workers is not None:
                sweep.AUTO_MAX_WORKERS=args.max_workers
            tab.btn_run.click()
            if tab._solve_thread is None: raise RuntimeError('no worker: '+str(errors))
            tab._solve_worker.frequency_completed.connect(lambda run,f,_: event(event='frequency_published',frequency=f))
            loop=QEventLoop();tab._solve_thread.finished.connect(loop.quit);loop.exec();app.processEvents()
    except BaseException:
        errors.append(['harness',traceback.format_exc()])
        raise
    finally:
        stop.set();thread.join()
        elapsed=time.monotonic()-start
        result=tab.last_result or {};meta=result.get('metadata',{})
        (out/'summary.json').write_text(json.dumps(dict(elapsed_s=elapsed,peak_tree_rss=peak,status=tab.lbl_status.text(),count=tab.lbl_frequency_count.text(),errors=errors,execution=meta.get('frequency_execution'),profile=meta.get('runtime_profile')),default=str,indent=2))
        print('END',elapsed,'s',round(peak/1024**3,3),'GiB',tab.lbl_status.text(),flush=True)
        tab.close();app.processEvents()
    return 0 if (out/'result.grim').is_file() and not errors else 1
if __name__=='__main__':
    sys.exit(main())
