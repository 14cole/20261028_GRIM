"""Fresh process with blocks below the usual glibc mmap threshold. Retained tiles stay reachable."""
import ctypes, gc, json, os, platform, sys, sysconfig, time, weakref
import numpy as np
lib=ctypes.CDLL(None)
trim=getattr(lib,'malloc_trim',None)
if trim: trim.argtypes=[ctypes.c_size_t];trim.restype=ctypes.c_int
def snap():
   s={}
   with open('/proc/self/smaps_rollup') as f:
       for ln in f:
           k,_,v=ln.partition(':')
           if k in ('Rss','Private_Clean','Private_Dirty','Anonymous'): s[k+'_KiB']=int(v.split()[0])
   return s
def timed(f):
   t=time.perf_counter();ret=f(); return [ret,round(1000*(time.perf_counter()-t),4)]
report={'os':platform.platform(),'libc':platform.libc_ver(),'preload':os.environ.get('LD_PRELOAD'),'jemalloc_configuration':os.environ.get('MALLOC_CONF'),'kind':sys.argv[1], 'events':{}}
e=report['events']
whole=[np.ones((81,81),complex) for _ in range(1024)]; e['allocated']=snap()
idx={'none': [],'prefix':range(128),'interleaved':range(0,1024,8)}[sys.argv[1]]
keep=[whole[i] for i in idx]; payload=sum(a.nbytes for a in keep)
del whole
e['after_del']=snap()
if sys.argv[2]=='gc':
   report['gc']=timed(gc.collect)
   e['after_gc']=snap()
if trim: report['malloc_trim']=timed(lambda:trim(0))
e['after_trim']=snap()
report.update(allocated_bytes=1024*81*81*16,live_payload=payload,retained_arrays=len(keep),live_verified=all(np.all(a==1) for a in keep))
print(json.dumps(report))
