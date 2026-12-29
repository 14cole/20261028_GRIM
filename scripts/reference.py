"""Test the same overlay choices under different first rows, including 361c02f9.
The chosen second row of dense has power 100. A matching first row of sparse
must never substitute power 1 for that row without notice. In the triple,
only the reference order changes. The 11 GHz cut is always shared."""
from probe import *
f=10_000_000_000
g=11_000_000_000
def hz(name,*offsets):
    axis=[f+d for d in offsets]+[g]
    src=make(name,[0,90],[1,1],fs=range(1,len(axis)+1),phase=False)
    rows=list(csv.reader(src.open()))
    for row in rows[1:]:
        i=int(row[5])-1
        row[5:7]=[str(axis[i]),'Hz']
        row[18]=str(100**i)
    with src.open('w',newline='') as stream:csv.writer(stream).writerows(rows)
    return src
load(hz('sparse',0),hz('dense',0,500),hz('offset',800),hz('split',0,1200))
def move(a,b):
    p.dataset_list.move_rows_to_insertion([a],b)
    p.dataset_list.order_changed.emit()
    pump()
def read(tag):
    q=panel()
    print(tag,p.selected_frequencies(),[(x.label,x.y[0]) for x in q.series],p.axis_warning_label.text())
    return {x.label:x.y[0] for x in q.series}
select(1)
checks(p.frequency_list,[1,2])
check('chosen dense',read('alone')['dense'],20.)
select(0,1)
read('sparse first')
check('survivor sparse first',list(p.selected_frequencies())==[g],True)
export('sparse_first')
move(1,0)
read('dense first')
check('survivor dense first',list(p.selected_frequencies())==[g],True)
move(0,2)
def triple(tag):
    checks(p.frequency_list,range(p.frequency_list.count()))
    print('rows',[e.name for e in p._selected_entries()])
    read(tag)
    axis=p.selected_frequencies()
    check('anchor shared',g in axis,True)
    return len(axis)
select(0,2,3)
n=triple('sparse first')
move(2,0)
check('count after reordering',triple('offset first'),n)
move(0,3)
check('restored count',triple('sparse again'),n)
