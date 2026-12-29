"""A TIGHT pair of distinct cuts in Hz. The second is intentionally 20 dB
above the first. Addition of an overlay may omit it, never substitute the
first without notice. The saved recipe contains the selected Hz numbers."""
from probe import *
def generate(name,axis):
    path=make(name,[0,90],[1,2],fs=list(range(1,len(axis)+1)),phase=False)
    rows=list(csv.reader(path.open()))
    for r in rows[1:]:
        i=int(r[5])-1
        r[5:7]=[str(axis[i]),'Hz']
        r[18]=str(100**i)
    with path.open('w',newline='') as stream:csv.writer(stream).writerows(rows)
    return path
f=10_000_000_000
g=11_000_000_000
load(generate('close50',[f,f+50,g]),generate('close500',[f,f+500,g]),generate('other',[f,g]))
for row,delta in [(0,50),(1,500)]:
    select(row)
    checks(p.frequency_list,[1,2])
    q=panel()
    before=p.capture_report_setup()
    recipe=out/('pair'+str(delta)+'.report.json')
    QFileDialog.getSaveFileName=lambda *a,**k:(str(recipe),'')
    click('Save recipe')
    assert json.loads(recipe.read_text())['setup']['frequencies']==[f+delta,g]
    print('stored',before['frequencies'],q.series[0].y[0],[p.frequency_list.item(i).text() for i in range(3)])
    check('original',q.series[0].y[0],20)
    select(row,2)
    q=panel()
    print('overlay',p.selected_frequencies(),q.series[0].y[0],p.axis_warning_label.text())
    check('survivor only',list(p.selected_frequencies())==[g],True)
    check('warned','left out' in p.axis_warning_label.text(),True)
    export('hz'+str(delta))
    select(row)
    print('restored',p.selected_frequencies())
    check('restored exact Hz',list(p.selected_frequencies())==[f+delta,g],True)
    checks(p.frequency_list,[0])
    QFileDialog.getOpenFileName=lambda *a,**k:(str(recipe),'')
    click('Load recipe')
    print('recipe',p.selected_frequencies())
    check('exact recipe',list(p.selected_frequencies())==[f+delta,g],True)
