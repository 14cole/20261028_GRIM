"""Independent backfill of repeated nested AST edits without changing the original list."""
from campaign import *
base=[t for t in map(json.loads,open(here/'frozen.jsonl')) if t['ok'] and t['seconds']<=2]
choices=[('geometry.py',2994,'eps * mu','eps * eps','medium'),
('geometry.py',2999,'num / den','1.01 * num / den','factor'),
('geometry.py',3186,'eps_plus','eps_minus','medium'),
('geometry.py',3187,'mu_plus','mu_minus','medium'),
('geometry.py',2646,'vec / length','-vec / length','sign'),
('geometry.py',2642,'q1 - q0','q1 + q0','sign'),
('assembly/separation.py',30,'x-a-','x-a+','sign'),
('assembly/separation.py',36,'-a[...,1]','+a[...,1]','sign'),
('assembly/separation.py',58,'x-a-t','x-a+t','sign'),
('assembly/separation.py',59,'delta*delta','1.01*delta*delta','factor'),
('geometry.py',1576,'float(r[0]) - float(p[0])','float(r[0]) + float(p[0])','sign'),
('geometry.py',1174,'stop - start','stop + start','sign')]
for i,(f,l,a,b,k) in enumerate(choices,300):
    s=(root/f).read_text().splitlines()[l-1]
    pos=s.index(a)
    tests=[t['name'] for t in sorted(base,key=lambda t:t['seconds']) if [f,l] in t['lines']]
    assert tests
    print(json.dumps(dict(i=i,file=f,line=l,kind=k,old=a,new=b,start=pos,end=pos+len(a),tests=tests,
     function={2994:'_medium_n',2999:'_safe_complex_div',3186:'_q_plus_beta',3187:'_q_plus_beta',2646:'_build_panels',2642:'_build_panels',
        30:'segment_distance',36:'segment_distance',58:'projection_distance',59:'projection_distance',1576:'orient',1174:'far_point'}[l])))
