"""Run d633b9e's numerical entry unmodified, letting only the research instrumentation vary."""
import os, runpy, sys, time, json
from pathlib import Path

folder = Path(__file__).resolve().parent
controller = Path(os.environ.get('CLAUDE_SPARSE', folder.parent/'claude/audits/claude-2026-12-01/sparse-assembly')).resolve()
mode, counters, out = sys.argv[1:]
assert mode in ('shipping', 'nested') and counters in ('on', 'off')
sys.path.insert(0, str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
sys.path.insert(0, str(controller))
import nested
timed_helpers = {}
if counters=='on':
    def time_helper(name):
        original = getattr(nested,name)
        times = timed_helpers[name] = []
        def wrapped(*args,**kwargs):
            start = time.thread_time()
            out = original(*args,**kwargs)
            times.append(time.thread_time()-start)
            return out
        setattr(nested,name,wrapped)
    # Time each exclusive counter/helper call. All numerical assembly remains in Claude's code.
    for name in ('_incidence','_panels'):
        time_helper(name)
if counters=='off':
    def install(method):
        if method=='shipping':
            return
        # Coupling, validation and all fallback decisions reference this dict.
        # Disable diagnostic phase times, the per-fetch proxy and the incidence precompute.
        def begin(oracle, targets, method):
            nested.RECORDS.append({'mode': method, 'unknowns': targets[0].n, 'phases': {}})
        nested._begin = begin
        nested._phase = lambda phase: None
        nested._end = lambda targets: None
        nested.hm._assemble = nested._assemble_nested
    nested.install = install

sys.argv=[str(controller/'job.py'),mode,'mixed','12','40','fixed','1',out]
runpy.run_path(sys.argv[0], run_name='__main__')
if counters=='on':
    Path(out+'.helpers.json').write_text(json.dumps({k:{'cpu_s':sum(v),'calls':len(v)} for k,v in timed_helpers.items()},indent=2)+'\n')
