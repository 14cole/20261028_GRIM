from trial57 import main,D
import sys,json,norm57
key,tag=sys.argv[1:3]
if tag!='base' and not tag.endswith('base'):norm57.install(tag=='verify')
main(key,'base',tag,0,int(sys.argv[3]) if len(sys.argv)>3 else 1)
f=D/'work'/key/(tag+'.json')
row=json.loads(f.read_bytes());row.update(norm=norm57.stats)
f.write_text(json.dumps(row,allow_nan=False)+'\n')
print(norm57.stats)
