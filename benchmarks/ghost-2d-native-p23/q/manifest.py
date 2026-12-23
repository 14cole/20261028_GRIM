"""Read-only ELF/COFF export and inventory check for the candidate on Linux."""
import hashlib,json,subprocess,re
from pathlib import Path
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
root=Path('rc')
rows=[]
for manifest in ('NATIVE_LIBRARIES_LINUX.json','NATIVE_LIBRARIES.json'):
    spec=json.loads((root/manifest).read_bytes())
    for lib in spec['libraries']:
        obj=root/lib['path']
        source=root/lib['source']
        assert obj.stat().st_size==lib['bytes'] and sha(obj)==lib['sha256'],obj
        assert sha(source)==lib['source_sha256'],source
        cmd=['objdump','-p'] if obj.suffix=='.dll' else ['nm','-D','--defined-only']
        text=subprocess.check_output([*cmd,str(obj)]).decode(errors='replace')
        for name in lib['required_exports']:
            assert re.search(r'\b'+re.escape(name)+r'\b',text),name
        rows.append(dict(target=spec['platform'],library=obj.name,sha256=sha(obj),source_sha256=sha(source),
                         exports=len(lib['required_exports']),bytes=lib['bytes']))
assert len(rows)==8
Path('q/results/manifests.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Verified',len(rows),'binary and source pairs,',sum(r['exports'] for r in rows),'declared exports')
