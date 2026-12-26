'use strict';
(function(global){
const NS='http://www.w3.org/2000/svg';
function svg(tag,attrs={},text){const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;return n;}
function line(parent,x1,y1,x2,y2,cls='diagram-line'){parent.append(svg('line',{x1,y1,x2,y2,class:cls}));}
function text(parent,x,y,value,anchor='middle'){if(value)parent.append(svg('text',{x,y,'text-anchor':anchor,class:'diagram-label'},value));}
function polygon(parent,points){parent.append(svg('polygon',{points:points.map(p=>p.join(',')).join(' '),class:'diagram-shape'}));}
function shape(root,d){const l=d.labels||{};const t=(k,x,y,anchor)=>text(root,x,y,l[k],anchor);const dash=(...v)=>line(root,...v,'diagram-dashed');
 switch(d.type){
 case 'triangle':polygon(root,[[60,237],[360,237],[205,48]]);if(l.height){dash(205,48,205,237);line(root,205,225,217,225);line(root,217,225,217,237);t('height',216,150,'start');}t('A',48,254);t('B',370,254);t('C',205,35);t('base',210,268);t('left',105,135);t('right',315,135);break;
 case 'right_triangle':polygon(root,[[75,232],[350,232],[75,55]]);line(root,75,216,91,216);line(root,91,216,91,232);t('A',62,250);t('B',360,250);t('C',62,47);t('base',212,261);t('height',65,145,'end');t('hypotenuse',234,126);break;
 case 'rectangle':case 'square':{const a=d.type==='square'?120:65,b=d.type==='square'?300:355;polygon(root,[[a,55],[b,55],[b,235],[a,235]]);if(l.diagonal){dash(a,235,b,55);t('diagonal',210,135);}t('A',a-14,48);t('B',b+14,48);t('C',b+14,251);t('D',a-14,251);t(d.type==='square'?'side':'width',210,264);t('height',b+8,148,'start');break;}
 case 'circle':root.append(svg('circle',{cx:210,cy:145,r:98,class:'diagram-shape'}));root.append(svg('circle',{cx:210,cy:145,r:3,class:'diagram-point'}));t('O',198,163);if(l.diameter){line(root,112,145,308,145);t('diameter',210,135);}if(l.radius){line(root,210,145,308,145);t('radius',260,135);}t('A',323,151);break;
 case 'trapezoid':polygon(root,[[55,235],[365,235],[295,65],[125,65]]);if(l.height){dash(125,65,125,235);line(root,125,223,137,223);line(root,137,223,137,235);t('height',137,150,'start');}t('A',43,251);t('B',377,251);t('C',307,53);t('D',113,53);t('top',210,50);t('base',210,264);break;
 }
}
let seq=0;
function graph(root,d){const {x_min:x0,x_max:x1,y_min:y0,y_max:y1}=d;const scale=Math.min(348/(x1-x0),240/(y1-y0));const left=(420-(x1-x0)*scale)/2,top=(300-(y1-y0)*scale)/2;const X=x=>left+(x-x0)*scale,Y=y=>top+(y1-y)*scale;const right=X(x1),bottom=Y(y0);const step=Math.max(x1-x0,y1-y0)>20?5:Math.max(x1-x0,y1-y0)>12?2:1;
 root.append(svg('rect',{x:left,y:top,width:right-left,height:bottom-top,class:'diagram-grid-bg'}));
 for(let x=Math.ceil(x0/step)*step;x<=x1;x+=step){line(root,X(x),top,X(x),bottom,'diagram-grid');if(x)text(root,X(x),Y(0)+15,String(x));}
 for(let y=Math.ceil(y0/step)*step;y<=y1;y+=step){line(root,left,Y(y),right,Y(y),'diagram-grid');if(y)text(root,X(0)-6,Y(y)+4,String(y),'end');}
 line(root,left,Y(0),right+8,Y(0));line(root,X(0),bottom,X(0),top-8);text(root,right+12,Y(0)-6,'x');text(root,X(0)+12,top-7,'y');text(root,X(0)-8,Y(0)+15,'0');
 const clip='plot-clip-'+(++seq);const cp=svg('clipPath',{id:clip});cp.append(svg('rect',{x:left,y:top,width:right-left,height:bottom-top}));const defs=svg('defs');defs.append(cp);root.append(defs);const group=svg('g',{'clip-path':`url(#${clip})`});root.append(group);
 (d.curves||[]).forEach((c,j)=>{let path='';for(let i=0;i<=240;i++){const x=x0+(x1-x0)*i/240,y=c.a*x*x+c.b*x+c.c;path+=(i?' L':'M')+X(x).toFixed(2)+','+Y(y).toFixed(2);}group.append(svg('path',{d:path,class:`diagram-curve curve-${j}`}));if(c.label)text(root,left+5,top+14+j*15,c.label,'start');});
 for(const s of d.segments||[]){line(group,X(s.x1),Y(s.y1),X(s.x2),Y(s.y2),'diagram-segment');if(s.label)text(root,X((s.x1+s.x2)/2)+5,Y((s.y1+s.y2)/2)-6,s.label,'start');}
 for(const p of d.points||[]){group.append(svg('circle',{cx:X(p.x),cy:Y(p.y),r:4,class:'diagram-point'}));text(root,X(p.x)+7,Y(p.y)-7,p.label,'start');}
}
function renderDiagram(node,d){node.replaceChildren();node.hidden=!d;if(!d)return;const root=svg('svg',{viewBox:'0 0 420 300',role:'img','aria-label':d.caption||(d.type==='graph'?'Koordinata grafigi':'Geometrik chizma')});if(d.type==='graph')graph(root,d);else shape(root,d);node.append(root);const caption=document.createElement('figcaption');caption.textContent=d.caption||(d.type==='graph'?'Koordinata tekisligi':'Chizma sxematik, masshtabga bog‘liq emas.');node.append(caption);}
global.renderDiagram=renderDiagram;
})(globalThis);
