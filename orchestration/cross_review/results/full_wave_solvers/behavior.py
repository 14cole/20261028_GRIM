"""behavior.py CODEX_FOLDER MESH.npy GHZ SCRATCH: Codex's solver stopped at each stage, killed, without memory and without disk.

Cancel is asked for at several parts of the time of a whole run; it tells how long it goes on after that and what is left in SCRATCH.
"""
import os, subprocess, sys, time
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
tree, mesh, ghz, scratch, *child = sys.argv[1:]
sys.path.insert(0, tree)
import numpy as np
from fullwave import solve
os.makedirs(scratch, exist_ok=True)
az, el = np.arange(-90., 91.), np.arange(0., 31., 10.)
options = dict(quality="survey", algorithm="axial", share=.01, pack_scratch=True, scratch_dir=scratch, align=False, scratch_gb=40)


def run(z=None, cancel=None, say=None, **more):
    spec = {} if z is None else dict(blocks={"*": dict(plus="air", minus="pec", impedance=[1.4, 65.])})
    o = dict(options, **more)
    if z is not None:
        o.update(algorithm="symmetric"), o.pop("share")
    return solve(np.load(mesh), [float(ghz)], az, el, options=o, cancel=cancel, progress=say, **spec)


if child:
    run()
    sys.exit()
begun = time.time(); run(); whole = time.time() - begun
bare = whole
print(f"whole run {whole:.1f} s, left behind {os.listdir(scratch)}", flush=True)
for z in (None, 1):
    if z:
        begun = time.time(); run(z); whole = time.time() - begun
    for part in (.03, .1, .25, .4, .55, .7, .85, .97):
        begun, asked = time.time(), [None]

        def cancel():
            if time.time() - begun > part * whole:
                asked[0] = asked[0] or time.time()
                return True
            return False
        try:
            run(z, cancel); said = "ended before"
        except InterruptedError as x:
            said = f"stopped ({x})"
        late = time.time() - begun - part * whole
        print(f"{'coated' if z else 'bare'}: cancel at {100 * part:.0f}%: {said}, {late:.2f} s after the wish; left behind {os.listdir(scratch)}", flush=True)
begun = time.time(); run(); print(f"again after the cancels {time.time() - begun:.1f} s", flush=True)
for name, more in (("memory_gb=0.2", dict(memory_gb=.2)), ("scratch_gb=0.01", dict(scratch_gb=.01))):
    try:
        r = run(**more); print(name, "solved", r.diagnostics[0]["alerts"][:2])
    except Exception as x:
        print(f"{name}: {type(x).__name__}: {x}; left behind {os.listdir(scratch)}", flush=True)
for part in (.5, .8):
    p = subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "child"])
    time.sleep(part * bare + 2); p.kill(); p.wait(); time.sleep(.5)
    left = [(n, os.path.getsize(os.path.join(scratch, n))) for n in os.listdir(scratch)]
    print(f"killed at {part:g} of the time of a whole run: left behind {left}", flush=True)
