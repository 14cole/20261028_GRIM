"""B7 load. One frequency, polarization, elevation. Real preview rendering, synthetic grids.
Predictions: 8x36k samples, 100 one-slide sections, 200 rebuilds. After warmup, no
continuing growth in open files/temp files with repeated rebuilds. RSS may plateau.
Timer gaps and synchronous durations both include system load. Controls create one
extra file and descriptor, then block events briefly."""
from lab import *
import psutil,gc,statistics,resource
proc=psutil.Process()
folder=Path(p._preview_temp.name)
def sample():
    return (round(proc.memory_info().rss/2**20,1),proc.num_fds(),len(proc.open_files()),
            len(list(folder.glob("*"))),sum(f.stat().st_size for f in folder.glob("*")),
            round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))
def report(phase):
    print(phase,*sample(),flush=True)
ticks=[]
timer=QTimer()
timer.timeout.connect(lambda:ticks.append(time.perf_counter()))
timer.start(5)
before=sample()
with (folder/"probe").open("w") as f:
    assert all(a>b for a,b in zip(sample()[1:4],before[1:4]))
(folder/"probe").unlink()
for _ in range(2):
    time.sleep(.01)
    app.processEvents()
time.sleep(.15)
app.processEvents()
assert ticks[-1]-ticks[-2]>.14
print("phase RSS-MiB descriptors files preview-files preview-bytes peak-MiB")
report("baseline")
def measure(phase,n,fn):
    times=[]
    ticks.clear()
    ticks.append(time.perf_counter())
    for i in range(n):
        t=time.perf_counter()
        fn(i)
        times.append(time.perf_counter()-t)
        app.processEvents()
        if (i+1) in (1,10,25,50,75,100,150,200):report(phase+str(i+1))
    ticks.append(time.perf_counter())
    print(phase,"call median, max, timer max (s)",*(round(x,3) for x in (
        statistics.median(times),max(times),max(np.diff(ticks)))),flush=True)
grids=[(str(i),f"case{i}",grid(36000,offset=i)) for i in range(8)]
measure("catalog",1,lambda _:p.set_dataset_catalog(grids))
assert len(p.selected_dataset_ids())==8
measure("rebuild",200,lambda _:preview())
def section(i):
    p.deck_title_edit.setText(f"section {i}")
    add()
measure("add",100,section)
assert len(p._preview_plan.slides)==100
measure("page",99,lambda _:p.previous_slide())
assert p._current_slide_index==0
measure("pageForward",99,lambda _:p.next_slide())
gc.collect()
report("collected")
p.dispose()
report("disposed")
