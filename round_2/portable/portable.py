"""D1/D2 experiment for GRIM's two named layouts. Synthetic, offline.
Run: python portable.py grim NEW_DIRECTORY   (requires python-pptx 1.0.2)
Checks before publication: every PNG survives byte-for-byte, both named
layouts survive, no seeds or external links, every slide keeps its own notes.
Change one byte, one note, one selector: each check must detect the change.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from dataclasses import replace
from datetime import datetime, timezone
from time import perf_counter
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import io,json,posixpath
import numpy as np
from lxml import etree as xml
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.xmlchemy import OxmlElement
from GRIM_Backend.reports import report as r, plot_data as cuts, statistics as stats
from GRIM_Backend.reports.workspace import PptWorkspace
from GRIM_Backend.datasets.grid import RcsGrid

template=Path(sys.argv[1])/'GRIM_Backend/reports/templates/GRIM_Report_Template.pptx'
from subprocess import check_output
version=check_output(["git","-C",sys.argv[1],"rev-parse","HEAD"],text=True).strip()
layouts={"azimuth_3x2":"GRIM Azimuth 3x2","frequency_single":"GRIM Frequency Sweep"}
today=datetime.now(timezone.utc).date().isoformat()
names=("Body A","Body B")

def inputs():
    freq=np.linspace(8.,12.,201)
    common=np.unique(np.r_[np.arange(0,360,2.),np.arange(82.,98.,.1).round(1)])
    grids=[]
    for j,name in enumerate(names):
        az=np.sort(np.r_[common,[1.,3.,5.,7.]]) if not j else common
        theta=np.deg2rad(az[:,None])
        f=freq[None,:]
        # Analytic toy power in square meters. No physical prediction.
        power=(.001+.02*np.sin(theta)**2+
               (1.25-.46*j)*np.exp(-100*np.cos(theta)**2)+
               .22*np.exp(-40*np.sin(theta)**2))
        ripple=1+.48*np.cos(2*np.pi*(f*(1.2+.18*j)+2*np.sin(theta)))+.23*np.sin(23*f+theta)
        data=(power*ripple)[:,None,:,None]
        grid=RcsGrid(az,[0.],freq,["VV"],rcs_power=data,
                     units={"frequency":"GHz","azimuth":"deg","elevation":"deg","rcs":"dBsm"})
        grids.append(cuts.NamedGrid(name,grid))
    return grids,common,freq

def style(plots):
    return tuple(replace(p,series=tuple(replace(s,color=c,line_style=ls,line_width=1.8)
                           for s,c,ls in zip(p.series,("#155391","#AC420C"),("-","--"),strict=True)))
                 for p in plots)

def specimen():
    grids,az,freq=inputs()
    chosen=freq[::40]
    exceed=style(stats.build_statistical_specs(grids,frequencies=chosen,elevation=0.,
                                           polarization="VV",kind="exceedance"))
    assert len(exceed)==6 and all(s.sample_count==len(az) for p in exceed for s in p.series)
    warnings1=stats.azimuth_coverage_warnings(grids)+stats.uneven_azimuth_warnings(grids)
    assert len(warnings1)==2 and "4 of" in warnings1[0]
    limit=(-7.,5.)
    sweep=style(cuts.build_frequency_specs(grids,azimuth=84.,elevation=0.,polarization="VV",
                                          y_limits=limit))
    warnings2=PptWorkspace._axis_clipping_warnings(sweep,x_limits=None,x_step=None,
                                                   y_limits=limit,y_step=None)
    levels=np.concatenate([10*np.log10(g.grid.power[np.where(g.grid.azimuths==84.)[0][0],0,:,0])
                           for g in grids])
    outside=np.count_nonzero((levels<limit[0])|(levels>limit[1]))
    assert 0<outside<len(levels) and f"{outside} of {len(levels)}" in warnings2[0]
    first=r.plan_azimuth_slides(exceed,slide_titles="RCS exceedance at six frequencies",
            footer="Synthetic data. Uneven spacing gives densely sampled angles more weight.",
            master_legend=True)
    second=r.plan_frequency_slides(sweep,slide_titles="RCS at 84° azimuth",
            footer=f"Synthetic data. The vertical scale excludes {outside} of {len(levels)} samples.",
            master_legend=True)
    evidence=[]
    for method,warnings in [
        (f"At each level, divide the number of samples at or above it by {len(az)}. "
         "Count each shared direction once. Each panel uses VV at 0° elevation.",warnings1),
        ("Read each VV cut at 84° azimuth and 0° elevation. Convert each area in square meters "
         "to dBsm with 10 log10. Use 201 frequencies from 8 to 12 GHz in 0.02 GHz steps.",warnings2)]:
        evidence.append(dict(datasets=list(names),method=method,warnings=list(warnings),
                             version=version,exported_utc=today))
    return r.combine_plans(first,second),evidence

def note_rows(record):
    return [("Notes",True),(record["method"],False),
            *((s,False) for s in record["warnings"]),("",True),("",True),("Sources",True),
            ("Synthetic datasets "+ " and ".join(record["datasets"])+". See portable.py, inputs().",False),
            ("GRIM revision "+record["version"]+". Exported "+record["exported_utc"]+" UTC.",False)]

def add_notes(slide,record):
    # GRIM's notes master has no coordinates for these two placeholders.
    # With inherited positions alone a notes-only PDF was blank in Impress.
    if "--inherit-notes" not in sys.argv:
        frames={PP_PLACEHOLDER.SLIDE_IMAGE:(30,30,480,270),
                PP_PLACEHOLDER.BODY:(30,320,480,370)}
        for shape in slide.notes_slide.placeholders:
            box=frames.get(shape.placeholder_format.type)
            if box:
                shape.left,shape.top,shape.width,shape.height=map(Pt,box)
    frame=slide.notes_slide.notes_text_frame
    if frame is None: raise ValueError("Missing notes body placeholder")
    frame.clear()
    for idx,(s,heading) in enumerate(note_rows(record)):
        para=frame.add_paragraph() if idx else frame.paragraphs[0]
        props=para._p.get_or_add_pPr()
        bullet=OxmlElement("a:buNone" if heading else "a:buChar")
        if not heading:
            bullet.set("char","•")
            props.set("marL","228600")
            props.set("indent","-171450")
        props.append(bullet)
        run=para.add_run()
        run.text=s
        run.font.bold=heading
        run.font.size=Pt(12)
        run.font.name="Arial"

def coords(box):
    return tuple(round(x*12700) for x in (box.left,box.top,box.width,box.height))

def textbox(slide,box,name,text,pt):
    if name=="Title" and text.endswith("."): raise ValueError("Unexpected punctuation")
    shape=slide.shapes.add_textbox(*coords(box))
    shape.name=name
    frame=shape.text_frame
    frame.margin_top=frame.margin_bottom=frame.margin_left=frame.margin_right=0
    frame.auto_size=MSO_AUTO_SIZE.NONE
    frame.word_wrap=True
    frame.text=text
    for p in frame.paragraphs:
        p.font.name="Arial"
        p.font.bold=(name=="Title")
        p.font.size=Pt(pt)
        p.font.color.rgb=RGBColor.from_string("172033" if name=="Title" else "48566A")

def layout_for(deck,name):
    matches=[l for m in deck.slide_masters for l in m.slide_layouts if l.name==name]
    if len(matches)!=1: raise ValueError("Expected one layout named "+name)
    return matches[0]

def assets(slide):
    for j,p in enumerate(slide.plots): yield j,p.frame,p.plot.title
    if slide.master_legend:
        yield r.MASTER_LEGEND_IMAGE_INDEX,r.geometry_for_layout(slide.layout).master_legend,\
              "Series key for "+", ".join(s.label for s in slide.master_legend)

def package(plan,images,metadata):
    deck=Presentation(template)
    if (deck.slide_width.pt,deck.slide_height.pt)!=(960,540):
        raise ValueError("This proof only handles the supplied template dimensions")
    seeds=list(deck.slides._sldIdLst)
    for i,item in enumerate(plan.slides):
        slide=deck.slides.add_slide(layout_for(deck,layouts[item.layout]))
        if slide.shapes.title: raise ValueError("Inherited title needs separate typography checks")
        geometry=r.geometry_for_layout(item.layout)
        textbox(slide,geometry.title,"Title",item.title,21)
        for j,box,alt in assets(item):
            # The shared key intentionally overlaps upper plot padding, as in GRIM.
            pic=slide.shapes.add_picture(io.BytesIO(images[i,j]),*coords(box))
            pic._element.nvPicPr.cNvPr.set("descr",alt)
        if item.footer: textbox(slide,geometry.footer,"Footer",item.footer,8.5)
        if metadata: add_notes(slide,metadata[i])
    for seed in seeds:
        deck.part.drop_rel(seed.rId)
        deck.slides._sldIdLst.remove(seed)
    deck.core_properties.title="Synthetic RCS briefing"
    deck.core_properties.author="GRIM review"
    deck.core_properties.last_modified_by="GRIM review"
    deck.core_properties.modified=datetime.now(timezone.utc)
    buf=io.BytesIO()
    deck.save(buf)
    # The template embeds old slide/notes counts in extended properties.
    output=io.BytesIO()
    with ZipFile(buf) as src,ZipFile(output,"w") as dst:
        for name in src.namelist():
            content=src.read(name)
            if name=="docProps/app.xml":
                props=xml.fromstring(content)
                props.find("{*}Slides").text=str(len(plan.slides))
                props.find("{*}Notes").text=str(len(metadata or ()))
                content=xml.tostring(props,encoding='UTF-8',xml_declaration=True)
            dst.writestr(src.getinfo(name),content)
    return output.getvalue()

def verify(blob,plan,images,metadata):
    with ZipFile(io.BytesIO(blob)) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))
        for part in z.namelist():
            assert "/charts/" not in part
            if part.endswith(".rels"):
                for rel in xml.fromstring(z.read(part)):
                    assert rel.get("TargetMode")!="External"
                    target=posixpath.normpath(posixpath.join(posixpath.dirname(
                        posixpath.dirname(part)),rel.get("Target"))).lstrip("/")
                    assert target in z.namelist(),target
    deck=Presentation(io.BytesIO(blob))
    assert len(deck.slides)==len(plan.slides)
    seeds={s.slide_layout.name:s for s in Presentation(template).slides}
    for slide in deck.slides:
        seed=seeds[slide.slide_layout.name]
        original=[s for s in seed.shapes if s.has_chart]
        pictures=[s for s in slide.shapes if not s.has_text_frame]
        assert len(pictures)==len(original)+1 # one shared legend
        for a,b in zip(original,pictures[:-1],strict=True):
            assert all(abs(getattr(a,k)-getattr(b,k))<=40 for k in ("left","top","width","height"))
    for i,(slide,item) in enumerate(zip(deck.slides,plan.slides,strict=True)):
        assert slide.slide_layout.name==layouts[item.layout]
        assert [s.text for s in slide.shapes if s.has_text_frame]==[item.title,item.footer]
        pictures=[s for s in slide.shapes if not s.has_text_frame]
        for pic,(j,box,alt) in zip(pictures,assets(item),strict=True):
            assert pic.image.blob==images[i,j]
            assert (pic.left,pic.top,pic.width,pic.height)==coords(box)
            assert pic._element.nvPicPr.cNvPr.get("descr")==alt
        if metadata:
            assert slide.has_notes_slide
            ps=slide.notes_slide.notes_text_frame.paragraphs
            for p,(text,heading) in zip(ps,note_rows(metadata[i]),strict=True):
                assert p.text==text and p.runs[0].font.bold==heading
                assert bool(p._p.xpath("./a:pPr/a:buChar"))== (not heading)
        else: assert not slide.has_notes_slide

def must_reject(fn,kind):
    try: fn()
    except kind: return
    raise AssertionError("Spoiled input accepted")

if __name__=="__main__":
    root=Path(sys.argv[2])
    root.mkdir(exist_ok=False)
    plan,records=specimen()
    with TemporaryDirectory() as d:
        start=perf_counter()
        images={key:p.read_bytes() for key,p in r.render_plan_images(plan,d).items()}
        rendered=perf_counter()-start
    print("render seconds",round(rendered,3),"images",len(images))
    bare=package(plan,images,None)
    verify(bare,plan,images,None)
    start=perf_counter()
    blob=package(plan,images,records)
    elapsed=perf_counter()-start
    verify(blob,plan,images,records)
    print("package seconds",round(elapsed,3),"without notes",len(bare),"with notes",len(blob))
    bad=dict(images)
    bad[0,0]=bad[0,0][:-1]+bytes([bad[0,0][-1]^1])
    must_reject(lambda:verify(blob,plan,bad,records),AssertionError)
    must_reject(lambda:verify(blob,plan,images,[dict(records[0],method="wrong"),records[1]]),AssertionError)
    must_reject(lambda:layout_for(Presentation(template),"Missing"),ValueError)
    path=root/"Synthetic-RCS.pptx"
    path.write_bytes(blob)
    verify(path.read_bytes(),plan,images,records)
    manifest=r.export_report_images(plan,root/"images")/"manifest.json"
    data=json.loads(manifest.read_text())
    assert all("warnings" not in slide for slide in data["slides"])
    for slide,record in zip(data["slides"],records,strict=True):
        slide["evidence"]=record
    data["schema"]="review.images.with-notes.1"
    sidecar=manifest.with_name("review-manifest.json")
    sidecar.write_text(json.dumps(data,indent=2)+"\n")
    copy=json.loads(sidecar.read_text())
    for i,slide in enumerate(copy["slides"]):
        assert slide["evidence"]==records[i]
        for j,ref in enumerate(slide["plots"]):
            assert (manifest.parent/ref["relative_path"]).read_bytes()==images[i,j]
        assert (manifest.parent/slide["legend"]["relative_path"]).read_bytes()==images[i,-1]
    print("warnings",*[item["warnings"] for item in records])
    print("PPTX, notes, manifest and three negative controls verified")
