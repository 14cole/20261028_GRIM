"""Measure unchanged build/next/revisit, bounded PNG reuse and an export worker prototype.
Run alone. No edits to GRIM. Fixed machine and rendering backend for all variants.
Export uses GRIM's staging, legend, filename and manifest machinery throughout.
Use GRIM_FAST_SMOKE=1 to cut only the repetitions and sample count for a smoke run.
"""
import os, sys, time, tempfile, shutil, logging, multiprocessing, concurrent.futures
from pathlib import Path
from unittest.mock import patch
from functools import lru_cache
from statistics import median
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path.insert(0,str(Path('grim').resolve()))
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
from GRIM_Backend.reports import report as r
from PIL import Image
def render(job):
    spec,path,frame,dpi,style=job
    r.render_plot_png(spec,path,width_points=frame.width,height_points=frame.height,dpi=dpi,style=style)
    return path
def contents(folder):
    return {p.relative_to(folder):p.read_bytes() for p in folder.rglob('*') if p.is_file()}
def timed(f):
    t=time.perf_counter()
    result=f()
    return time.perf_counter()-t,result

def main():
    from probe import load,p,pump,out,make,np,checks
    from GRIM_Backend.reports import workspace as ws
    short=os.getenv('GRIM_FAST_SMOKE')
    n=360 if short else 3600
    a=np.arange(n)*360/n
    files=[make('speed'+str(j),a,0.01+(.5+.3*np.cos(np.deg2rad(a*7+j*65)))**4,
                fs=np.arange(80,104)/10,phase=False) for j in range(4)]
    load(*files)
    for _ in range(1800):
        if p.dataset_list.count()==4:break
        pump(.05)
    assert len(p.selected_dataset_ids())==4
    checks(p.frequency_list,range(24))
    assert p.build_preview(),p.last_error
    pump()
    plan=p.preview_plan
    assert plan.plot_count==24 and len(plan.slides)==4
    assert len(plan.slides[0].plots[0].plot.series[0].x)==n
    print('loaded',n,'x 4 datasets x 24 cuts')
    folder=Path(tempfile.mkdtemp(dir=out))
    def pages():
        canvas=p.preview_canvas
        result=[]
        for fn in [p.build_preview,p.next_slide,p.previous_slide]:
            def show():
                fn()
                canvas.draw()
            seconds,_=timed(show)
            result.append((seconds,bytes(canvas.buffer_rgba())))
        return result
    original=ws.render_plot_png
    @lru_cache(32)
    def asset(spec,width_points,height_points,dpi):
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            file=Path(tmp)/'single.png'
            original(spec,file,width_points=width_points,height_points=height_points,dpi=dpi)
            return file.read_bytes()
    def cached(spec,path,**opts):
        path.write_bytes(asset(spec,**opts))
        return path
    trials=1 if short else 3
    baseline=[pages() for j in range(trials)]
    with patch.object(ws,'render_plot_png',cached):
        cold=pages()
        warm=[pages() for j in range(trials)]
        p.global_line_width_spin.setValue(3.)
        changed=pages()
        p.global_line_width_spin.setValue(1.5)
    def med(rows):return [round(median(x[0] for x in col),4) for col in zip(*rows)]
    print('build, next, previous s',med(baseline),'cold cache',med([cold]),'warm',med(warm),asset.cache_info())
    print('same canvas',all(x[1]==y[1] for run in [cold,*warm] for x,y in zip(baseline[0],run)),
          'new width differs',changed[0][1]!=cold[0][1])
    assert p.build_preview() and plan==p.preview_plan
    serial=r.render_plan_images
    def run(name):
        return timed(lambda:r.export_report_images(plan,folder/name))
    normal=[run('base'+str(i)) for i in range(trials)]
    expected=contents(normal[0][1])
    assert len(expected)==29
    print('serial PNG seconds',[round(t,3) for t,_ in normal])
    print('negative control',next(v for k,v in expected.items() if k.name.startswith('01 '))!=
          next(v for k,v in expected.items() if k.name.startswith('02 ')))
    progress_serial=[]
    def progress_render(*args,**kwargs):
        file=r.render_plot_png(*args,**kwargs)
        progress_serial.append(len(progress_serial)+1)
        return file
    tracked=[]
    for trial in range(trials):
        progress_serial.clear()
        elapsed,path=timed(lambda:r.export_report_images(plan,folder/('tracked'+str(trial)),renderer=progress_render))
        assert progress_serial==list(range(1,25))
        assert contents(path)==expected
        tracked.append(round(elapsed,3))
    print('serial counter times',tracked)
    with concurrent.futures.ProcessPoolExecutor(3,mp_context=multiprocessing.get_context('spawn')) as pool:
        # Isolate the six cold panel renders. Let Qt process events during
        # preparation. This is a scheduling experiment, not production event-loop code.
        from probe import app
        def offload():
            t=time.perf_counter()
            saved=p._build_plan()
            jobs=[(pl.plot,folder/f'preview{i}.png',pl.frame,120,r.PlotRenderStyle())
                  for i,pl in enumerate(saved.slides[0].plots)]
            tasks=[pool.submit(render,job) for job in jobs]
            times=[t]
            while not all(f.done() for f in tasks):
                app.processEvents()
                times.append(time.perf_counter())
                time.sleep(.005)
            result={id(j[0]):f.result() for j,f in zip(jobs,tasks)}
            def reuse(spec,path,**kw):
                shutil.copyfile(result[id(spec)],path)
                return path
            with patch.object(ws,'render_plot_png',reuse):
                p._show_plan(saved,0,deck=False)
                p._show_preview_message()
                p.preview_canvas.draw()
            times.append(time.perf_counter())
            return (times[-1]-t,max(np.diff(times)),bytes(p.preview_canvas.buffer_rgba())==baseline[0][0][1])
        cancel=False
        def parallel(plan,directory,**kw):
            # Use small batches to bound work in flight. No COM in children.
            progress.clear()
            jobs=[(pl.plot,Path(directory)/('job'+str(i)+'-'+str(j)+'.png'),pl.frame,kw['dpi'],kw['style'])
                  for i,s in enumerate(plan.slides) for j,pl in enumerate(s.plots)]
            Path(directory).mkdir(parents=True,exist_ok=True)
            rendered={}
            for start in range(0,len(jobs),3):
                batch=jobs[start:start+3]
                for job,done in zip(batch,pool.map(render,batch)):
                    rendered[id(job[0])]=done
                    progress.append(len(rendered))
                if cancel:raise InterruptedError('canceled after batch')
            def place(spec,path,**opts):
                shutil.copyfile(rendered[id(spec)],path)
                return path
            return serial(plan,directory,**dict(kw,renderer=place))
        progress=[]
        with patch.object(r,'render_plan_images',parallel):
            first=run('cold')
            times=[run('workers'+str(i)) for i in range(trials)]
            print('pool cold s',round(first[0],3),'warm s',[round(t,3) for t,_ in times],
                  'all files identical',all(contents(path)==expected for t,path in [first,*times]),'progress',len(progress))
            cancel=True
            before=set(folder.iterdir())
            try:run('cancel')
            except InterruptedError:print('cancel',len(progress),'assets completed, clean',before==set(folder.iterdir()))
            else:raise AssertionError
        print('offload total s, max event gap s, identical',[offload() for i in range(trials)])
    for dpi in (160,300):
        seconds,path=timed(lambda:r.export_report_images(plan,folder/('dpi'+str(dpi)),dpi=dpi))
        f=next(path.rglob('01 *.png'))
        print('dpi',dpi,Image.open(f).size,sum(x.stat().st_size for x in path.rglob('*.png')),'seconds',round(seconds,3),
              'identical',contents(path)==expected)

if __name__=='__main__':main()
