"""Optional process-local statistical profile, inclusive, sampled every 20 ms."""
import threading,sys,collections,time,csv
from bench import *
def sample(tag):
    tally=collections.Counter()
    last=0
    while not done.wait(.02):
        f=sys._current_frames().get(threading.main_thread().ident)
        stack=set()
        while f:
            code=f.f_code
            stack.add((Path(code.co_filename).name,code.co_name))
            f=f.f_back
        if stack:
            tally.update(stack)
        if time.monotonic()>last+5 or done.is_set():
            last=time.monotonic()
            with open(tag+'.csv','w',newline='') as file:
                w=csv.writer(file)
                w.writerow(['file','function','samples'])
                for pair,count in tally.most_common():w.writerow([*pair,count])
if __name__=='__main__':
    tag,d=sys.argv[1:3]
    done=threading.Event()
    thread=threading.Thread(target=sample,args=(Path(d).name+'_'+tag+'_samples',),daemon=True)
    thread.start()
    try:benchmark(Path(d).resolve(),tag,True)
    finally:done.set()
