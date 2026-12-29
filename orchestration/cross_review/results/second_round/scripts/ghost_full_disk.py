"""Is a frequency that a sweep has saved still there after a second save on a really full drive, while another program keeps filling it?  ghost_full_disk.py x FOLDER_ON_A_TINY_DRIVE SECONDS"""
from ghost_kit import *
import sys, subprocess, pathlib, shutil
from ghost_backend.twod import checkpoints as c, solver as s
folder = pathlib.Path(sys.argv[2]); lam = C0 / 1e9; box = np.array([(-.1, -.1), (-.1, .1), (.1, .1), (.1, -.1), (-.1, -.1)]) * lam
result = s.solve_monostatic_rcs_2d(snapshot([('2 -10 0 0 0', box, False)]), [1.], [0., 30.], geometry_units='meters')
store = c.FrequencyCheckpoints(folder / 'kept', 'identity', False, create=True); store.save(1., result); assert store.load(1.) is not None
size = shutil.disk_usage(folder); print('drive', size.total // 1024, 'kB, free after the first save', size.free // 1024, 'kB', flush=True)
FILLER = """import os, sys, time, random
path = sys.argv[1]; f = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_APPEND); block = bytes(4096); size = 0
while True:
    try: size += os.write(f, block)
    except OSError:
        if random.random() < .02: size = max(0, size - 4096 * random.randint(1, 12)); os.ftruncate(f, size)
"""
def fill(): return subprocess.Popen([sys.executable, '-c', FILLER, str(folder / 'other')])
other = fill(); time.sleep(.3); end = time.time() + float(sys.argv[3]); done = failed = lost = 0
while time.time() < end:
    try: store.save(1., result); done += 1
    except OSError as e: failed += 1; assert e.errno == 28, e
    if store.load(1.) is None:
        lost += 1; other.kill(); other.wait(); (folder / 'other').unlink(); store.save(1., result); other = fill(); time.sleep(.2)
other.kill(); other.wait()
print(f'saves that worked {done}, refused by the full drive {failed}, saved frequency lost {lost} times')
