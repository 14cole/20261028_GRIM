"""The tests of the FMM again and again, as every operator is checked on rows that are drawn afresh: does one of them depend on the draw?

    again.py CHECKOUT [MINUTES [seal]]

seal: with the tried remedy, see README.md: the seal is looked at before the hierarchical matrix takes over.
Four processes repeat the classes of tests/test_twod_fmm.py until the time is up, 30 minutes as a rule. Every failure is printed with its count.
"""
import collections
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(sys.argv[1]).resolve() / 'tools/GHOST'
minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 30.
if 'seal' in sys.argv[3:]:
    path = root / 'ghost_backend/fmm/factor.py'
    text = path.read_bytes()
    end = b'\r\n' if b'\r\n' in text else b'\n'
    old = b'        # Outside the handler, so that the error no longer holds what the solve used.' + end + b'        self._hand_over(reason)'
    assert text.count(old) == 1
    path.write_bytes(text.replace(old, b"        # Damaged data stops the sweep, also when it was the solution that showed it." + end +
                                  b"        self.a.seal.verify('before another operator took over')" + end + old))
    print('with the tried remedy')

tests = re.findall(r'^class (\w+)|^    def (test_\w+)', (root / 'tests/test_twod_fmm.py').read_text(encoding='utf-8'), re.M)
names, owner = [], None
for group, name in tests:
    owner = group or owner
    if name:
        names.append(f'tests.test_twod_fmm.{owner}.{name}')
end, taken, failed, rounds = time.monotonic() + 60 * minutes, collections.Counter(), collections.Counter(), collections.Counter()
damaged = [name for name in names if '.SelfCheck.' in name]


def repeat(worker):
    order = names[worker * len(names) // 4:] + names[:worker * len(names) // 4]
    while time.monotonic() < end:
        for name in order + damaged:
            if time.monotonic() > end:
                return
            begun = time.monotonic()
            found = subprocess.run([sys.executable, '-m', 'unittest', name], cwd=root, capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.pathsep.join([str(root.parent.parent), str(root)])))
            taken[name] += time.monotonic() - begun; rounds[name] += 1
            if found.returncode:
                failed[name] += 1
                print(f'FAILED {name}\n' + '\n'.join(found.stderr.strip().splitlines()[-12:]), flush=True)


with ThreadPoolExecutor(4) as pool:
    list(pool.map(repeat, range(4)))
for name in names:
    print(f'{failed[name]:3} of {rounds[name]:3} failed, {taken[name] / max(rounds[name], 1):6.1f} s each: {name.split(".", 2)[2]}')
print('ALL RIGHT' if not failed else f'{sum(failed.values())} FAILED')
