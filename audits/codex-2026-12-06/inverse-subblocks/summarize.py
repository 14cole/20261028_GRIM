"""Print condition estimates from raw records plus reference SVD ratios from Claude."""
import json
from pathlib import Path


folder = Path(__file__).resolve().parent
reference = json.loads((folder / 'claude-P2-quarter.json').read_text())
for path in sorted((folder / 'results').glob('*.json')):
    record = json.loads(path.read_text())
    assert record['completed'] and len(record['subblocks']) == 5
    blocks = {b['stage']: b for b in record['subblocks']}
    estimates = [1 / blocks[name][scaling]['rcond1'] for name in ['left', 'right', 'outer_quarters']
                 for scaling in ['raw', 'scaled']]
    print(path.stem, record['oracle_kind'], record['label'], record['n'], record['coarsening'],
          *(f'{x:.3g}' for x in estimates), f"quarter-SVD {blocks['left_left']['raw_cond2']:.4g}",
          f"Claude {reference[record['geometry']]:.4g}" if record['degree']==2 else '')
