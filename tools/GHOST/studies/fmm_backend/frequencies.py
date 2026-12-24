"""Several frequencies in turn on every core, or side by side on one core each.

    python frequencies.py kite 9.7 9.8 9.9 10 --method compressed

Every frequency is a fresh process with 361 angles. Prints one JSON line per arrangement;
``frequencies.jsonl`` holds the study's results.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('geometry'); p.add_argument('frequencies', nargs='+', type=float)
    p.add_argument('--method', default='fmm', choices=('fmm', 'compressed', 'dense')); p.add_argument('--profile', default='direct')
    a = p.parse_args()

    def solve(frequency, threads):
        command = [sys.executable, str(HERE/'pipeline.py'), a.geometry, str(frequency), a.method, '--profile', a.profile,
                   '--angles', '361', '--batch', '64', '--threads', str(threads)]
        return json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[-1])
    count = len(a.frequencies)
    for together, threads in ((1, count), (count, 1)):
        started = time.perf_counter()
        with ThreadPoolExecutor(together) as pool:
            reports = list(pool.map(lambda f: solve(f, threads), a.frequencies))
        print(json.dumps(dict(geometry=a.geometry, method=a.method, profile=a.profile if a.method == 'fmm' else '',
                              frequencies=a.frequencies, together=together, threads=threads,
                              unknowns=[r['unknowns'] for r in reports], seconds=time.perf_counter()-started,
                              each_seconds=[r['seconds'] for r in reports], each_added_mib=[r['added_mib'] for r in reports])), flush=True)


if __name__ == '__main__':
    main()
