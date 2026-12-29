"""Portable HTML view from the reviewed, compressed angle data. Python standard library."""
from pathlib import Path
import csv, gzip, json
from collections import defaultdict
D=defaultdict(list)
with gzip.open('cases/t1_angles_full.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        key=(r['body'],r['coat'],r['axis'])
        assert int(r['deg'])==len(D[key])
        D[key].append([r['class'],*[round(float(r[k]),12 if k=='delta_dB' else 6) for k in ['ibc_dB','layer_dB','delta_dB','ibc_step','layer_step','max_relative_field_step']],int(r['mesh1']),int(r['mesh2'])])
assert all(len(r)==360 for r in D.values())
coats=json.load(open('cases/t1.json'))['medium']
data=[[*k,v] for k,v in D.items()]
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>FREDDY • 9.37 GHz coated sections</title>
<style>
*{box-sizing:border-box}body{font:15px/1.44 system-ui;color:#132d37;background:#fcfcfa;max-width:1240px;margin:2em auto;padding:0 18px}
h1{font-size:clamp(22px,3vw,35px);letter-spacing:-.04em;line-height:1.13;margin:.35em 0}p{max-width:920px;margin:9px 0}
header{font-size:12px;font-weight:700;letter-spacing:1.6px;color:#446371}
#key{display:flex;flex-wrap:wrap;gap:5px 22px;margin:12px 0;font-weight:600;font-size:13px}
i{display:inline-block;width:11px;height:11px;margin-right:6px;border-radius:2px}
nav{display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-size:14px}
select,button,input{border-radius:5px;border:1px solid #acbbbc;padding:6px;background:white;color:inherit;font:inherit}
button{cursor:pointer}button:hover{background:#def0ed}
article{background:#12333f;color:white;border-radius:7px;padding:10px 16px;position:sticky;top:0;z-index:2;margin:14px 0;box-shadow:0 3px 7px #003d5010}
#caption{color:#cce6ef;font-size:13px}#reading{font-weight:600;font-variant-numeric:tabular-nums;font-size:17px}
#mesh{font-size:12px;color:#cce6ef}
#table{overflow:auto}.r{min-width:660px;display:grid;align-items:center;grid-template-columns:123px 94px 45px 1fr 57px;gap:5px;border-bottom:1px solid #dfe8e6;font-size:13px;padding:2px 0}
.r:hover,.selected{background:#e4f0f2}.r span:last-child{text-align:right;font-variant-numeric:tabular-nums}
canvas{cursor:crosshair;width:100%;height:20px;image-rendering:pixelated}
#scale{display:flex;justify-content:space-between}#totals{font-weight:650;margin:0 0 10px}
details{margin-top:18px;max-width:920px}summary{font-weight:650;cursor:pointer}
small{color:#446371}label{white-space:nowrap}kbd{border:1px solid #acbbbc;border-radius:3px;padding:0 3px}
@media(max-width:680px){article{padding:7px 9px}#reading{font-size:14px}.r{min-width:630px}}
</style>
<header>FREDDY &nbsp; / &nbsp; GHOST 2-D &nbsp; • &nbsp; 9.37 GHz</header>
<h1>Where does the scalar coating miss by more than 3 dB?</h1>
<p>Colour shows scalar IBC minus explicit layer in monostatic scattering width. Both models use the same outer surface and an exact frequency row. Each column spans 1° from +x towards +y.</p>
<div id=key></div>
<nav><label>Body <select id=b></select></label><label>Coating <select id=c></select></label><label>Axis <select id=a></select></label>
<label>Angle <input id=angle type=number min=0 max=359 value=0 style="width:70px"> °</label><button id=peak>Largest resolved difference</button><button id=reset>Reset</button></nav>
<article><div id=caption></div><div id=reading></div><div id=mesh></div></article>
<div id=totals></div>
<small>Hover over a strip or tap to select. Use the arrow keys on a focused strip. Widths are in dB relative to one wavelength. The right column counts resolved differences over 3 dB in either direction.</small>
<div id=table><div class=r><b>Body</b><b>Coating</b><b>Axis</b><div id=scale></div><span>Over</span></div><div id=rows></div></div>
<details open><summary>What the comparisons isolate</summary>
<p>Every row uses a single exact CSV frequency. Interpolation cannot cause these differences. Circles remove edges. The exact cylindrical series and radial integration check the roles of curvature and variation along the surface. The air control is a PEC core beneath free space. The matched control has ε = μ.</p>
<p>The strip, foil and finned section combine oblique illumination, edge diffraction and phase cancellation. A width alone cannot separate their shares. Inspect the two absolute levels before assigning importance to a large difference at a deep null.</p>
<p>Axial E means GHOST TM and FREDDY TE. Axial H means GHOST TE and FREDDY TM. Cylinder labels are outer radius. The rounded strip is 3.4λ × 0.46λ. The airfoil chord is 4.4λ with nose at x = 0. Fins extend to 1.51λ from the axis. At tips the inner contour ends where a full layer no longer fits.</p>
<p>Grey marks a change of at least 0.25 dB in either width, at least 5% in either complex amplitude, or distance to the 3 dB threshold no greater than the sum of the width changes. This refinement test is empirical. The two mesh settings denote requested panels per free-space wavelength, subject to rounding and minimum panel counts. Counts include repeated directions of symmetric bodies.</p></details>
<details><summary>Before exporting</summary><p>Compare Off Angle with the normal IBC loaded by η₀/cos θ for TE and η₀ cos θ for TM. Check the full band between rows. A local error of 3 dB is enough to reject that shortcut. Check critical looks, nulls, tips and small radii with an explicit layer even after a planar pass. A body can be sensitive to phase alone.</p></details>
<p><small>Review of 86a88420 • One-degree samples • Synthetic geometries and materials • Offline file</small></p>
<script>
const data=DATASET,coat=COATS;
const el=id=>document.getElementById(id), colors={high:'#bd481e',low:'#294da0',in:'#9ccfc4','?':'#c6c8cf'},statusText={high:'Above +3 dB',low:'Below −3 dB',in:'Within 3 dB','?':'Unresolved'};
const body=x=>isNaN(+x)?({fins:'Finned section',foil:'Airfoil',strip:'Strip'})[x]:'Cylinder '+x+'λ';
const nameOf=x=>({thin:'Thin',thick:'Thick',mag:'Magnetic',matched:'Matched',high:'High index',invisible:'Air'})[x];
const complex=([r,i])=>r+(i?' − j'+Math.abs(i):'');
const pol=x=>x==='E'?'Ez':'Hz', fmt=x=>x.toFixed(3);
let current=[],selected=null;
for(let k of Object.keys(colors))el('key').innerHTML+='<span><i style="background:'+colors[k]+'"></i>'+statusText[k]+'</span>';
for(let i=0;i<=360;i+=45)el('scale').innerHTML+='<small>'+i+'°</small>';
for(let [idx,id,fn] of [[0,'b',body],[1,'c',nameOf],[2,'a',pol]]){
 let s=el(id);s.add(new Option('All',''));for(let x of new Set(data.map(d=>d[idx])))s.add(new Option(fn(x),x));s.onchange=draw;
}
function choose(d,n){
 if(!d)return;
 n=Math.max(0,Math.min(359,Math.round(n)||0));el('angle').value=n;
 if(selected)selected.node.classList.remove('selected');selected=d;d.node.classList.add('selected');
 let [b,c,a,v]=d,[k,x,y,z,s,t,f,l,h]=v[n],[depth,e,m]=coat[c];
 el('caption').textContent=[body(b),nameOf(c),pol(a),depth+'λ','ε = '+complex(e),'μ = '+complex(m)].join('   ·   ');
 el('reading').textContent=n+'°    |    IBC '+fmt(x)+' dB    ·    Layer '+fmt(y)+' dB    ·    Difference '+(z>0?'+':'')+fmt(z)+' dB    ·    '+statusText[k];
 el('mesh').textContent='Mesh '+l+' → '+h+'    ·    Absolute width changes '+fmt(s)+' and '+fmt(t)+' dB    ·    Largest complex field change '+(100*f).toFixed(2)+'%';
}
function draw(){
 current=data.filter(d=>['b','c','a'].every((id,i)=>!el(id).value||el(id).value===d[i]));
 el('rows').replaceChildren();let over=0,grey=0;
 for(const d of current){
  let [b,c,a,v]=d;
  let row=d.node=document.createElement('div');row.className='r';
  row.innerHTML='<span>'+body(b)+'</span><span>'+nameOf(c)+'</span><span>'+pol(a)+'</span><canvas width=360 height=1 tabindex=0></canvas><span></span>';
  let cv=row.querySelector('canvas'),ctx=cv.getContext('2d'),count=0;
  cv.setAttribute('aria-label',body(b)+' '+nameOf(c)+' '+pol(a));
  v.forEach(([k],i)=>{ctx.fillStyle=colors[k];ctx.fillRect(i,0,1,1);if(k==='?')grey++;else if(k!=='in')count++});
  cv.onpointermove=cv.onclick=e=>choose(d,Math.floor(e.offsetX*360/cv.clientWidth));
  cv.onfocus=()=>choose(d,+el('angle').value);
  cv.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();choose(d,+el('angle').value+(e.key==='ArrowLeft'?-1:1))}};
  over+=count;row.lastChild.textContent=count;el('rows').append(row);
 }
 el('totals').textContent=current.length+' curves  ·  '+(current.length*360)+' angles  ·  '+over+' over 3 dB  ·  '+grey+' unresolved';
 if(!current.length){el('reading').textContent='No paired meshes for this selection.';el('caption').textContent=el('mesh').textContent='';selected=null;return}
 choose(current.includes(selected)?selected:current[0],+el('angle').value);
}
el('angle').onchange=()=>choose(selected,+el('angle').value);
el('reset').onclick=()=>{for(let id of ['a','b','c'])el(id).value='';selected=null;el('angle').value=0;draw()};
el('peak').onclick=()=>{let x=-1,row,n;for(let d of current)d[3].forEach(([k,,,v],i)=>{if(k!=='?'&&Math.abs(v)>x){x=Math.abs(v);row=d;n=i}});if(row){choose(row,n);row.node.scrollIntoView({block:'center'})}};
draw();choose(data.find(d=>d[0]==='0.23'&&d[1]==='high'&&d[2]==='H'),0)
</script></html>"""
Path('out/coated_sections.html').write_text(page.replace('DATASET',json.dumps(data,separators=(',',':'))).replace('COATS',json.dumps(coats)),encoding='utf8')
