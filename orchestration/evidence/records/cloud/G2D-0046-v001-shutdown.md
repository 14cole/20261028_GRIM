# G2D-0046 · Frequency worker shutdown

[Windows incident](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) · [Raw Linux observations](G2D-0046-v001-observations.csv) · [Assignment](../../../assignments/G2D-0046-v001.json)

**Hold PR 79 and the incomplete Windows sweep.** In a controlled Linux experiment the parent received the two results but could not finish normal executor shutdown until a helper consumed late progress traffic. Delivery of progress can block delivery of the complete answer. This test demonstrates the mechanism under controlled timing. It does not identify the exact Windows handle or measure a field failure rate.

## What is known

- Windows G2D-0006 reports five matching stack samples at normal shutdown and a 3,600 s watchdog expiry. The harness contained the run and reported all identified processes exited. No result exists for adaptive automatic B3. Keep the seven delivered checkpoints, two complete pairs and unmatched A3. Do not score or replace B3.
- The [main](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/execution/frequency_sweep.py#L405-L561) and [PR](https://github.com/14cole/20261028_GRIM/blob/8c343ea738e8a641ecd64e946611808c2e3b58e6/tools/GHOST/ghost_backend/execution/frequency_sweep.py#L448-L604) implementations match across worker initialization and compute, close, and the pool loop from progress callback lookup through cleanup. Only the PR arm hung on Windows. These observations cannot attribute the defect to the new scheduling preference.
- In the shared implementation each worker can put progress into a bounded multiprocessing queue even when there is no external progress callback. A successful put_nowait means the record entered the queue, not that the feeder flushed it. A nonblocking read can see an empty pipe while records are buffered. The parent checks futures and drains what is visible, then waits for worker exit. A worker waiting for its feeder can need a parent read to make space. The executor result channel is separate.
- The lead verified 33 Windows evidence checksums and recomputed the primary signed medians from A and B solver times. There were 21 complete configurations, one partial and 26 held. All 30 changed-plan pairs out of 63 completed pairs were faster. Four-shape medians over three pairs per configuration were −45.10% short and −46.75% original at four requested threads. Corresponding cold-process medians were −41.69% and −45.17%. Private commit medians rose 15.21% and 14.79%. The accuracy summaries cover 127,072 audited columns and 508,288 fields. Maxima were 1.45e−14 physical, 1.75e−13 equilibrated and 4.36e−11 channel-peak field error. This is a check of reported rows, not a new native benchmark. One timeout exceeded the sum of all 126 complete timed process durations.
- Preserve all held configurations. Six one-thread, six two-thread, seven automatic and seven cap probes remain unmeasured. Keep the native refusal, mixed workloads and related desktop studies out of the restart until separately admitted.

## Controlled test

Unmodified main exported in scratch, Linux x86-64, CPython 3.13.5. Thirty-six fresh interpreters, three repeats of each setup. Two spawned workers solved an asymmetric notched PEC at 0.35 and 0.53 GHz, P1, global mesh, 361 angles, VV and HH. The solver, result channel, admission, numerical gates and executor close routine were unchanged. The in-process harness delayed worker progress writes until entry into successful cleanup. The controlled small pipes use only a per-pipe Linux test setting. Delay uses the solver's own progress messages. Burst additionally injects up to 112 records per worker with 1 KiB of padding. The callback counts parent progress events. A separate rescue reader starts immediately or after a specified delay. All runs have a finite watchdog. Delays are imposed test conditions.

| Pipe KiB | Traffic | External callback | Rescue after s | Median close s | Runs requiring a delayed reader |
|---:|---|---|---:|---:|---:|
| 64 | Normal | No | 1 | 0.069 | 0/3 |
| 64 | Delayed | No | 1 | 0.068 | 0/3 |
| 64 | Delayed burst | No | 1 | 1.072 | 3/3 |
| 64 | Delayed burst | No | 2 | 2.091 | 3/3 |
| 64 | Delayed burst | Yes | 1 | 1.090 | 3/3 |
| 64 | Delayed burst | Yes | 0 | 0.081 | Immediate drain |
| 64 | Progress suppressed | No | 1 | 0.064 | 0/3 |
| 8 | Normal | No | 1 | 0.079 | 0/3 |
| 8 | Delayed | No | 1 | 1.089 | 3/3 |
| 8 | Delayed | Yes | 1 | 1.100 | 3/3 |
| 8 | Delayed | Yes | 0 | 0.077 | Immediate drain |
| 4 | Delayed | No | 1 | 1.075 | 3/3 |

In all 18 delayed-rescue pressure cases the progress queue held 256 records and had no readable bytes at close entry. The pipe was readable when the rescue delay elapsed. Reading progress released the path. Without delaying the feeder, normal controls finished without rescue. A delayed feeder alone on the larger pipe was insufficient. All 36 requests returned the same 1,444 complex fields in the same order, passed quality checks and left no active child in the harness. These are parity checks on one input. No claim about physical convergence, natural frequency of hangs, native Windows or speedup.

## Decision and review questions

1. Keep the scheduler and shutdown changes separate. Challenge this diagnosis independently, including cases where callbacks are enabled, a consumer is slow, a worker dies or an exception occurs during partial delivery. Do not rerun the desktop incident.
2. Evaluate suppressing unused worker progress and a bounded, lossy latest-value channel for visible progress. Keep reliable results, recovery writes and cancellation independent. One final nonblocking poll is insufficient. Discarding buffered queue writes can split frames or strand locks. The rescue thread is diagnostic only.
3. Before a restart require a separately pinned candidate and tests of normal completion, delayed publication, abrupt worker loss, exception propagation, cancellation, callback failure, bounded exit, no orphan threads/processes, no duplicate or missing samples, checkpoint recovery and Windows shutdown under a watchdog. Exercise two-dimensional, bistatic and shared BoR callers where applicable. Preserve numerical thresholds and memory protections.
4. Keep the separate 8 GHz fit investigation and the skew dielectric error independent of this reliability issue. No merge or threshold change.

## Reproduction notes

Read and inspect first. This is a source listing for an isolated Linux review. It is not a task queue command. The harness uses CPython-private queue internals and is unsuitable for production. Use a fresh interpreter and a separate outer timeout for each cell. Put an exported [main tools/GHOST](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST), the [portfolio directory](https://github.com/14cole/20261028_GRIM/tree/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio) and an importable module containing the listing on the Python search path. Use a writable disposable export. Set GHOST_SCRATCH to its tools/GHOST directory, GHOST_2D_MIRROR_LU to 0, and OMP, OpenBLAS and MKL thread limits to one. Run the module's run function from a separate entry point. Use the CSV mode, callback boolean and drain seconds. For the host-default 65536 byte pipe omit pipe_size. The small-pipe variant adds just the optional capacity argument and the private-pipe setter. A separate setup check verified that rescue worked before collecting the matrix. A failed export path in initial setup stopped at import before any solve.

```python
"""Linux CPython 3.13 lifecycle probe. Import as a module, one process per run."""
import hashlib, json, os, queue, sys, threading, time, fcntl
from functools import partial
from pathlib import Path
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options
from ghost_backend.twod import solver
from shapes import geometry
import numpy as np

def init(stop,messages,*,event,mode):
    fs._initialize(stop,messages)
    if mode=='normal':
        return
    # The object is local to the spawned process. Never change executor pipes.
    put=messages.put_nowait
    send=messages._send_bytes
    def delay(payload):
        if not event.wait(20):
            raise RuntimeError('harness barrier expired')
        send(payload)
    messages._send_bytes=delay
    def burst(record):
        messages.put_nowait=put
        for i in range(112):
            put((*record[:3],str(i)+':'+('P'*1024)))
        put(record)
    if mode=='skip':
        messages.put_nowait=lambda record: None
    elif mode=='burst':
        messages.put_nowait=burst

def run(mode,callback,drain,pipe_size=0):
    ctx=fs.mp.get_context('spawn')
    gate=ctx.Event()
    telemetry={}
    delivered=[]
    done=threading.Event()
    stats=dict(mode=mode,callback=callback,drain=drain)
    pool=fs.ProcessPoolExecutor
    close=fs._close
    def install(**kw):
        messages=kw['initargs'][1]
        telemetry['queue']=messages
        if pipe_size:
            fcntl.fcntl(messages._writer.fileno(),fcntl.F_SETPIPE_SZ,pipe_size)
        stats['pipe']=fcntl.fcntl(messages._writer.fileno(),fcntl.F_GETPIPE_SZ)
        stats['capacity']=messages._maxsize
        kw['initializer']=partial(init,event=gate,mode=mode)
        return pool(**kw)
    def finish(executor,stop,failed):
        messages=telemetry['queue']
        stats.update(failed=failed,ready=messages.qsize(),visible=messages._reader.poll())
        def rescue():
            if done.wait(drain):
                return
            stats.update(pending=messages.qsize(),readable=messages._reader.poll())
            while not done.is_set():
                try:
                    messages.get(timeout=.01)
                    stats['rescued']+=1
                except queue.Empty:
                    pass
        stats['rescued']=0
        helper=threading.Thread(target=rescue,daemon=True)
        start=time.perf_counter()
        helper.start()
        gate.set()
        try:
            close(executor,stop,failed)
        finally:
            stats['shutdown']=time.perf_counter()-start
            done.set()
            helper.join(1)
            assert not helper.is_alive()
    fs.ProcessPoolExecutor=install
    fs._close=finish
    g,folder,units=geometry(Path(os.environ['GHOST_SCRATCH']),'notch')
    for s in g['segments']:
        s['properties'][1]='12'
    fr=[.35,.53]
    args=dict(geometry_snapshot=g,material_base_dir=folder,geometry_units=units,
              elevations_deg=list(range(361)),frequencies_ghz=fr,
              compute_condition_number=True,strict_quality_gate=True)
    if callback:
        args['progress_callback']=lambda i,n,m:delivered.append((i,n))
    opts=dict(automatic_options(3.),mesh_strategy='global',basis_order=1,
              assembly_threads=1,blas_threads=1)
    data=fs.compute_parallel(solver.solve_monostatic_rcs_2d,args,None,None,
                             opts,'double',False,2,3.)
    assert data and data['completed']==fr and not data['pending']
    assert not stats['failed'] and data['details']['maximum_active_workers']==2
    if callback:
        assert delivered[-1]==(2000,2000)
    rows=[]
    for f in fr:
        value=data['unsaved'][f]
        assert value['metadata']['quality_gate']['passed']
        samples=value['samples']
        assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in samples]==[
            (f,i,p) for i in range(361) for p in ('VV','HH')]
        rows.extend(complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in samples)
    assert np.isfinite(rows).all()
    stats.update(fields=hashlib.sha256(np.asarray(rows,'<c16').tobytes()).hexdigest(),
                 n=len(rows),reports=len(delivered),live=len(ctx.active_children()))
    print(json.dumps(stats),flush=True)
```
