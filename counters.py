"""Process high-water marks, in MiB. Never impute missing platform metrics."""
import sys

def memory():
    if sys.platform=='win32':
        import ctypes as c
        from ctypes import wintypes as t
        class Counts(c.Structure):
            _fields_=[('cb',t.DWORD),('faults',t.DWORD)]+[(k,c.c_size_t) for k in (
                 'peak','current','pagedPeak','paged','nonPagedPeak','nonPaged','commit','maxCommit','private')]
        v=Counts()
        v.cb=c.sizeof(v)
        proc=c.WinDLL('kernel32',use_last_error=True).GetCurrentProcess
        proc.restype=t.HANDLE
        get=c.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
        get.argtypes=(t.HANDLE,c.POINTER(Counts),t.DWORD)
        get.restype=t.BOOL
        if not get(proc(),c.byref(v),v.cb):raise c.WinError(c.get_last_error())
        if v.peak<=0 or v.maxCommit<=0:raise RuntimeError('no peak counters')
        return v.peak/2**20,v.maxCommit/2**20
    if sys.platform.startswith('linux'):
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,None
    raise RuntimeError('Linux or native Windows required')
