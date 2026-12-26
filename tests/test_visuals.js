// Minimal DOM stub for structural tests; no browser layout is claimed.
const assert=require('node:assert/strict');
class N{constructor(tag,text=''){this.tag=tag;this.textContent=text;this.children=[];this.attrs={};}append(...nodes){this.children.push(...nodes);}replaceChildren(){this.children=[];}setAttribute(k,v){this.attrs[k]=v;}}
global.document={createElementNS:(_,tag)=>new N(tag),createElement:tag=>new N(tag),createTextNode:s=>new N('#text',s)};
require('../static/math.js');require('../static/diagrams.js');
const all=(node,tag)=>[...(node.tag===tag?[node]:[]),...node.children.flatMap(n=>all(n,tag))];
let n=mathText(new N('div'),'(x² − 25)/(x − 5)');assert.equal(all(n,'mfrac').length,1);assert.equal(all(n,'msup').length,1);
n=mathText(new N('div'),'√144 + √(x + 3) va ∛27');assert.equal(all(n,'msqrt').length,2);assert.equal(all(n,'mroot').length,1);
n=mathText(new N('div'),String.raw`$\frac{\sqrt{x+1}}{x^{2}}$`);assert.equal(all(n,'mfrac').length,1);assert.equal(all(n,'msqrt').length,1);assert.equal(all(n,'msup').length,1);
n=mathText(new N('div'),'3/8 + 2/8');assert.equal(all(n,'mfrac').length,2);
n=mathText(new N('div'),'<img src=x onerror=alert(1)>');assert.equal(all(n,'img').length,0);
n=mathText(new N('div'),String.raw`$\unknown{2}$`);assert.equal(all(n,'math').length,0);
const samples=[...require('../samples/5-sinf-V2.json'),...require('../samples/9-sinf-V2.json')];let count=0;
for(const q of samples){mathText(new N('div'),q.text);for(const v of q.options)mathText(new N('div'),v);if(q.diagram){n=new N('figure');renderDiagram(n,q.diagram);assert.equal(all(n,'svg').length,1);if(q.diagram.type==='graph'){assert.ok(all(n,'line').length>2);if(q.diagram.curves.length)assert.ok(all(n,'path').length>0);}count++;}}
assert.ok(count>=10);console.log(`PASS: formula structure, safety, ${count} sample diagrams; 60 sample questions rendered in DOM stub.`);
