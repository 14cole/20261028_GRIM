// Offline smoke test. Exercise every selection, every plotted array, and the controls.
const fs = require("node:fs");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const path = require("node:path");
const text = fs.readFileSync(path.join(__dirname,"..","REVIEW.html"), "utf8");
const input = text.match(/<script id="evidence" type="application\/json">([\s\S]*?)<\/script>/)[1];
const data = JSON.parse(input);
const script = text.match(/<script>([\s\S]*?)<\/script>/)[1];
const elements = {};
const element = ()=>({
    children:[],style:{},selectedIndex:0,attributes:{},
    appendChild(o){this.children.push(o)},
    setAttribute(k,v){this.attributes[k]=v},
    addEventListener(name, fn){this[name]=fn},
    getBoundingClientRect(){return {left:0,width:1024}}
});
const document = {
    getElementById(id){return elements[id]??=element()},
    createElement(){return element()}
};
document.getElementById("evidence").textContent=input;
const browser={document,window:{},location:{hash:"#"+data.catalogue[0].id}};
vm.runInNewContext(script,browser);
assert.equal(elements.choose.children.length,data.catalogue.length);
for(let i=0;i<data.catalogue.length;i++){
    const group=data.catalogue[i];
    const series=data.trace[group.label];
    const selected=elements.choose;
    selected.selectedIndex=i;
    selected.value=group.id;
    selected.onchange();
    assert(elements.title.textContent.startsWith(group.id));
    assert(elements.verdict.textContent.includes("at "+series.columns.R.filter(v=>v>series.gate).length+" of 361"));
    assert(!/NaN|undefined|Infinity/.test(elements.chart.innerHTML));
    assert(!/NaN|undefined|Infinity/.test(elements.stat.innerHTML));
    assert.match(elements.stat.innerHTML,/New patch/);
    assert.match(elements.source.href,/\.csv\.gz$/);
    for(const a of Object.values(series.columns)){
        assert.equal(a.length,361);assert(a.every(x=>x>=0&&Number.isFinite(x)));
    }
    elements.chart.pointerdown({clientX:997});
    assert.equal(elements.position.textContent,"360°");
    if(!elements.change.disabled)elements.change.onclick();
    elements.peak.onclick();
    assert.equal(elements.position.textContent,group.R_at+"°");
}
elements.next.onclick();assert.equal(elements.choose.selectedIndex,0);
elements.prev.onclick();assert.equal(elements.choose.selectedIndex,data.catalogue.length-1);
console.log(data.catalogue.length,"group interactions verified");
