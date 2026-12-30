"""Summarize old Automatic and checked-pair archives at fa05ec33 only."""
from analyze import save,score
if __name__=='__main__':
    rows=[];refs=[]
    for t,c in score.cases.items():
        for f in c[-1]:
            refs.extend(score.truth(t,f)[-1])
            for label,field,path in [('automatic','base',score.file(t,f,'raw','study')),
                                     ('graded','match',score.selected(t,f,'lip32'))]:
                rows.extend(score.metrics(path,field,label,'fa05ec33'))
    assert sum(x['resolved'] for x in refs)==2516 and len(rows)==5032
    save('references.csv',refs)
    save('historical.csv',score.aggregate(rows,['method','pol']))
