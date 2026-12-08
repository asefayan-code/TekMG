(function(){
var box=document.createElement('div');
box.setAttribute('role','listbox');
box.style.cssText='position:absolute;z-index:9999;background:#fff;border:1px solid #9bb3c6;border-radius:6px;box-shadow:0 4px 14px rgba(0,0,0,.18);display:none;max-height:260px;overflow:auto;font:16px/1.3 inherit;min-width:200px';
document.body.appendChild(box);
var cur=null,tm=0,seq=0;
function isTarget(e){return e&&e.matches&&e.matches('#esModel,input[name=equip_model]')}
function hide(){box.style.display='none';box.innerHTML='';cur=null}
function place(el){var r=el.getBoundingClientRect();box.style.left=(r.left+window.pageXOffset)+'px';box.style.top=(r.bottom+window.pageYOffset)+'px';box.style.width=r.width+'px'}
function pick(el,it){el.value=it.m;if(el.id==='esModel'){var bi=document.getElementById('esBrand');if(bi&&!bi.value.trim())bi.value=it.b}hide();el.dispatchEvent(new Event('change',{bubbles:true}))}
function show(el,items){box.innerHTML='';if(!items.length){hide();return}
items.forEach(function(it){var d=document.createElement('div');d.setAttribute('role','option');d.style.cssText='padding:10px 12px;cursor:pointer;border-bottom:1px solid #eef2f6';
d.textContent=el.id==='esModel'?it.b+' '+it.m:it.m;
d.addEventListener('mousedown',function(ev){ev.preventDefault();pick(el,it)});
d.addEventListener('touchstart',function(ev){ev.preventDefault();pick(el,it)},{passive:false});
box.appendChild(d)});
cur=el;place(el);box.style.display='block'}
function brandOf(el){if(el.id==='esModel'){var e=document.getElementById('esBrand');return e?e.value.trim():''}var f=el.closest('[data-item]');var b=f&&f.querySelector('[data-brand]');return b?b.value.trim():''}
function ask(el){var q=el.value.trim();if(!q){hide();return}
var n=++seq,u='/api/model-suggest?q='+encodeURIComponent(q);
var b=brandOf(el);if(b)u+='&brand='+encodeURIComponent(b);
fetch(u,{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){if(n===seq&&document.activeElement===el)show(el,j.items||[])}).catch(hide)}
document.addEventListener('input',function(e){if(!isTarget(e.target))return;e.target.setAttribute('autocomplete','off');clearTimeout(tm);tm=setTimeout(function(){ask(e.target)},150)});
document.addEventListener('focusout',function(e){if(isTarget(e.target))setTimeout(hide,150)});
document.addEventListener('keydown',function(e){if(e.key==='Escape')hide()});
window.addEventListener('resize',hide);
})();
