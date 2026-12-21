"""Stand-alone model of the frequency-pool lifecycle (no GHOST code, no solver). Research only.
One run per process:  model.py PIPE_BYTES BURST TEXT_BYTES STRATEGY EVENT [WATCHDOG_S]
The parent mirrors the shape of compute_parallel: a spawn-context Queue(maxsize=256) handed to ProcessPoolExecutor workers through an
initializer, workers call put_nowait and ignore queue.Full, the parent waits 50 ms at a time, takes results, then drains with get_nowait
until Empty, and finally shuts the executor down.  Nothing is delayed artificially; the only test setting is the pipe capacity
(8192 bytes is what CPython gives a multiprocessing pipe on Windows; Linux defaults to 65536).
STRATEGY  stock      one final nonblocking drain, then shutdown(wait=True)                    (the shipped order)
          suppress   workers are given no queue at all                                        (no consumer wants progress)
          drain      shutdown(wait=False), keep draining until every worker has exited, bounded, then terminate stragglers
          reader     a parent thread reads the queue for the life of the pool and stops after shutdown returns
          canceljoin workers call cancel_join_thread() on the queue                           (documented, lossy)
EVENT     ok | raise (one task raises) | die (one worker exits abruptly mid-task) | slowparent (parent sleeps 0.5 s per result)
A watchdog thread starts reading the queue after WATCHDOG_S so a stalled run still ends; such a run is reported as stalled."""
import sys, os, json, time, queue, threading, fcntl, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from concurrent.futures.process import BrokenProcessPool
Q = None
def init(q, cancel):
    global Q; Q = q
    if q is not None and cancel: q.cancel_join_thread()
def work(i, burst, text, event):
    sent = 0
    for j in range(burst):
        if Q is None: break
        try: Q.put_nowait((float(i), j+1, burst, 'x'*text)); sent += 1
        except queue.Full: pass
        if event == 'die' and i == 0 and j == burst//2: os._exit(3)
    if event == 'raise' and i == 0: raise MemoryError('synthetic')
    return i, sent, [float(i)]*2000
def main():
    pipe, burst, text, strategy, event = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]; dog = float(sys.argv[6]) if len(sys.argv) > 6 else 3.
    ctx = mp.get_context('spawn'); q = ctx.Queue(maxsize=256)
    if pipe: fcntl.fcntl(q._writer.fileno(), fcntl.F_SETPIPE_SZ, pipe)
    st = dict(pipe=fcntl.fcntl(q._writer.fileno(), fcntl.F_GETPIPE_SZ), burst=burst, text=text, strategy=strategy, event=event, read=0, rescued=0, stalled=False, errors=[])
    ex = ProcessPoolExecutor(max_workers=2, mp_context=ctx, initializer=init, initargs=(None if strategy == 'suppress' else q, strategy == 'canceljoin'))
    stop_reader = threading.Event(); lock = threading.Lock()
    def drain_visible():
        while True:
            try: q.get_nowait()
            except queue.Empty: return
            with lock: st['read'] += 1
    def background():
        while not stop_reader.is_set():
            try: q.get(timeout=.02)
            except queue.Empty: continue
            with lock: st['read'] += 1
    reader = threading.Thread(target=background, daemon=True)
    if strategy == 'reader': reader.start()
    futures = {ex.submit(work, i, burst, text, event): i for i in range(4)}; results, sent = {}, 0
    while futures:
        done, _ = wait(futures, timeout=.05, return_when=FIRST_COMPLETED)
        for f in done:
            i = futures.pop(f)
            try: r = f.result(); results[r[0]] = len(r[2]); sent += r[1]
            except BrokenProcessPool: st['errors'].append('BrokenProcessPool')
            except MemoryError: st['errors'].append('MemoryError')
            if event == 'slowparent': time.sleep(.5)
        if strategy != 'reader': drain_visible()
    procs = list((getattr(ex, '_processes', None) or {}).values())
    finished = threading.Event()
    def watchdog():
        if finished.wait(dog): return
        st['stalled'] = True; st['backlog_at_watchdog'] = q.qsize(); st['alive_at_watchdog'] = sum(p.is_alive() for p in procs)
        while not finished.is_set():
            try: q.get(timeout=.02); st['rescued'] += 1
            except queue.Empty: pass
    threading.Thread(target=watchdog, daemon=True).start()
    st['backlog_at_close'] = q.qsize(); st['visible_at_close'] = bool(q._reader.poll()); t = time.perf_counter()
    if strategy == 'drain':
        ex.shutdown(wait=False); deadline = time.monotonic()+10.
        while any(p.is_alive() for p in procs) and time.monotonic() < deadline:
            drain_visible(); time.sleep(.005)
        for p in procs:
            if p.is_alive(): p.terminate(); st['errors'].append('terminated')
        ex.shutdown(wait=True); drain_visible()
    else:
        ex.shutdown(wait=True)
    st['close_s'] = time.perf_counter()-t; finished.set(); stop_reader.set()
    if strategy == 'reader': reader.join(1)
    q.close(); q.join_thread()
    st.update(results=len(results), complete=sorted(results) == [0, 1, 2, 3], sent=sent, live=len(mp.active_children()), exitcodes=[p.exitcode for p in procs])
    print(json.dumps(st), flush=True)
if __name__ == '__main__': main()
