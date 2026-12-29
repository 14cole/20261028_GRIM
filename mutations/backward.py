"""Another worker can score the remaining cases in reverse order."""
from pathlib import Path
p=Path(__file__).with_name('fast.py')
s=p.read_text().replace('    for m in cases:\n','''    for m in reversed(cases):
        done={json.loads(line)['i'] for file in [here/'even2.jsonl',here/'odd2.jsonl'] for line in file.read_text().splitlines() if line}
        if m['i'] in done:continue
''')
exec(compile(s,str(p),'exec'))
