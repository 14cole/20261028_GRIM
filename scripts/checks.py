"""K5 and M5. Simulated Office only. Real paths and Qt Check/Export buttons.
The output is disposable. Keep every file inside the private run directory."""
from probe import *
from types import SimpleNamespace as NS
from GRIM_Backend.reports import report as r, workflow
import zipfile
from xml.etree import ElementTree as ET
load(make('solo',[0,90],[1,100],phase=False))
template=Path(p.template_edit.text())
p.template_edit.clear()
def wait():
    while p.job_is_running():pump(.05)
    print(p.status_label.text().splitlines()[0][:150])
def check_ui():
    with patch.object(r.PowerPointComBridge,'_new_application',return_value=(NS(),False)):
        p._check_presentation()
        wait()
        check('generic preflight','PowerPoint is available' in p.status_label.text(),True)
check_ui()
print('layout enabled?',p.azimuth_layout_edit.isEnabled(),p._selected_template_layouts())
p.template_edit.setText(str(template))
p.azimuth_layout_edit.clear()
p.frequency_layout_edit.clear()
p.template_edit.clear()
check_ui()
for title in ['Short','W'*500]:
    p.deck_title_edit.setText(title)
    q=panel()
    slide=p.preview_canvas
    slide.draw()
    t,box=slide._heading
    box_w=box.width*slide.figure.dpi/72
    print('length',len(title),'size',t.get_fontsize(),'text width / box width',t.get_window_extent().width/box_w)
    check('fits',t.get_window_extent().width<=box_w+.5,True)
p.deck_title_edit.setText('Control')
folder=Path(tempfile.mkdtemp(dir=out))
class Writer:
    def write(self,plan,images,output_path,**kw):
        assert not kw.get('template_path') and not kw.get('template_layouts')
        output_path.write_bytes(b'new export')
other=template.read_bytes()
def deliver(plan,path,**kw):
    if late:
        assert not Path(path).exists() and not asks
        Path(path).write_bytes(other)
    return r.export_powerpoint_report(plan,path,writer=Writer(),**kw)
p._exporter=deliver
asks=[]
def question(*a,**kw):
    asks.append(True)
    return QMessageBox.StandardButton.Yes if name=='approved' else QMessageBox.StandardButton.No
QMessageBox.question=question
for name,late in [('normal',False),('between',True),('present',False),('approved',False)]:
    asks.clear()
    target=folder/(name+'.pptx')
    if name in ('present','approved'):target.write_bytes(other)
    p.output_edit.setText(str(target))
    panel()
    p.export_report()
    wait()
    check(name,target.read_bytes()==(b'new export' if name in ('normal','approved') else other),True)
    check(name+' prompts',len(asks),int(name in ('present','approved')))
# Simulate directory allowing create but refusing rename/delete of staged files.
target=folder/'denied.pptx'
p.output_edit.setText(str(target))
panel()
old_unlink=Path.unlink
def deny(path,*args,**kw):
    if path.parent==folder and path.name.endswith('.tmp.pptx'):refusal()
    return old_unlink(path,*args,**kw)
def refusal(*args):
    exc=PermissionError('denied')
    exc.winerror=5
    raise exc
for attempt in (1,2):
    with patch.object(Path,'unlink',deny),patch.object(r.os,'replace',refusal),patch.object(r.os,'rename',refusal):
        p.export_report()
        wait()
    print('left',len(list(folder.glob('*.tmp.pptx'))),'named?', '.tmp.pptx' in p.last_error)
# Inject a PowerPoint text box with word wrap off. Height fits, width cannot.
class Text:
    Text=''
    Font=NS(Size=24)
    BoundWidth=property(lambda self:len(self.Text)*self.Font.Size*.55)
    BoundHeight=property(lambda self:1.1*self.Font.Size)
txt=Text()
shape=NS(Width=300,Height=36,TextFrame=NS(AutoSize=0,WordWrap=0,MarginTop=0,MarginBottom=0,
    VerticalAnchor=3,TextRange=txt))
for title in ['OK','Narrow title box with no word wrap']:
    r.PowerPointComBridge._add_or_fill_title(NS(Shapes=NS(Title=shape)),None,title,use_layout_placeholder=True,size=24,color=0)
    print('placeholder',txt.Font.Size,txt.BoundWidth,shape.Width)
    check('width',txt.BoundWidth<=shape.Width,True)
# Copy only within private scratch. 958/540 differs from 16:9 by ~0.21%.
for width in [960,958,720]:
    file=folder/f'width{width}.pptx'
    with zipfile.ZipFile(template) as src,zipfile.ZipFile(file,'w') as dest:
        for entry in src.infolist():
            data=src.read(entry)
            if entry.filename=='ppt/presentation.xml':
                root=ET.fromstring(data)
                size=root.find('{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz')
                size.set('cx',str(width*12700));size.set('cy',str(540*12700))
                data=ET.tostring(root)
            dest.writestr(entry,data)
    try:workflow.inspect_template(str(file),[]);passed=True
    except ValueError:passed=False
    pres=NS(PageSetup=NS(SlideWidth=width,SlideHeight=540))
    pres.Close=lambda:None
    p.template_edit.setText(str(file))
    with patch.object(r.PowerPointComBridge,'_new_application',return_value=(NS(),False)),patch.object(r.PowerPointComBridge,'_open_presentation',return_value=pres):
        p._check_presentation()
        wait()
        check('GUI and file preflight','PowerPoint is available' in p.status_label.text(),passed)
    try:r.PowerPointComBridge()._populate_presentation(pres,NS(slides=[]),{});allowed=True
    except RuntimeError:allowed=False
    print('width',width,'check',passed,'export',allowed)
    check('preflight agreement',passed,allowed)
