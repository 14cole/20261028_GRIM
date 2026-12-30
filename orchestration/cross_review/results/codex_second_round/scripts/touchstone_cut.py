"""Touchstone 2 files that end too early or have a damaged row: what FREDDY reads. CHECKOUT CASES"""
import sys; sys.dont_write_bytecode = True
T, cases = sys.argv[1:3]; sys.path[:0] = [T+'/tools/FREDDY']
from pathlib import Path
from ibc import s_parameters as sp
for name in ('complete.ts', 'short.ts', 'interrupted.ts', 'trunc.s2p'):
    try:
        s = sp.read_s_parameters(Path(cases)/name)
        print(name, 'read:', len(s.freq_ghz), 'rows from', round(float(s.freq_ghz[0]), 3), 'to', round(float(s.freq_ghz[-1]), 3), 'GHz')
    except Exception as e: print(name, 'refused:', e)
