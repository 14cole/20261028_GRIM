from pathlib import Path
import sys
p=Path(__file__).with_name('fast.py')
sys.argv[1:]=['1','0']
exec(compile(p.read_text().replace("'cases.jsonl'","'extra.jsonl'"),str(p),'exec'))
