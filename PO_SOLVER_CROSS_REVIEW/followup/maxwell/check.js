const fs=require('fs'),vm=require('vm');
const code=fs.readFileSync('Look_review.html','utf-8').split('<script>')[1].split('</script>')[0];
let elements={};
let document={getElementById(id){return elements[id]??=( {selectedIndex:0} );}};
const data={document,console};
vm.runInNewContext(code+';globalThis.choices=choices',data);
console.log(elements.stats.innerHTML);
let count=0;
for(let tag of data.choices)for(let el of ['0','15','30','60'])for(let pol of ['VV','HH','VH'])for(let i=0;i<3;i++){
 elements.case.value=tag;elements.el.value=el;elements.pol.value=pol;elements.show.selectedIndex=i;
 elements.show.onchange();
 if((elements.tbl.innerHTML.match(/<tr/g)||[]).length!==(tag.startsWith("Waterline")?360:18) && !i)throw new Error(tag);
 if(/NaN|undefined/.test(elements.tbl.innerHTML+elements.chart.innerHTML))throw new Error(tag);
 count++;
}
console.log('Selector combinations tested',count);
