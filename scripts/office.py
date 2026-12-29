"""Simulated PowerPoint. No Office process. File operations, rendering and Qt worker are real."""
from probe import *
from types import SimpleNamespace as Obj
from GRIM_Backend.reports import report as r,workflow
from threading import Event
# Keep unrelated template and presentation open. A file saved by someone else during
# export must not be silently overwritten. A failed save must not replace the original.
class Items(list):
    Count=property(len)
    def Item(self,n):return self[n-1]
class Shapes:
    def __init__(self):
        self.pictures=[]
    def AddTextbox(self,orientation,*box):
        self.box=box
        self.text=Obj(Font=Obj(Color=Obj()),ParagraphFormat=Obj())
        return Obj(TextFrame=Obj(TextRange=self.text))
    def AddPicture(self,filename,link,save,*box):
        assert not link and save
        pic=Obj(data=Path(filename).read_bytes(),box=box,front=False)
        pic.ZOrder=lambda x:setattr(pic,'front',True)
        self.pictures.append(pic)
        return pic
class Slides(Items):
    def Add(self,index,layout):
        assert index==len(self)+1
        slide=Obj(Shapes=Shapes(),layout=layout)
        slide.Delete=lambda:self.remove(slide)
        self.append(slide)
        return slide
    AddSlide=Add
class Presentation:
    def __init__(self):
        self.closed=False
        self.Slides=Slides()
        self.PageSetup=Obj(SlideWidth=960,SlideHeight=540)
        masters=[Obj(Name=n,CustomLayouts=Items([Obj(Name='Shared')])) for n in ('Red','Blue')]
        self.Designs=Items([Obj(SlideMaster=m,Name=m.Name) for m in masters])
    def Close(self):self.closed=True
    def SaveAs(self,name,fmt):
        Path(name).write_bytes(b'simulated presentation')
        if mode=='fail':raise RuntimeError('disk full')
        if mode=='race':
            ready.set()
            assert go.wait(20)
class OpenFiles(Items):
    def Add(self,WithWindow):
        assert not WithWindow
        self.append(Presentation())
        return self[-1]
    def Open(self,path,**kw):
        assert Path(path)!=template and Path(path).read_bytes()==source
        assert kw['ReadOnly'] and kw['Untitled'] and not kw['WithWindow']
        pres=self.Add(False)
        for i in [1,2]:pres.Slides.Add(i,'seed')
        return pres
load(make('office',fs=[1,2]))
panel()
plan=p.preview_plan
folder=Path(tempfile.mkdtemp(dir=out))
target=folder/'test.pptx'
template=Path(p.template_edit.text()).resolve()
source=template.read_bytes()
print(workflow.inspect_template(template,[p.azimuth_layout_edit.text(),p.frequency_layout_edit.text()]))
files=OpenFiles([Presentation(),Presentation()])
office=Obj(Presentations=files,Visible=True,DisplayAlerts=2)
bridge=r.PowerPointComBridge(lambda:office,temporary_parent=folder)
def write(plan=plan,**opts):
    return r.export_powerpoint_report(plan,target,writer=bridge,temporary_parent=folder,**opts)
def rejected(fn,fragment):
    try:fn()
    except Exception as exc:check('rejected '+fragment,fragment.lower() in str(exc).lower(),True)
    else:check('rejected '+fragment,False,True)
mode='ok'
write(template_path=template,template_layouts={'azimuth_3x2':'Blue :: Shared'})
pres=files[-1]
check('seed slides removed',len(pres.Slides),1)
s=pres.Slides[0].Shapes
check('master',pres.Slides[0].layout is pres.Designs[1].SlideMaster.CustomLayouts[0],True)
check('title',s.box,np.array([.76,.42,11.82,.36])*72)
check('plot',s.pictures[0].box[:2],np.array([.47,1.09])*72)
check('legend',s.pictures[-1].box[:2],np.array([.76,1.05])*72)
check('layer',s.pictures[-1].front,True)
rejected(lambda:write(template_path=template,template_layouts={'azimuth_3x2':'Shared'}),'Shared')
normal=s.text.Font.Size
p.deck_title_edit.setText('Many words in an intentionally long report title '*6)
panel()
write(p.preview_plan)
long=files[-1].Slides[0].Shapes.text
check('smaller',long.Font.Size<normal,True)
check('full',long.Text,p.preview_plan.slides[0].title)
target.write_bytes(b'original')
mode='fail'
rejected(write,'disk full')
check('save failed',target.read_bytes(),b'original')
with patch.object(r,'open',side_effect=PermissionError('in use')):
    rejected(write,'open')
check('open preserved',target.read_bytes(),b'original')
check('template',template.read_bytes()==source,True)
check('user presentations',[f.closed for f in files[:2]],[0,0])
check('temporary presentations',all(f.closed for f in files[2:]),True)
check('app',[office.Visible,office.DisplayAlerts],[1,2])
check('no residue',list(folder.iterdir())==[target],True)
images=folder/'png'
calls=[]
def fail(*args,**kw):
    calls.append(1)
    if len(calls)==2:raise RuntimeError('second plot')
    return r.render_plot_png(*args,**kw)
rejected(lambda:r.export_report_images(plan,images,renderer=fail),'second plot')
check('png cleanup',list(folder.iterdir())==[target],True)
r.export_report_images(plan,images)
rejected(lambda:r.export_report_images(plan,images),'new folder')
manifest=json.loads((images/'manifest.json').read_text())
for index,plot in enumerate(manifest['slides'][0]['plots']):
    data=(images/plot['relative_path']).read_bytes()
    check('png vs COM',data==s.pictures[index].data,True)
    check('different cut',data!=s.pictures[1-index].data,True)
p.template_edit.clear()
p.output_edit.setText(str(target))
panel()
answers=[]
def decline(*a,**kw):
    answers.append(True)
    return QMessageBox.StandardButton.No
QMessageBox.question=decline
check('existing declined',p.export_report(),False)
check('asked',len(answers),1)
check('kept',target.read_bytes(),b'original')
mode='race'
ready,go=Event(),Event()
target=folder/'new.pptx'
p.output_edit.setText(str(target))
panel()
p._exporter=lambda plan,path,**kw:r.export_powerpoint_report(plan,path,writer=bridge,**kw)
assert not target.exists() and p.export_report()
for i in range(200):
    if ready.is_set():break
    pump(.05)
assert ready.is_set()
check('close blocked',window.close(),False)
# A second writer saves and closes an actual PPTX under this previously unused name.
target.write_bytes(source)
go.set()
while p.job_is_running():pump(.1)
print('worker error',p.last_error,'final size',target.stat().st_size)
check('confirmation count',len(answers),1)
check('intervening file preserved',target.read_bytes()==source,True)
