"""Collect aggregate Linux guest scheduling statistics for long CPU trials."""
from pathlib import Path
import sys


def sample():
    if sys.platform.startswith('linux'):
        try:
            with Path('/proc/stat').open(encoding='ascii') as f:
                fields = f.readline().split()
            if len(fields)>=9 and fields[0]=='cpu':
                # user and nice include the two later guest counters.
                return tuple(int(x) for x in fields[1:9])
        except (OSError,ValueError):
            pass


def interval(before,after):
    """Raw counter differences plus steal / total. Do not rescale wall times."""
    if before is None or after is None:
        return None
    values = [b-a for a,b in zip(before,after,strict=True)]
    if min(values)<0 or sum(values)==0:
        return None
    labels = ['user','nice','system','idle','iowait','irq','softirq','steal']
    return dict(ticks=dict(zip(labels,values,strict=True)),
                steal_share=values[-1]/sum(values))
