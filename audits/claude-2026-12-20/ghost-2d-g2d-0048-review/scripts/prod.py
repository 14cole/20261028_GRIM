"""Run the unmodified product sweep with a chosen progress-pipe size.

prod.py EXPORT PIPE_BYTES MODE CLOSE [HOLD_S]

MODE   nocb | cb | slowcb (listener sleeps 0.25 s) | cbraise | cancel | holdparent | kill (one worker killed after 3 s)
CLOSE  stock | drain | nullq
PIPE_BYTES 0 leaves the operating-system default (64 KiB on Linux).

Only test instrumentation is patched, in this process. The progress queue is
identified by its capacity (256). A watchdog rescues a stalled shutdown by
reading the progress pipe, so the run always ends and the original outcome
(result or error) is preserved and reported.
"""
import sys, os, time, json, threading, fcntl, hashlib, queue as stdq
G, PIPE, MODE, CLOSE = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
HOLD = float(sys.argv[5]) if len(sys.argv) > 5 else 0.
sys.path.insert(0, G)
sys.path.insert(0, os.path.join(G, 'scripts'))
import multiprocessing.queues as mq
from multiprocessing.reduction import ForkingPickler
import numpy as np

S = dict(q=None, got=0, bytes=0, biggest=0, t_in=None, t_out=None, stalled=False, rescued=0,
         late=0, alive_at_close=None, cb=0)
_init = mq.Queue.__init__


def init(self, maxsize=0, *, ctx):
    _init(self, maxsize, ctx=ctx)
    if maxsize == 256:
        S['q'] = self
        if PIPE:
            fcntl.fcntl(self._writer.fileno(), 1031, PIPE)
        S['pipe'] = fcntl.fcntl(self._writer.fileno(), 1032)
        plain = self.get_nowait

        def counted():
            item = plain()
            n = len(ForkingPickler.dumps(item)) + 4
            S['got'] += 1
            S['bytes'] += n
            S['biggest'] = max(S['biggest'], n)
            return item
        self.get_nowait = counted


mq.Queue.__init__ = init
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from benchmark_twod_asymmetric import geometry

stock_close = fs._close
closed = threading.Event()


def watchdog():
    if closed.wait(8.):
        return
    S['stalled'] = True
    while not closed.is_set():
        if S['q'] is None:
            time.sleep(.1)
            continue
        try:
            S['q'].get(timeout=.1)
            S['rescued'] += 1
        except stdq.Empty:
            pass


def drain_close(executor, stop, failed):
    """Candidate order: keep reading progress until every worker has left."""
    if failed:
        return stock_close(executor, stop, failed)
    processes = list((getattr(executor, '_processes', None) or {}).values())
    executor.shutdown(wait=False)
    deadline = time.monotonic() + 10.
    while any(p.is_alive() for p in processes) and time.monotonic() < deadline:
        try:
            S['q'].get(timeout=.02)
            S['late'] += 1
        except stdq.Empty:
            pass
    for p in processes:
        if p.is_alive():
            p.terminate()
            S['terminated'] = S.get('terminated', 0) + 1
    executor.shutdown(wait=True)


def close(executor, stop, failed):
    S['t_in'] = time.monotonic()
    S['failed'] = failed
    S['alive_at_close'] = sum(p.is_alive() for p in (getattr(executor, '_processes', None) or {}).values())
    threading.Thread(target=watchdog, daemon=True).start()
    try:
        (drain_close if CLOSE == 'drain' else stock_close)(executor, stop, failed)
    finally:
        S['t_out'] = time.monotonic()
        closed.set()


fs._close = close
if CLOSE == 'nullq':
    # Candidate: a worker with no listener gets no queue at all.
    from nullsink import Null
    stock_executor = fs.ProcessPoolExecutor

    def executor(*a, **k):
        stop, messages = k['initargs']
        k['initargs'] = (stop, Null())
        return stock_executor(*a, **k)
    fs.ProcessPoolExecutor = executor


