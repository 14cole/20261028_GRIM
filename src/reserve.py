from build import insert, home, sys, Path
path=Path(sys.argv[1])/'ghost_backend/execution/frequency_sweep.py'
insert(path,b'def _fund_dense_partners(', (home/'reserve.txt').read_bytes() + b'\n\n')
insert(path,b'    can_fund_partners = fresh_2d', (home/'reserve_entry.txt').read_bytes())
