from pathlib import Path
import sys, json
src=Path(__file__).with_name('stream_cases.py').read_text().split('\nout={}')[0]
exec(compile(src,'instrumentation','exec'))
ns['sent']=[]
with tempfile.TemporaryDirectory() as folder:
    row=ns['probe'](True,desktop=folder)
row['delivered']=len(row['delivered'])
assert row['delivered']==80 and row['gate'] and row['error'] is None
Path(sys.argv[2]).write_text(json.dumps(row,indent=1,allow_nan=False)+'\n')
