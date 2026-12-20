"""Keep the spare allowance through the final paired-polarization check."""
import sys
from pathlib import Path
p=Path(sys.argv[1])/'ghost_backend/execution/frequency_sweep.py'
needle=b"        job['memory_gib'] += extra"
text=p.read_bytes()
assert text.count(needle)==1
dest=p.with_suffix('.floor')
dest.write_bytes(text.replace(needle,needle+b"""
        if 'paired_memory_gib' in job:
            job['paired_memory_gib'] = max(job['paired_memory_gib'], job['memory_gib'])"""))
dest.replace(p)
