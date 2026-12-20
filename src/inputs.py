"""Re-read inputs with the exact measured roots. Verify raw hashes before dropping the path."""
import json, os, sys, hashlib
from pathlib import Path
def digest(s):
    return hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()
if __name__=='__main__':
    from run import setup
    tag=sys.argv[1]
    for file in Path('raw').glob('*.json'):
        if file.stem.split('-')[1].rstrip('12') not in tag.split(','):continue
        r=json.loads(file.read_text())
        s,d,u=setup(r['name'])
        if 'size' in r['parameters']:
            for seg in s['segments']:seg['properties'][1]=r['parameters']['size']
        assert digest(s)==r['snapshot'],file
        s.pop('source_path',None)
        Path('raw',file.stem+'.sha').write_text(digest([s,u]))
