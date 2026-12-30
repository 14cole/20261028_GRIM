"""Replace active jobs, read the actual replacement residual and source name."""
from soak import *

rng = np.random.default_rng(47+scale)
t0 = time.monotonic()
print('step,kind,queued,scene,look,err_db,correct_name,rss_MiB',flush=True)
for k in range(int(sys.argv[1])):
    i = int(rng.integers(3))
    h = int(rng.integers(len(a)))
    select((i+1)%3,0)
    w.list_freq.selectAll()
    w.btn_frequency.click()
    queued = int(not idle())
    if k%2:
        w.plot_control_tabs.setCurrentIndex(1)
        app.processEvents()
        w.plot_control_tabs.setCurrentIndex(0)
    select(i,1)
    w.list_freq.selectAll()
    w.list_az.clearSelection()
    w.list_az.item(h).setSelected(True)
    w.btn_frequency.click()
    wait(idle)
    lines = list(w.plot_ax.lines)
    correct = len(lines)==1 and lines[0].get_label().startswith(f'scene{i} ')
    err = 999.
    if len(lines)==1:
        x,y = lines[0].get_data()
        if len(x)==len(f) and np.allclose(x,f):
            err = np.max(abs(y-20*np.log10(amp(i)[h])))
    print(f'{k},{k%2},{queued},{i},{h},{err:.8g},{int(correct)},{psutil.Process().memory_info().rss/2**20:.2f}',flush=True)
QThreadPool.globalInstance().waitForDone(10000)
