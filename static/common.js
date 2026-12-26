'use strict';
const $ = id => document.getElementById(id);
const csrf = document.querySelector('meta[name="csrf-token"]').content;
async function api(path, method='GET', data) {
  const res = await fetch(path, {method, credentials:'same-origin', headers:{'Content-Type':'application/json','X-CSRF-Token':csrf}, ...(data===undefined?{}:{body:JSON.stringify(data)})});
  let value;
  try { value=await res.json(); } catch { throw new Error('Serverdan javob olishda xatolik.'); }
  if(!res.ok){const err=new Error(value.error || 'So‘rov bajarilmadi.');err.status=res.status;throw err;}
  return value;
}
function notify(text='', error=true){const el=$('notice');el.textContent=text;el.hidden=!text;el.classList.toggle('success',!error);}
function reportError(error){notify(error.message || 'Xatolik yuz berdi.');}
function element(tag,text,cls){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;}
function timeText(s){return `${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;}
function show(id, ids){for(const x of ids)$(x).hidden=x!==id;notify();}
function cell(row,text){row.append(element('td',String(text??'—')));}
async function busy(button,fn){if(button.disabled)return;button.disabled=true;try{await fn();}catch(e){reportError(e);}finally{button.disabled=false;}}

function renderQuestionImage(node,value){node.replaceChildren();node.hidden=!value;if(value&&/^data:image\/(png|jpeg|webp);base64,/.test(value)){const img=element('img');img.src=value;img.alt='Savolga tegishli rasm';node.append(img);}}
