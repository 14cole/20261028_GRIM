from pathlib import Path
import json
rows=Path('cases/t10/ghzri.s2p').read_text().splitlines()
header=['[Version] 2.0',rows[0],'[Number of Ports] 2','[Two-Port Data Order] 21_12','[Number of Frequencies] 7','[Network Data]']
cases={'complete':rows[1:],'short':rows[1:-2],'interrupted':rows[1:3]+[' '.join(rows[2].split()[:5])]+rows[3:]}
for key,body in cases.items():
 Path('cases/t10/'+key+'.ts').write_text('\n'.join(header+body+['[End]'])+'\n')
json.dump({'complete':7,'short':'mismatch: refuse or warn','interrupted':'malformed data: refuse or warn'},open('cases/t10more.json','w'))
