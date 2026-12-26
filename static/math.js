'use strict';
// Small offline formula renderer: MathML, never HTML or executable input.
(function(global){
const NS='http://www.w3.org/1998/Math/MathML';
const greek={alpha:'α',beta:'β',gamma:'γ',theta:'θ',pi:'π',Delta:'Δ',infty:'∞',times:'×',cdot:'·',div:'÷',le:'≤',ge:'≥',neq:'≠',pm:'±',circ:'°'};
function m(tag,text,...children){const n=document.createElementNS(NS,tag);if(text!==null)n.textContent=text;n.append(...children);return n;}
function row(nodes){return m('mrow',null,...nodes);}
function parse(source){
 let i=0,depth=0;const s=source.trim();if(s.length>500)throw Error('Formula uzun');
 function group(){if(s[i]!=='{')throw Error('Guruh kerak');i++;const a=sequence('}');if(s[i++]!=='}')throw Error('Qavs');return a;}
 function argument(){while(s[i]===' ')i++;return s[i]==='{'?group():atom();}
 function atom(){while(s[i]===' ')i++;const c=s[i++];if(!c)throw Error('Ifoda tugadi');
  if(c==='{'){i--;return group();}
  if(c==='\\'){const match=/^[A-Za-z]+/.exec(s.slice(i));if(!match)throw Error('Buyruq');const cmd=match[0];i+=cmd.length;
   if(cmd==='frac')return m('mfrac',null,group(),group());
   if(cmd==='sqrt'){if(s[i]==='['){i++;const index=sequence(']');if(s[i++]!==']')throw Error('Ildiz');return m('mroot',null,group(),index);}return m('msqrt',null,group());}
   if(cmd==='left'||cmd==='right')return atom();
   if(greek[cmd])return m(/[αβγθπΔ]/.test(greek[cmd])?'mi':'mo',greek[cmd]);
   if(['sin','cos','tan','log','ln'].includes(cmd))return m('mi',cmd);
   throw Error('Noma’lum buyruq');
  }
  if(/[0-9]/.test(c)){const tail=/^[0-9]*(?:[.,][0-9]+)?/.exec(s.slice(i))[0];i+=tail.length;return m('mn',c+tail);}
  return m(/[A-Za-zα-ωΑ-Ω]/u.test(c)?'mi':'mo',c);
 }
 function sequence(stop){if(++depth>20)throw Error('Formula chuqur');const nodes=[];while(i<s.length&&s[i]!==stop){if(/\s/.test(s[i])){i++;continue;}let base=atom();let sup=null,sub=null;while(s[i]==='^'||s[i]==='_'){const k=s[i++];const v=argument();if(k==='^')sup=v;else sub=v;}if(sup&&sub)base=m('msubsup',null,base,sub,sup);else if(sup)base=m('msup',null,base,sup);else if(sub)base=m('msub',null,base,sub);nodes.push(base);}depth--;return row(nodes);}
 const out=sequence(null);if(i!==s.length)throw Error('Formula');return out;
}
const supers={'⁰':'0','¹':'1','²':'2','³':'3','⁴':'4','⁵':'5','⁶':'6','⁷':'7','⁸':'8','⁹':'9','⁻':'-'};
const exp=s=>s.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+/gu,x=> '^{'+[...x].map(v=>supers[v]).join('')+'}');
const unwrap=s=>s.startsWith('(')&&s.endsWith(')')?s.slice(1,-1):s;
const unit=String.raw`(?:\([^()\r\n/]+\)|[−-]?(?:\d+(?:[.,]\d+)?[A-Za-zα-ωΑ-Ω]?[⁰¹²³⁴⁵⁶⁷⁸⁹]*|[A-Za-zα-ωΑ-Ω]{1,3}(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\^\d+)?))`;
const atom=String.raw`(?:${unit}(?:[·×]${unit})*)`;
const auto=new RegExp(String.raw`(?<![\p{L}\d/])(${atom})/(${atom})(?![\p{L}\d/])|(?:[³∛]|[⁴∜])?√(?:\([^()\r\n]+\)|[0-9]+(?:[.,][0-9]+)?|[A-Za-z])|[∛∜](?:\([^()\r\n]+\)|[0-9]+|[A-Za-z])|[A-Za-z0-9α-ωΑ-Ω][⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+|(?<![\p{L}\d])(?:[A-Za-z]|\d+)\^(?:\d+|\{[^{}]+\})`,'gu');
function formula(node,s,fallback){try{const math=m('math',null,parse(exp(s)));math.setAttribute('aria-label',fallback);node.append(math);}catch{node.append(document.createTextNode(fallback));}}
function automatic(node,s){let end=0;for(const a of s.matchAll(auto)){node.append(document.createTextNode(s.slice(end,a.index)));let f=a[0];if(a[1])f=`\\frac{${unwrap(a[1])}}{${unwrap(a[2])}}`;else if(/[√∛∜]/u.test(f)){const rad=f.replace(/^[³⁴]?[√∛∜]|^[∛∜]√/u,'');const index=/^[³∛]/u.test(f)?'[3]':/^[⁴∜]/u.test(f)?'[4]':'';f=`\\sqrt${index}{${unwrap(rad)}}`;}formula(node,f,a[0]);end=a.index+a[0].length;}node.append(document.createTextNode(s.slice(end)));}
function mathText(node,value){const s=String(value??'');node.replaceChildren();let end=0;for(const a of s.matchAll(/\\\(([^\n]*?)\\\)|\$([^$\n]+)\$/gu)){automatic(node,s.slice(end,a.index));formula(node,a[1]??a[2],a[0]);end=a.index+a[0].length;}automatic(node,s.slice(end));return node;}
global.mathText=mathText;
})(globalThis);
