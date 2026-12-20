"""Additional experiment on the disk-backed result path. Apply AFTER build.py and reserve.py."""
from build import home, insert, Path, sys
p=Path(sys.argv[1])/'ghost_backend/execution/frequency_sweep.py'
extra=(home/'reserve_entry.txt').read_bytes().replace(b'not recovery_directory',b'recovery_directory is not None')
# First let main reserve for dense polarization reuse, then apportion only remaining space.
anchor=b"    progress = arguments.get('progress_callback')"
assert p.read_bytes().count(b'_fund_copy_slack(records, workers, available)')==1
insert(p,anchor,extra)
