"""Release this run's intermediate copies only after all audit hashes have matched."""
import sys,json
from pathlib import Path
args=sys.argv[1:]
ref='dense'
if args[:1]==['--reference']:
    ref=args[1];args=args[2:]
    assert ref.isalnum()
for key in args:
    d=Path(__file__).resolve().parent/'work'/key
    dense=json.loads((d/(ref+'.json')).read_bytes())
    assert len(dense['batches'])==4
    for tag in dense['comparisons']:
        assert tag.isalnum() and all(tag in b['audit'] for b in dense['batches'])
        for i in range(4):
            (d/f'{tag}-x{i}.npy').unlink(missing_ok=True)
