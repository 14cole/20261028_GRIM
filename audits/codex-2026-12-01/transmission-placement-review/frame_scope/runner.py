import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
cost_path = root/'results'/'cost.json'
records = json.loads(cost_path.read_text()) if '--resume' in sys.argv and cost_path.is_file() else []
order = ('main', 'all', 'all', 'main', 'all', 'main', 'main', 'all')
for i in range(len(records),len(order)):
    mode = order[i]
    label = str(i) + '-' + mode
    start = time.perf_counter()
    subprocess.run([sys.executable, str(root/'whole_job.py'), mode, label], check=True)
    records.append(dict(label=label, seconds=time.perf_counter()-start))
    (root/'results'/'cost.json').write_text(json.dumps(records, indent=2)+'\n')
    print(records[-1], flush=True)
