"""Mechanism without GHOST: free 16,384 tile-sized arrays (81 x 81 complex, 105 kB each, the ring's tile operator) and see
whether the process gives the memory back. Prints RSS (and private bytes where psutil reports them) at each step.
On glibc the freed blocks stay in the heap until malloc_trim(0). Run it on Windows/macOS to see what those allocators do."""
import ctypes, gc, os, sys
import numpy as np
try:
    import psutil
    def mem():
        i = psutil.Process().memory_info(); return i.rss, getattr(i, "private", None)
except ImportError:
    def mem(): return int(open("/proc/self/statm").read().split()[1]) * 4096, None
def show(label):
    rss, private = mem(); print("%-34s rss %7.1f MiB%s" % (label, rss / 2**20, "" if private is None else "  private %7.1f MiB" % (private / 2**20)))
show("start")
tiles = {(i, j): (np.ones((81, 81), complex),) for i in range(128) for j in range(128)}
show("16,384 tiles resident (1.72 GB)")
tiles.clear(); del tiles; gc.collect()
show("after release and gc.collect()")
try:
    trim = ctypes.CDLL(None).malloc_trim; trim.argtypes = [ctypes.c_size_t]; trim.restype = ctypes.c_int
    print("malloc_trim(0) returned", trim(0)); show("after malloc_trim(0)")
except (AttributeError, OSError, TypeError) as exc:
    print("no malloc_trim on this platform:", type(exc).__name__, "(" + sys.platform + ")")
