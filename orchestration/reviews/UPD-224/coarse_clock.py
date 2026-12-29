"""coarse_clock.py CHECKOUT TICK_MS [fixed]: test_changed_setup.py with file times as on Windows (written time in ticks, creation time that stays); `fixed`: a file written less than 2 s ago is always read"""
import sys, os, time, types, unittest
sys.path[:0]=[sys.argv[1]+'/tools/FREDDY', sys.argv[1]+'/tools/FREDDY/tests']; os.chdir(sys.argv[1]+'/tools/FREDDY')
import ibc.analysis_workflow as aw
tick=int(float(sys.argv[2])*1e6); real=os.stat
def stat(path): s=real(path); return types.SimpleNamespace(st_mtime_ns=s.st_mtime_ns//tick*tick, st_ctime_ns=0, st_size=s.st_size)
aw.os=types.SimpleNamespace(**{**vars(os),'stat':stat})
if 'fixed' in sys.argv:
    def contents(path):
        try:
            state=stat(path)
            if time.time_ns()-state.st_mtime_ns<2_000_000_000: return aw.file_digest(path)
            return aw._digest_since(str(path), state.st_mtime_ns, state.st_ctime_ns, state.st_size)
        except OSError: return str(path)
    aw._file_contents=contents
import test_changed_setup as t
r=unittest.TextTestRunner(verbosity=0,stream=open(os.devnull,'w')).run(unittest.defaultTestLoader.loadTestsFromModule(t)); print('tick',sys.argv[2],'ms','with the change' if 'fixed' in sys.argv else 'as submitted',':',r.testsRun,'tests,',len(r.failures),'failures,',len(r.errors),'errors',sorted({str(f[0]).split(' ')[0] for f in r.failures}))
os._exit(0)