def main():
    scene, directory, _, units = geometry('rotated80')
    for seg in scene['segments']:
        seg['properties'][1] = '94'
    freqs = [.70, 1.00, 1.25, 1.45, 1.65]
    request = dict(geometry_snapshot=scene, material_base_dir=directory, geometry_units=units,
                   frequencies_ghz=freqs, elevations_deg=list(range(361)), compute_condition_number=True,
                   strict_quality_gate=True)
    abort = threading.Event()
    if MODE in ('cb', 'cbraise', 'cancel', 'slowcb', 'killcb'):
        def progress(done, total, message):
            S['cb'] += 1
            S['back'] = S.get('back', 0) + (done < S.get('last', (0, 0))[0])
            S['over'] = S.get('over', 0) + (done > total or done < 0)
            S['early_full'] = S.get('early_full', 0) + (done >= total and len(rows) < 5)
            if MODE == 'slowcb':
                time.sleep(.25)
            S['last'] = (int(done), int(total))
            if MODE == 'cbraise' and done >= .6*total:
                raise RuntimeError('listener failed')
        request['progress_callback'] = progress
    if MODE == 'cancel':
        request['abort_event'] = abort
    if MODE in ('kill', 'killcb'):
        def kill():
            import multiprocessing as mp, signal
            time.sleep(3.)
            kids = [c for c in mp.active_children() if 'Process' in type(c).__name__ and c.pid]
            if kids:
                os.kill(kids[0].pid, signal.SIGKILL)
                S['killed'] = len(kids)
        threading.Thread(target=kill, daemon=True).start()
    rows = {}

    def complete(f, result):
        rows[f] = result['metadata']['dense_largest_system']
        if MODE == 'cancel' and len(rows) == 3:
            abort.set()
        if MODE == 'holdparent':
            time.sleep(HOLD)
    opts = dict(automatic_options(3.2), mesh_strategy='adaptive', assembly_threads='auto', blas_threads='auto',
                factorization='automatic')
    out = dict(pin=os.path.basename(G), pipe=PIPE, mode=MODE, close=CLOSE, hold=HOLD)
    start = time.monotonic()
    try:
        with compact_samples(), execution_scope(opts, limit_blas=True, assembly_threads=None):
            result = run_fresh(solver.solve_monostatic_rcs_2d, request, opts, 'double', False,
                               frequency_workers=2, on_frequency_complete=complete)
        samples = result['samples']
        fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples], dtype='<c16')
        plan = result['metadata']['frequency_execution']
        if os.environ.get('SAVE'):
            np.save(os.environ['SAVE'], fields)
        out.update(outcome='result', samples=len(samples), finite=bool(np.isfinite(fields).all()),
                   digest=hashlib.sha256(fields.tobytes()).hexdigest()[:16], mode_used=plan.get('mode'),
                   active=plan.get('maximum_active_workers'), reserved=repr(plan.get('peak_reserved_gib')), lost=plan.get('units_lost_to_worker_failure'))
    except BaseException as exc:
        out.update(outcome=type(exc).__name__, text=str(exc)[:80])
    out.update(seconds=round(time.monotonic()-start, 2), units=len(rows), received=S['got'], received_bytes=S['bytes'],
               biggest=S['biggest'], pipe_actual=S.get('pipe'), stalled=S['stalled'], rescued=S['rescued'],
               late=S['late'], queue_seen=S['q'] is not None, back=S.get('back'), over=S.get('over'), early_full=S.get('early_full'), killed=S.get('killed', 0), terminated=S.get('terminated', 0), failed_flag=S.get('failed'),
               alive_at_close=S['alive_at_close'], callbacks=S['cb'], last=S.get('last'),
               close_seconds=None if S['t_in'] is None or S['t_out'] is None else round(S['t_out']-S['t_in'], 3))
    import multiprocessing as mp
    time.sleep(.3)
    out['children_left'] = len(mp.active_children())
    print(json.dumps(out), flush=True)


if __name__ == '__main__':
    main()
